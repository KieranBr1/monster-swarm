class Damage_Number:
    def __init__(self, x, y, damage, current_time):
        self.x = x
        self.y = y
        self.damage = damage
        self.creation_time = current_time

    def is_expired(self, current_time):
        return current_time - self.creation_time > 1000  # 1 second

    def draw(self, screen, camera_offset, current_time):
        # Fades out over time
        elapsed = current_time - self.creation_time
        alpha = max(0, 255 * (1 - elapsed / 1000))
        damage_text = DEJAVUSANSMONO_SMALL.render(str(int(self.damage)), True, RED)
        damage_text.set_alpha(int(alpha))
        # Draws damage number on where the enemy is hit
        screen_x = self.x - camera_offset[0]
        screen_y = self.y - camera_offset[1]
        text_rect = damage_text.get_rect(center=(screen_x, screen_y))
        screen.blit(damage_text, text_rect)


class XP_Orb:
    def __init__(self, x, y, level):
        self.x = x
        self.y = y
        self.level = level
        if self.level == 1:
            self.colour = GREEN
            self.value = 10
        elif self.level == 2:
            self.colour = BLUE
            self.value = 40
        else:
            self.colour = PINK
            self.value = 100

    def draw(self, screen, camera_offset):  # Cloured circles, r=4
        pygame.draw.circle(screen, self.colour, (self.x - camera_offset[0], self.y - camera_offset[1]), 4)

    def detect_collision(self, player):
        distance = sqrt((self.x - player.world_x) ** 2 + (self.y - player.world_y) ** 2)  # Pythagoras' theoreom
        if distance < 29:  # r + roughly half player width = 4 + 25
            player.xp += self.value * player.xp_multiplier
            return True  # Kill XP Orb
        return False


