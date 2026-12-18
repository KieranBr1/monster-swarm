def handle_buttons(screen, buttons, last_button_press):
    pressed = {}
    for button in buttons:  # Iterates through all the buttons
        button.draw(screen)
        pressed_result, last_button_press = button.is_pressed(last_button_press)
        pressed[button] = pressed_result  # True or False
    return pressed, last_button_press  # Returns dictionary of the state of all passed in buttons


def check_ipv4(ip):
    octets = ip.split('.')
    if len(octets) != 4:  # Format error
        return False
    for octet in octets:
        if not octet.isdigit():  # Has letters
            return False
        if not 0 <= int(octet) <= 255:  # Isn't within 8 bit boundary
            return False
        if octet != str(int(octet)):  # Has a lead 0
            return False
    return True  # Valid IPV4 address


def main_menus(last_button_press):
    current_screen = 1  # Start/Quit
    weapon_selected = None
    weapon_selection_error = False
    ipv6_error = False
    ipv4_error = False
    single_player = True
    server_ip = ''
    is_server = False
    network = None
    Sword_Button.selected, Gun_Button.selected, Test_Button2.selected = False, False, False
    current_flair = choice(FLAIR_TEXT)
    start_time = pygame.time.get_ticks()
    intro_on = True
    while True:
        if pygame.time.get_ticks() - start_time < 2000:
            intro_on = True
        else:
            intro_on = False

        if intro_on:  # Monster swarm intro text
            screen.fill(BLACK)
            intro_text = DEJAVUSANSMONO_SMALL.render('Monster Swarm', True, WHITE)
            text_rect = intro_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            screen.blit(intro_text, text_rect)
        else:  # Normal menus
            starting_screen = current_screen
            screen.fill(BLACK)

            if current_screen == 1:  # Start/Quit
                buttons = [Start_Button, Quit_Button]
                pressed, last_button_press = handle_buttons(screen, buttons, last_button_press)
                if pressed.get(Start_Button):
                    current_screen = 2  # Single-player/Multiplayer
                elif pressed.get(Quit_Button):
                    return None  # Ends game

            elif current_screen == 2:  # Single-player/Multiplayer
                buttons = [Single_Button, Multi_Button, Back_Button]
                pressed, last_button_press = handle_buttons(screen, buttons, last_button_press)
                if pressed.get(Single_Button):
                    current_screen = 5  # Weapon select
                elif pressed.get(Multi_Button):
                    current_screen = 3  # Server/Client
                elif pressed.get(Back_Button):
                    current_screen = 1  # Start/Quit

            elif current_screen == 3:  # Server/Client
                buttons = [Server_Button, Client_Button, Back_Button]
                pressed, last_button_press = handle_buttons(screen, buttons, last_button_press)
                single_player = False
                if pressed.get(Server_Button):
                    is_server = True
                    network = Server()
                    current_screen = 4  # IP input screen (but as the server waiting for connection)
                elif pressed.get(Client_Button):
                    current_screen = 4  # IP input
                elif pressed.get(Back_Button):  # Single-player/Multiplayer
                    current_screen = 2
                    single_player = True

            elif current_screen == 4:  # IP input / Server waiting screen
                if is_server:
                    waiting_text = DEJAVUSANSMONO_SMALL.render('Waiting for client connection.', True, WHITE)
                    screen.blit(waiting_text, (80, 50))
                    buttons = [Back_Button]
                    pressed, last_button_press = handle_buttons(screen, buttons, last_button_press)
                    if pressed.get(Back_Button):  # Goes back to the multiplayer screen
                        current_screen = 3
                        if hasattr(network, 'close_server'):  # Closes multiplayer
                            try:
                                network.close_server()
                            except:
                                print('error in main menus closing server')
                        network = None
                        is_server = False
                    else:
                        try:  # Tries to connect
                            if not network.other_connected:
                                network.server_socket.settimeout(0.1)
                                network.wait_for_client()
                            else:  # If connected
                                current_screen = 5
                        except socket.timeout:
                            pass  # No client is currently connected
                        except Exception as e:  # General error handling
                            print('Error in connecting in main menus:', e)

                else:  # IP input screen
                    # Guidance text
                    text = DEJAVUSANSMONO_SMALL.render('Please enter IPV4 of Server', True, WHITE)
                    screen.blit(text, (80, 50))
                    # Error messages
                    if ipv6_error:
                        text = DEJAVUSANSMONO_SMALL.render('Input should be IPV4, not IPV6', True, WHITE)
                        screen.blit(text, (80, 290))
                    elif ipv4_error:
                        text = DEJAVUSANSMONO_SMALL.render('Input is in incorrect format / No route to host', True,
                                                           WHITE)
                        screen.blit(text, (30, 290))
                    input_box = pygame.Rect(130, 250, 240, 32)  # Background box
                    text_surface = DEJAVUSANSMONO_SMALL.render(server_ip, True, WHITE)
                    screen.blit(text_surface, (input_box.x + 5, input_box.y + 5))  # Text drawn on top of the box
                    pygame.draw.rect(screen, GREY, input_box, 2)
                    buttons = [Back_Button]
                    pressed, last_button_press = handle_buttons(screen, buttons, last_button_press)
                    if pressed.get(Back_Button):  # Server/Client
                        current_screen = 3
                        server_ip = ''
                        ipv4_error, ipv6_error = False, False  # Resets error flags

            elif current_screen == 5:  # Weapon select
                buttons = [Play_Button, Back_Button, Sword_Button, Gun_Button, Test_Button2]
                pressed, last_button_press = handle_buttons(screen, buttons, last_button_press)
                if weapon_selection_error:  # If user tries to start game without selected a weapon
                    text = DEJAVUSANSMONO_SMALL.render('Please select a weapon first', True, WHITE)
                    screen.blit(text, (80, 450))

                if pressed[Play_Button]:
                    if weapon_selected:  # Main menus complete, main loop can begin
                        return {'weapon': weapon_selected,
                                'single_player': single_player,
                                'is_server': is_server,
                                'server_ip': server_ip,
                                'network': network,
                                'random_seed': network.random_seed if network and hasattr(network,
                                                                                          'random_seed') else None
                                }
                    else:
                        weapon_selection_error = True  # Error message if no weapon selected
                elif pressed[Back_Button]:
                    if single_player:  # Single-player/Multiplayer
                        weapon_selection_error = False  # Resets error message
                        weapon_selected = ''
                        # Resets weapon selection
                        Sword_Button.selected, Gun_Button.selected, Test_Button2.selected = False, False, False
                        current_screen = 2
                    elif not single_player:  # Server/Client
                        weapon_selected = ''
                        weapon_selection_error = False  # Resets error message
                        # Resets weapon selection
                        Sword_Button.selected, Gun_Button.selected, Test_Button2.selected = False, False, False
                        if is_server and network and hasattr(network, 'close_server'):
                            try:
                                network.close_server()
                            except:
                                print('error in closing server')
                            network = None
                            is_server = False
                        current_screen = 3
                elif pressed[Sword_Button]:
                    weapon_selected = 'sword'  # Allows the game to start
                    Sword_Button.selected = True
                    Gun_Button.selected, Test_Button2.selected = False, False  # Turns off blue border from other buttons
                elif pressed[Gun_Button]:
                    weapon_selected = 'gun'
                    Gun_Button.selected = True
                    Sword_Button.selected, Test_Button2.selected = False, False
                elif pressed[Test_Button2]:  # Temporary until all three weapons are implemented
                    weapon_selected = None
                    Test_Button2.selected = True
                    Sword_Button.selected, Gun_Button.selected = False, False

            if current_screen != starting_screen:
                # Chooses from a list of flair text excluding the current one
                current_flair = choice([f for f in FLAIR_TEXT if f != current_flair])
            # Draws flair text
            fact_text = DEJAVUSANSMONO_SMALL.render(current_flair, True, WHITE)
            fact_rect = fact_text.get_rect(center=(SCREEN_WIDTH // 2, 450))
            screen.blit(fact_text, fact_rect)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:  # Cross pressed
                return False
            if current_screen == 4:  # IP Screen
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:  # IP entered
                        ipv4_error, ipv6_error = False, False  # Resets error flags
                        if check_ipv4(server_ip):  # Checks if it is a valid IPV4 address
                            if not single_player and not is_server:  # Only the client
                                network = Client(server_ip)
                                if network.connect():  # Tries to connect
                                    current_screen = 5
                                else:
                                    ipv4_error = True
                        else:
                            if server_ip.count(':') == 7:
                                ipv6_error = True  # Flags a special error message
                            else:
                                ipv4_error = True  # Flags a general error message
                            server_ip = ''  # Resets the ip
                    elif event.key == pygame.K_BACKSPACE:
                        server_ip = server_ip[:-1]  # Take the end character off
                    else:
                        server_ip += event.unicode  # Appends clicked character
        pygame.display.flip()  # Updates the whole screen


def generate_terrain(random_seed):
    seed(random_seed)
    tile_map = [[choice(tiles['grass'])  # Generates random grass background
                 for _ in range(MAP_SIZE)] for _ in range(MAP_SIZE)]
    for _ in range(3):
        tile_map = create_lake(tile_map)
        tile_map = add_water_borders(tile_map)
    return tile_map


def get_spawn(x, y):
    if not is_water_tile(x, y):
        return x, y

    for radius in range(1, 100):  # Checks max 100 ring
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                test_x = x + dx * TILE_SIZE
                test_y = y + dy * TILE_SIZE
                if not is_water_tile(test_x, test_y):
                    return test_x, test_y

    return x, y  # Failsafe
