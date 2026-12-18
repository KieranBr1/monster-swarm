class Network:
    def __init__(self, port=5555, buffer=65536):
        self.port = port
        self.buffer = buffer
        self.connection = None  # The socket
        self.other_connected = False
        self.last_heartbeat = pygame.time.get_ticks()
        self.level_up_state = {
            'server_ready': False,
            'client_ready': False,
            'server_upgrade': None,
            'client_upgrade': None
        }

    def send_data(self, data):  # Sends data to the other player
        if self.connection and self.other_connected:
            try:
                self.connection.sendall(dumps(data))
            except Exception as e:  # Rest of cases fall into this categorydd
                print('Error in send data:', e)
                pause_messages['other_disconnected'] = True
                self.check_disconnect()
                if state:  # Kills the client side players
                    state['players'][1]['health'] = 0
                    state['players'][2]['health'] = 0

    def receive_data(self):
        if not self.connection or not self.other_connected:
            return None

        try:
            raw = self.connection.recv(self.buffer)
            if not raw:  # If no data arrives
                return None
            return loads(raw)
        except Exception as e:  # General catch all error for debugging
            print('Error in recieve data:', e)
            pause_messages['other_disconnected'] = True
            self.check_disconnect()
            if state:  # Kills the client side players
                state['players'][1]['health'] = 0
                state['players'][2]['health'] = 0

            return None  # Should only disconnect once but this prevents further calls

    def send_heartbeat(self):
        self.send_data({'type': 'heartbeat'})
        self.last_heartbeat = pygame.time.get_ticks()

    def send_level_up_selection(self, upgrade_id):
        self.send_data({'type': 'level_up_selection', 'upgrade': upgrade_id})

    def reset_level_up_state(self):
        self.level_up_state = {
            'server_ready': False,
            'client_ready': False,
            'server_upgrade': None,
            'client_upgrade': None
        }

    def request_pause(self, pause_state):
        self.send_data({'type': 'pause_request', 'pause_state': pause_state})

    def request_level_up(self):
        self.send_data({'type': 'level_up'})

    def notify_disconnect(self):
        try:
            self.send_data({'type': 'disconnect'})
        except:
            print('error in notify disconnect')

    def check_disconnect(self):
        if self.connection:  # Will only disconnect if a connection exists
            self.notify_disconnect()
            if not is_server:
                network.active = False
            try:
                self.connection.close()
            except Exception as e:  # Catch all for debugging purposes
                print('Error in check disonnect:', e)
                pass
        self.connection = None
        self.other_connected = False  # Resets connection variables


class Client(Network):
    def __init__(self, server_ip, port=5555, buffer=65536):
        super().__init__(port, buffer)  # Gets methods and attributes from the superclass
        self.server_ip = server_ip
        self.active = True  # Necessary to end thread when disconnected/quit
        self.received_state = None
        self.random_seed = None

    def connect(self):
        self.connection = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # IPv4 and TCP
        self.connection.settimeout(5)
        try:
            self.connection.connect((self.server_ip, self.port))  # Tries to connect to the server
            self.connection.settimeout(None)
            self.other_connected = True
            print('Connected to server')  # Debugging
            response = self.receive_data()
            if response and response.get(
                    'type') == 'connected':  # If it gets a packet it back with the data 'connected'
                self.random_seed = response.get('random_seed')
                Thread(target=self.listen_to_server, daemon=True).start()  # Starts client thread
                return True
        except Exception as e:  # General error handling
            print('Error in connect:', e)
            return False  # Leaves error message

    def send_data(self, input_data):
        # Deals with pause first
        if input_data.get('type') == 'pause_request':
            super().send_data(input_data)
            return
        # Handle level up selection
        if input_data.get('type') == 'level_up_selection':
            super().send_data(input_data)
            return

        if pause_messages.get('both_leveling', False) and self.level_up_state['client_ready']:
            return  # Don't send input while waiting for level up completion

        # Handle regular input data
        data = {
            'vertical': input_data.get('vertical', ''),
            'horizontal': input_data.get('horizontal', ''),
            'attacking': input_data.get('attacking', False),
            'mouse_pos': input_data.get('mouse_pos', (0, 0)),
            'weapon': input_data.get('weapon', None)
        }
        super().send_data({'type': 'input',
                           'data': data})

    def listen_to_server(self):  # Thread for receiving data
        while self.active:
            time = pygame.time.get_ticks()
            if time - self.last_heartbeat > 2000:
                self.send_heartbeat()

            # Server disconnects
            if time - self.last_heartbeat > 10000:
                print('heartbeat timeout')
                pause_messages['other_disconnected'] = True
                self.active = False
                self.check_disconnect()

            # Sends upgrade if selected
            if (pause_messages.get('both_leveling', False) and
                    self.level_up_state['client_ready'] and
                    self.level_up_state['client_upgrade'] is not None):
                self.send_level_up_selection(self.level_up_state['client_upgrade'])

            try:
                response = self.receive_data()

                if not response:  # Connection lost
                    pause_messages['other_disconnected'] = True
                    self.check_disconnect()
                    self.active = False
                    break

                if response and response.get(
                        'type') == 'heartbeat':  # If it gets a packet it back with the data 'connected'
                    self.last_heartbeat = pygame.time.get_ticks()  # Updates heartbeat

                if response and response.get('type') == 'level_up_selection':
                    self.level_up_state['server_ready'] = True
                    self.level_up_state['server_upgrade'] = response.get('upgrade')

                if response and response.get('type') == 'level_up_complete':
                    # Reset level up flags
                    pause_messages['both_leveling'] = False
                    pause_messages['waiting_for_other'] = False
                    self.reset_level_up_state()

                if response and response.get('type') == 'disconnect':
                    pause_messages['other_disconnected'] = True
                    self.check_disconnect()
                    self.active = False
                    break

                if response and response.get('type') == 'game_state':
                    self.received_state = response['state']  # Updates game state data
                    if self.received_state:
                        pause_messages['pause_requested_by'] = self.received_state.get('pause_requested_by')
                        pause_messages['other_disconnected'] = self.received_state.get('other_disconnected', False)
                        pause_messages['both_leveling'] = self.received_state.get('both_leveling', False)

            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                # Connection should be terminated
                pause_messages['other_disconnected'] = True
                self.check_disconnect()
                self.other_connected = False
                print('disconnect in listen to server')
                break
            except Exception as e:
                pause_messages['other_disconnected'] = True
                self.other_connected = False
                print('DEBUG ERROR in listen to server', e)
                break