class Server(Network):
    def __init__(self, port=5555, buffer=65536):
        super().__init__(port, buffer)
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # IPV4 and TCP connection
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind(('0.0.0.0', self.port))  # Binds to the port 5555 (empty port)
        self.server_socket.listen(1)  # Only one connection
        self.client_address = None
        self.client_input = None
        map_centre = MAP_SIZE * TILE_SIZE // 2
        # This stores data on the players
        self.players = {
            1: {'x': map_centre, 'y': map_centre, 'direction': '', 'animation': 'idle', 'flip': False, 'weapon': None,
                'sword_attacking': False, 'sword_attack_start': 0, 'gun_angle': 0, 'health': 100, 'xp': 0,
                'last_shot': 0, 'fire_rate': 200, 'pause_offset': 0, 'max_xp': 100, 'level': 1,
                'max_health': 100, 'speed': 3, 'xp_multiplier': 1, 'damage': 50,
                'area_attack_radius': 0, 'last_area_attack': 0, 'revive_token': False,
                'seeking_attack_on': False, 'last_seeking_attack': 0, 'seeking_attack_cooldown': 3000},
            2: {'x': map_centre + 10, 'y': map_centre, 'direction': '', 'animation': 'idle', 'flip': False,
                'weapon': None, 'sword_attacking': False, 'sword_attack_start': 0, 'gun_angle': 0, 'health': 100,
                'xp': 0, 'last_shot': 0, 'fire_rate': 200, 'pause_offset': 0, 'max_xp': 100, 'level': 1,
                'max_health': 100, 'speed': 3, 'xp_multiplier': 1, 'damage': 50,
                'area_attack_radius': 0, 'last_area_attack': 0, 'revive_token': False,
                'seeking_attack_on': False, 'last_seeking_attack': 0, 'seeking_attack_cooldown': 3000}
        }
        self.inputs = {}
        self.bullets = []
        self.random_seed = randint(1, 999999999)
        # Pausing
        self.game_paused = False
        self.pause_start_time = 0
        self.total_pause = 0

        self.xp_orbs = []
        self.game_start_time = 0
        self.level_up_offset = 0
        self.level_up_start = 0
        # Enemies
        self.enemies = []
        self.last_spawn = 0
        self.spawn = 10
        self.boss_spawn = 0
        self.enemies_killed = 0
        self.damage_numbers = []

    def close_server(self):  # Properly closes the server
        self.check_disconnect()
        if hasattr(self, 'server_socket') and self.server_socket:
            try:
                self.server_socket.close()
            except Exception as e:
                print('erorr in close server', e)
            self.server_socket = None

    def wait_for_client(self):
        # Waits for the client to connect
        self.client_connection, self.client_address = self.server_socket.accept()
        self.connection = self.client_connection
        self.connection.setblocking(True)
        self.server_socket.settimeout(None)
        self.other_connected = True
        self.send_data({'type': 'connected', 'random_seed': self.random_seed})  # Once connected, alerts client

    def check_deaths(self):
        # Checks if both players are dead to end the game
        return self.players[1]['health'] <= 0 and self.players[2]['health'] <= 0

    def get_client_input(self):
        try:
            data = self.client_connection.recv(self.buffer)
            if data:  # If data is sent, decodes it
                received = loads(data)
                if received.get('type') == 'heartbeat':
                    self.last_heartbeat = pygame.time.get_ticks()
                    return
                if received.get('type') == 'pause_request':
                    pause_requests['client'] = received.get('pause_state', False)
                    return
                if received.get('type') == 'disconnect':
                    pause_messages['other_disconnected'] = True
                    self.players[2]['health'] = 0
                    self.players[1]['health'] = 0
                    self.check_disconnect()
                    self.other_connected = False
                    return
                if received.get('type') == 'level_up_selection':
                    self.level_up_state['client_ready'] = True
                    self.level_up_state['client_upgrade'] = received.get('upgrade')
                    return
                if received.get('type') == 'input':
                    self.client_input = received
            else:  # No data recieved
                print('No data from client')
                pause_messages['other_disconnected'] = True
                self.check_disconnect()
                self.players[2]['health'] = 0
                self.players[1]['health'] = 0
                self.other_connected = False
                return
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError, OSError):
            # Connection should be terminated
            pause_messages['other_disconnected'] = True
            self.players[2]['health'] = 0
            self.players[1]['health'] = 0
            self.check_disconnect()
            self.other_connected = False
            print('disconnect in get client input')
        except Exception as e:
            print('DEBUG ERROR in get client input', e)
            pause_messages['other_disconnected'] = True
            self.players[2]['health'] = 0
            self.players[1]['health'] = 0

            self.active = False

    def send_game_state(self, players):
        # Sends game state dictionary
        state = {
            'players': players,
            'bullets': self.bullets,
            'game_paused': self.game_paused,
            'pause_requested_by': pause_messages['pause_requested_by'],
            'other_disconnected': pause_messages['other_disconnected'],
            'both_leveling': pause_messages.get('both_leveling', False),
            'xp_orbs': [{'x': orb.x, 'y': orb.y, 'level': orb.level, 'colour': orb.colour, 'value': orb.value}
                        for orb in self.xp_orbs],
            'game_time': (
                                     pygame.time.get_ticks() - self.game_start_time - self.total_pause - self.level_up_offset) // 1000,
            'enemies': self.enemies,
            'enemies_killed': self.enemies_killed,
            'damage_numbers': self.damage_numbers
        }
        self.send_data({'type': 'game_state',
                        'state': state})

        # Also send server's level-up selection if ready
        if (pause_messages.get('both_leveling', False) and
                self.level_up_state['server_ready'] and
                self.level_up_state['server_upgrade'] is not None):
            self.send_level_up_selection(self.level_up_state['server_upgrade'])

    def get_game_state(self):
        #  Receives data from the client
        response = self.receive_data()
        if response and response.get('type') == 'game_state':
            return response['state']
        return None

    def spawn_enemies(self, boss=False):
        alive_players = [player for player in [self.players[1], self.players[2]] if player['health'] > 0]
        spawned = 0
        if not alive_players:
            return
        player = choice(alive_players)

        while spawned < self.spawn:  # Remaining enemies to spawn
            side = randint(1, 4)
            if side == 1:  # Left
                x = player['x'] - SCREEN_WIDTH // 2 - 100
                y = player['y'] + randint(-SCREEN_HEIGHT // 2 - 100, SCREEN_HEIGHT // 2 + 100)
            elif side == 2:  # Right
                x = player['x'] + SCREEN_WIDTH // 2 + 100
                y = player['y'] + randint(-SCREEN_HEIGHT // 2 - 100, SCREEN_HEIGHT // 2 + 100)
            elif side == 3:  # Up
                x = player['x'] + randint(-SCREEN_WIDTH // 2 - 100, SCREEN_WIDTH // 2 + 100)
                y = player['y'] - SCREEN_HEIGHT // 2 - 100
            else:  # Down
                x = player['x'] + randint(-SCREEN_WIDTH // 2 - 100, SCREEN_WIDTH // 2 + 100)
                y = player['y'] + SCREEN_HEIGHT // 2 + 100

            # Limits enemies to the map
            x = max(25, min(x, MAP_SIZE * TILE_SIZE - 25))
            y = max(25, min(y, MAP_SIZE * TILE_SIZE - 25))

            # Checks if on the other players screen
            valid_spawn = True
            for player in alive_players:
                dx = abs(x - player['x'])
                dy = abs(y - player['y'])
                if dx < SCREEN_WIDTH // 2 + 50 and dy < SCREEN_HEIGHT // 2 + 50:
                    valid_spawn = False  # On a players screen
                    break

            if valid_spawn:  # Spawns the enemy if valid
                enemy = {
                    'x': x,
                    'y': y,
                    'health': 100,
                    'speed': 2,
                    'flip': False,
                    'scale': 2,
                    'targeted_by': None,
                    'target_time': 0
                }
                self.enemies.append(enemy)
                spawned += 1

        if boss:  # Spawns boss
            enemy = {
                'x': x,
                'y': y,
                'health': 500,
                'speed': 4,
                'flip': False,
                'scale': 4,
                'targeted_by': None,
                'target_time': 0
            }
            self.enemies.append(enemy)

        self.spawn += 10  # Twice the increase as single player

    def check_revive(self):
        for playerID in [1, 2]:
            player = self.players[playerID]
            if player['health'] <= 0 and player.get('revive_token', False):
                player['revive_token'] = False  # Resets flag
                player['health'] = player.get('max_health', 100)
                self.enemies.clear()  # Kills all enemies without dropping xp
                self.damage_numbers.clear()  # Clears damage numbers

    def update_enemies(self):
        current_time = pygame.time.get_ticks() - self.total_pause - self.level_up_offset
        alive_players = [player for player in [self.players[1], self.players[2]] if player['health'] > 0]
        if not alive_players:  # Both dead
            return
        for enemy in self.enemies[:]:  # Shallow copy to prevent errors with deleting enemies
            if enemy['health'] <= 0:
                if enemy.get('scale', 2) == 4:  # Is a boss
                    self.players[1]['revive_token'] = True
                    self.players[2]['revive_token'] = True

                num = randint(1, 10)
                rarity = 1 if 1 <= num <= 6 else 2 if 6 <= num <= 9 else 3
                self.xp_orbs.append(XP_Orb(enemy['x'], enemy['y'], rarity))
                self.enemies.remove(enemy)
                self.enemies_killed += 1
            else:  # Enemy is alive
                # Gets the closest player to move towards
                closest = float('inf')
                closest_player = None
                for player in alive_players:
                    if sqrt((enemy['x'] - player['x']) ** 2 + (enemy['y'] - player['y']) ** 2) < closest:
                        closest = sqrt((enemy['x'] - player['x']) ** 2 + (enemy['y'] - player['y']) ** 2)
                        closest_player = player

                # Moves to the closest player
                dx = closest_player['x'] - enemy['x']
                dy = closest_player['y'] - enemy['y']
                distance = sqrt(dx ** 2 + dy ** 2)
                if distance != 0:
                    dx /= distance
                    dy /= distance
                    enemy['x'] += dx * enemy['speed']
                    enemy['y'] += dy * enemy['speed']
                    enemy['flip'] = dx < 0

                for player in alive_players:  # Checks if attacking
                    if sqrt((enemy['x'] - player['x']) ** 2 + (
                            enemy['y'] - player['y']) ** 2) < 29:  # Collision distance
                        player['health'] -= 1

                for playerID in [1, 2]:
                    player = self.players[playerID]
                    if player['health'] <= 0:
                        continue

                    if player.get('sword_attacking', False):
                        # In range of enemy
                        if sqrt((player['x'] - enemy['x']) ** 2 + (player['y'] - enemy['y']) ** 2) < 80:
                            # Player is facing the enemy
                            if (player['flip'] and player['x'] - enemy['x'] > 0) or (
                                    not player['flip'] and player['x'] - enemy['x'] < 0):
                                if id(enemy) not in player.get('sword_hit_enemies', []):
                                    enemy['health'] -= (player.get('damage', 50) + 25)  # Deals damage
                                    self.damage_numbers.append(
                                        {'x': enemy['x'], 'y': enemy['y'], 'damage': player.get('damage', 50) + 25,
                                         'time': current_time})
                                    player['sword_hit_enemies'].append(id(enemy))  # Only hits once
                    # Area attack
                    if player.get('area_attack_radius', 0) != 0:
                        if (sqrt((player['x'] - enemy['x']) ** 2 + (player['y'] - enemy['y']) ** 2) < player[
                            'area_attack_radius'] \
                                and current_time - player.get('last_area_attack', 0) > 3000):
                            self.damage_numbers.append(
                                {'x': enemy['x'], 'y': enemy['y'], 'damage': player.get('damage', 50),
                                 'time': current_time})
                            enemy['health'] -= (player.get('damage', 50))  # Apply damage bonus
                            player['last_area_attack'] = current_time

                    if player.get('seeking_attack_on', False):
                        if current_time - player.get('last_seeking_attack', 0) > player.get('seeking_attack_cooldown',
                                                                                            3000):
                            # Enemy is within screen
                            if sqrt((player['x'] - enemy['x']) ** 2 + (player['y'] - enemy['y']) ** 2) < 250:
                                self.damage_numbers.append(
                                    {'x': enemy['x'], 'y': enemy['y'], 'damage': enemy['health'], 'time': current_time})
                                enemy['health'] = 0
                                player['last_seeking_attack'] = current_time
                                enemy['targeted_by'] = playerID
                                enemy['target_time'] = current_time
                                break  # One enemy per cooldown

                for bullet in self.bullets[:]:
                    if not bullet['active']:
                        continue

                    if sqrt((bullet['x'] - enemy['x']) ** 2 + (bullet['y'] - enemy['y']) ** 2) < 29:
                        # Get damage from the player who shot
                        shooter = self.players[bullet['owner']]
                        enemy['health'] -= shooter.get('damage', 50)
                        self.damage_numbers.append(
                            {'x': enemy['x'], 'y': enemy['y'], 'damage': shooter.get('damage', 50),
                             'time': current_time})
                        bullet['active'] = False

    def handle_logic(self):
        if not self.other_connected:
            return
        try:
            self.get_client_input()
        except:  # Client has disconnected
            print('error in get client input')
            pause_messages['other_disconnected'] = True
            self.players[2]['health'] = 0
            self.players[1]['health'] = 0
            self.check_disconnect()
            return

        self.check_revive()  # Checks if the player has a revive token and is dead, reviving if so

        if network.check_deaths():  # Doesn't need to handle gameplay logic
            return

        current_time = pygame.time.get_ticks() - self.total_pause - self.level_up_offset
        self.damage_numbers = [dn for dn in self.damage_numbers if current_time - dn['time'] < 1000]

        # Gameplay data
        if self.client_input and self.client_input.get('type') == 'input':
            self.inputs[2] = self.client_input['data']

        game_time = pygame.time.get_ticks() - self.game_start_time - self.total_pause - self.level_up_offset
        if game_time - self.last_spawn > 10000 or self.last_spawn == 0:
            if self.boss_spawn % 3 == 0 and self.boss_spawn != 0:  # 30s passed, spawns boss
                self.spawn_enemies(boss=True)
            else:  # No boss spawn
                self.spawn_enemies()
            if self.last_spawn == 0:
                self.last_spawn = 1
            else:
                self.last_spawn = game_time
            self.boss_spawn += 1

        server_pause = pause_requests['server']
        client_pause = pause_requests['client']
        if not self.game_paused:
            if server_pause and not client_pause:
                pause_messages['pause_requested_by'] = 'server'
            elif client_pause and not server_pause:
                pause_messages['pause_requested_by'] = 'client'
            elif server_pause and client_pause:
                # Both want pause, actually pause now
                self.game_paused = True
                self.pause_start_time = pygame.time.get_ticks()
                pause_messages['pause_requested_by'] = None
        else:
            # If paused, check if both want to unpause
            if not server_pause and not client_pause:
                # Both want unpause, actually unpause
                pause_duration = pygame.time.get_ticks() - self.pause_start_time
                self.total_pause += pause_duration
                for player in self.players.values():
                    player['pause_offset'] = self.total_pause
                self.game_paused = False
                pause_messages['pause_requested_by'] = None
            elif not server_pause and client_pause:
                pause_messages['pause_requested_by'] = 'server'  # Server wants unpause
            elif server_pause and not client_pause:
                pause_messages['pause_requested_by'] = 'client'  # Client wants unpause

        if self.game_paused:  # If paused doesn't handle the gameplay logic
            return

        self.inputs[1] = {  # All the relevant inputs from the server to act on
            'vertical': vertical_direction,
            'horizontal': horizontal_direction,
            'attacking': key_pressed.get(pygame.K_SPACE, False),
            'mouse_pos': pygame.mouse.get_pos(),
            'weapon': weapon_selected
        }

        if key_pressed.get(pygame.K_SPACE, False) and not game_paused and not pause_messages[
            'both_leveling'] and weapon_selected == 'sword':
            if network.players[1]['health'] > 0 and not sword_sfx.get_num_channels():
                sword_sfx.play()

        for playerID, input_data in self.inputs.items():  # Applies inputs to players
            player = self.players[playerID]
            if input_data:  # Only updates if data is available
                v = input_data.get('vertical', '')
                h = input_data.get('horizontal', '')
                attacking = input_data.get('attacking', False)
                mouse_pos = input_data.get('mouse_pos', (0, 0))
                weapon = input_data.get('weapon', None)
            if player['health'] > 0:  # Only if the player is alive can their gameplay be enacted
                player['weapon'] = weapon
                dy, dx = 0, 0
                speed = player.get('speed', 3)
                x, y = player['x'], player['y']
                # Vertical movement
                if v == 'north':
                    dy -= speed
                elif v == 'south':
                    dy += speed
                # Horizontal movement
                if h == 'east':
                    dx += speed
                    player['flip'] = False
                elif h == 'west':
                    dx -= speed
                    player['flip'] = True
                new_y = y + dy
                # Checks isn't a water tile and isn't out of bounds
                if not is_water_tile(x, new_y) and 25 <= new_y < MAP_SIZE * TILE_SIZE - 25:
                    player['y'] = new_y  # Updates player's position
                new_x = x + dx
                # Checks isn't a water tile and isn't out of bounds
                if not is_water_tile(new_x, y) and 25 <= new_x < MAP_SIZE * TILE_SIZE - 25:
                    player['x'] = new_x  # Updates player's position
                if weapon == 'sword':
                    if not player['sword_attacking'] and attacking:  # Starts attack if True
                        player['sword_attacking'] = True
                        player['sword_attack_start'] = pygame.time.get_ticks() - player.get('pause_offset',
                                                                                            0)  # Necessary for cooldown
                        player['animation'] = 'sword_attack'
                        player['sword_hit_enemies'] = []  # Which enemies have already been hit

                elif weapon == 'gun':
                    dx_mouse = mouse_pos[0] - SCREEN_WIDTH // 2
                    dy_mouse = mouse_pos[1] - SCREEN_HEIGHT // 2
                    angle = atan2(dy_mouse, dx_mouse)  # Calculates gun angle
                    player['gun_angle'] = angle
                    if attacking:  # Updates gun every frame but only spawns bullets if attacking
                        current_time = pygame.time.get_ticks()
                        if current_time - player['last_shot'] - player.get('pause_offset', 0) > player['fire_rate']:
                            bullet_x = x + cos(angle) * 65  # Distance to player + 15 to account for barrel
                            bullet_y = y + sin(angle) * 65
                            bullet = {'x': bullet_x, 'y': bullet_y, 'angle': angle, 'speed': 10, 'active': True,
                                      'owner': playerID}
                            self.bullets.append(bullet)
                            if playerID == 1:  # Server plays local sound
                                gunshot_sfx.play()
                            player['last_shot'] = current_time  # Resets timer
                if not player['sword_attacking']:  # Ensures attack isn't overridden my movement or idling
                    player['animation'] = 'walk' if v or h else 'idle'  # Animation handling``
        for playerID, player in self.players.items():
            if player['health'] > 0:
                if player['sword_attacking']:
                    attack_duration = 600  # 6 frames times 100ms per frame
                    if pygame.time.get_ticks() - player['sword_attack_start'] - player.get('pause_offset',
                                                                                           0) >= attack_duration:
                        player['sword_attacking'] = False
                        input_data = self.inputs.get(playerID, {})
                        v = input_data.get('vertical', '') if input_data else ''
                        h = input_data.get('horizontal', '') if input_data else ''
                        player['animation'] = 'walk' if v or h else 'idle'

        for bullet in self.bullets[:]:  # Creates copy of the list to use to prevent errors with removal
            if bullet['active']:
                bullet['x'] += cos(bullet['angle']) * bullet['speed']
                bullet['y'] += sin(bullet['angle']) * bullet['speed']
                # Checks that is out of bounds
                if bullet['x'] < 0 or bullet['x'] > MAP_SIZE * TILE_SIZE or bullet['y'] < 0 or bullet[
                    'y'] > MAP_SIZE * TILE_SIZE:
                    bullet['active'] = False
            else:
                self.bullets.remove(bullet)

        for orb in self.xp_orbs[:]:  # Shallow copy
            if self.players[1]['health'] > 0:  # Checks player 1 first
                distance1 = sqrt((orb.x - self.players[1]['x']) ** 2 + (orb.y - self.players[1]['y']) ** 2)
                if distance1 < 29:  # r + player width
                    self.players[1]['xp'] += orb.value * self.players[1].get('xp_multiplier', 1)
                    self.xp_orbs.remove(orb)
                    continue  # Skip checking player 2 if already collected

            if self.players[2]['health'] > 0:  # Checks player 2 second
                distance2 = sqrt((orb.x - self.players[2]['x']) ** 2 + (orb.y - self.players[2]['y']) ** 2)
                if distance2 < 29:
                    self.players[2]['xp'] += orb.value * self.players[2].get('xp_multiplier', 1)
                    self.xp_orbs.remove(orb)

        # Cap XP at max_xp for each player
        if self.players[1]['xp'] > self.players[1].get('max_xp', 100):
            self.players[1]['xp'] = self.players[1].get('max_xp', 100)
        if self.players[2]['xp'] > self.players[2].get('max_xp', 100):
            self.players[2]['xp'] = self.players[2].get('max_xp', 100)

        # Only trigger level up when both players have reached max XP
        server_at_max = self.players[1]['health'] > 0 and self.players[1]['xp'] >= self.players[1].get('max_xp', 100)
        client_at_max = self.players[2]['health'] > 0 and self.players[2]['xp'] >= self.players[2].get('max_xp', 100)

        if server_at_max and client_at_max:  # Trigger level up
            if not pause_messages.get('both_leveling', False):  # Only set start time once
                pause_messages['both_leveling'] = True
                self.level_up_start = pygame.time.get_ticks()
                level_up_sfx.play()

        time = pygame.time.get_ticks()
        if time - self.last_heartbeat > 2000:  # Updates heartbeat
            self.send_heartbeat()
        if time - self.last_heartbeat > 10000:  # Disconnects
            print('heartbeat timeout')
            self.check_disconnect()

        if pause_messages.get('both_leveling', False):
            if self.level_up_state['server_ready'] and self.level_up_state['client_ready']:
                # Both players ready, apply upgrades (only once)
                if not self.players[1].get('level_up_applied', False):
                    server_upgrade = int(self.level_up_state['server_upgrade'])
                    client_upgrade = int(self.level_up_state['client_upgrade'])

                    # Apply upgrades to server data
                    self.players[1]['xp'] = 0
                    self.players[1]['max_xp'] = int(self.players[1].get('max_xp', 100) * 1.5)
                    self.players[1]['level'] = self.players[1].get('level', 1) + 1
                    self.players[1]['level_up_applied'] = True

                    if server_upgrade == 1:  # Health boost
                        self.players[1]['max_health'] += 25
                        self.players[1]['health'] += 25
                    elif server_upgrade == 2:  # Speed boost
                        self.players[1]['speed'] = ceil(self.players[1]['speed'] * 1.25)
                    elif server_upgrade == 3:  # Damage boost
                        self.players[1]['damage'] += 25
                    elif server_upgrade == 4:  # XP boost
                        self.players[1]['xp_multiplier'] *= 1.25
                    elif server_upgrade == 5:  # Cooldown boost
                        if self.players[1]['weapon'] == 'gun':
                            self.players[1]['fire_rate'] = self.players[1]['fire_rate'] * 0.75
                    elif server_upgrade == 6:  # Area attack
                        self.players[1]['area_attack_radius'] += 50
                    elif server_upgrade == 7:  # Seeking attack
                        if not self.players[1]['seeking_attack_on']:
                            self.players[1]['seeking_attack_on'] = True
                        else:
                            self.players[1]['seeking_attack_cooldown'] /= 0.75

                    self.players[2]['xp'] = 0
                    self.players[2]['max_xp'] = int(self.players[2].get('max_xp', 100) * 1.5)
                    self.players[2]['level'] = self.players[2].get('level', 1) + 1

                    if client_upgrade == 1:  # Health boost
                        self.players[2]['max_health'] += 25
                        self.players[2]['health'] += 25
                    elif client_upgrade == 2:  # Speed boost
                        self.players[2]['speed'] = ceil(self.players[2]['speed'] * 1.25)
                    elif client_upgrade == 3:  # Damage boost
                        self.players[2]['damage'] += 25
                    elif client_upgrade == 4:  # XP boost
                        self.players[2]['xp_multiplier'] *= 1.25
                    elif client_upgrade == 5:  # Cooldown boost
                        if self.players[2]['weapon'] == 'gun':
                            self.players[2]['fire_rate'] = self.players[2]['fire_rate'] * 0.75
                    elif client_upgrade == 6:  # Area attack
                        self.players[2]['area_attack_radius'] += 50
                    elif client_upgrade == 7:  # Seeking attack
                        if not self.players[2]['seeking_attack_on']:
                            self.players[2]['seeking_attack_on'] = True
                        else:
                            self.players[2]['seeking_attack_cooldown'] /= 0.75

                    # Adds pause duration onto offset
                    self.level_up_offset += pygame.time.get_ticks() - self.level_up_start

                # Keep sending completion message every frame
                self.send_data({'type': 'level_up_complete'})

                # After sending a few times, reset server state
                if not hasattr(self, 'completion_sent_count'):
                    self.completion_sent_count = 0
                self.completion_sent_count += 1

                if self.completion_sent_count > 30:  # About 1 second at 30 FPS
                    pause_messages['both_leveling'] = False
                    pause_messages['waiting_for_other'] = False
                    self.reset_level_up_state()
                    self.players[1]['level_up_applied'] = False
                    self.completion_sent_count = 0
            else:
                # Reset counters when not both ready
                self.players[1]['level_up_applied'] = False
                self.completion_sent_count = 0
