# *** Main loop ***
r = True
menus = True
state = ''
game_paused = False
pause_start_time = 0
pause_end_time = 0
total_pause = 0
to_menus = False
score = 0
fixed_time = False
client_time = 0
client_level = 1
server_time = 0
server_level = 1
enemies_killed = 0

while r:
    clock.tick(30)
    if menus:
        last_spawn = 0
        single_player = False
        is_server = False
        state = ''
        boss_spawn = 0
        enemies_killed = 0
        # Resets pausing variables
        pause_requests = {'server': False, 'client': False}
        pause_messages = {'pause_requested_by': None, 'other_disconnected': False, 'both_leveling': False,
                          'waiting_for_other': False}
        result = main_menus(last_button_press)
        if not result:  # Cross has been pressed
            r = False
        else:  # Game started
            weapon_selected = result['weapon']  # Result from weapon selection screen
            single_player = result['single_player']  # Boolean
            is_server = result['is_server']  # Boolean
            server_ip = result['server_ip']
            network = result['network']  # Instance of the Network class
            menus = False  # Ends menus loop
            menus_offset = pygame.time.get_ticks()

            # Generates the terrain using a random seeda
            if single_player:
                random_seed = randint(1, 99999999)
                tile_map = generate_terrain(random_seed)
                safe_x, safe_y = get_spawn(map_centre, map_centre)
                player1.world_x = safe_x
                player1.world_y = safe_y
            else:
                random_seed = result['random_seed']
                tile_map = generate_terrain(random_seed)
                if is_server:  # Updates the coordinates of the players to not spawn in water
                    safe_x, safe_y = get_spawn(map_centre, map_centre)
                    network.players[1]['x'] = safe_x
                    network.players[1]['y'] = safe_y
                    network.players[2]['x'] = safe_x + 10
                    network.players[2]['y'] = safe_y



    else:
        # ***************** #
        # *** Main Loop *** #
        # ***************** #
        screen.fill(WHITE)

        # *** Single Player Main Loop ***
        if single_player:

            if player1.health <= 0:  # Player is dead
                background_music.stop()
                if not death_sfx_played:  # Only plays once
                    death_sfx.play()
                    death_sfx_played = True

                action, last_button_press = death_screen(last_button_press, player1.level, score, enemies_killed)
                if action == 'quit':
                    death_sfx_played = False
                    # Resets variables
                    if xp_orbs:
                        spawn, enemies, player1, player2, vertical_direction, horizontal_direction, xp_orbs = reset_game_state(
                            player1, player2, vertical_direction, horizontal_direction, xp_orbs)
                    else:
                        spawn, enemies, player1, player2, vertical_direction, horizontal_direction = reset_game_state(
                            player1, player2, vertical_direction, horizontal_direction)
                    game_paused = False
                    total_pause = 0
                    menus_offset = pygame.time.get_ticks()
                    level_up_offset = 0
                    menus = True
                    continue

            else:  # Player isn't dead
                if not background_music.get_num_channels() and music_on:  # Not playing backgrpund music
                    background_music.play()
                elif not music_on and background_music.get_num_channels():  # Currently playing but shouldn't
                    background_music.stop()
                # Should level_up
                if not game_paused and player1.xp >= player1.max_xp and not player1.level_up:
                    player1.level_up = True
                    level_up_sfx.play()
                    level_up_start = pygame.time.get_ticks()

                if player1.level_up:  # Level up
                    # Show level up screen overlay
                    action, selected_upgrade, last_button_press = level_up_screen(screen, last_button_press, player1)
                    if action == 'confirmed':
                        player1.apply_level_up(selected_upgrade, weapon_selected, single_player)
                        level_up_offset += pygame.time.get_ticks() - level_up_start
                    pygame.display.flip()

                elif not game_paused:  # Ordinary gameplay
                    if score * 1000 - last_spawn > 10000 or last_spawn == 0:  # Spawns every 10 seconds
                        # Updates last spawn time
                        last_spawn = pygame.time.get_ticks() - player1.pause_offset - menus_offset - level_up_offset
                        if boss_spawn % 3 == 0 and boss_spawn != 0:
                            enemies = spawn_enemies(player1, enemies, spawn, boss=True)
                            boss_spawn += 1
                        else:  # Boss
                            enemies = spawn_enemies(player1, enemies, spawn)
                            boss_spawn += 1
                        spawn += 5

                    pressed_pause, last_button_press = Pause_Button.is_pressed(last_button_press)
                    if pressed_pause and not game_paused:
                        game_paused = True
                        pause_start_time = pygame.time.get_ticks()

                    camera_offset = get_camera_offset(player1.world_x, player1.world_y)
                    render_map(camera_offset)
                    player1.rect.center = (player1.world_x - camera_offset[0], player1.world_y - camera_offset[1])

                    for orb in xp_orbs[:]:  # Shallow copy
                        orb.draw(screen, camera_offset)
                        if orb.detect_collision(player1):
                            xp_orbs.remove(orb)  # Removes the orb

                    player1.draw(screen, paused=game_paused)

                    if weapon_selected == 'gun' and player1.gun is None:
                        player1.equip_gun(gun_image, 2)  # Equips gun if not already equipped and chosen

                    player1.move(vertical_direction, horizontal_direction)

                    if weapon_selected == 'gun':
                        mouse_pos = pygame.mouse.get_pos()
                        player1.update_gun(mouse_pos, screen, camera_offset)  # Updates and draws gun and bullets

                    player1.area_attack(enemies, screen, camera_offset)
                    player1.seeking_attack(enemies, screen, camera_offset)

                    for enemy in enemies:
                        if enemy.health > 0:  # Only if alive
                            enemy.rect.center = (enemy.world_x - camera_offset[0], enemy.world_y - camera_offset[1])
                            enemy.draw(screen)
                            enemy.move([player1])
                            if enemy.check_collision(player1):
                                player1.health -= 1
                        else:  # Dead
                            # 60% common. 30% rare, 10% mythic
                            num = randint(1, 10)
                            rarity = 1 if 1 <= num <= 6 else 2 if 6 <= num <= 9 else 3
                            xp_orbs.append(XP_Orb(enemy.world_x, enemy.world_y, rarity))
                            enemies.remove(enemy)
                            enemies_killed += 1

                    # Manages the animation
                    player1.update_attack_state()

                    if damage_numbers_on:  # Toggable flag in the pause menu
                        for damage_num in damage_numbers[:]:  # Shallow copy to prevent errors when removing
                            if damage_num.is_expired(pygame.time.get_ticks() - player1.pause_offset):
                                damage_numbers.remove(damage_num)  # Removes from active damage numbers
                            else:  # Still active
                                damage_num.draw(screen, camera_offset, pygame.time.get_ticks() - player1.pause_offset)

                    if not player1.sword_attacking:  # Changes to walk or idle if necessary
                        player1.change_animation('walk') if vertical_direction or horizontal_direction \
                            else player1.change_animation('idle')

                    create_bar('health', 340, 10, player1.health, player1.max_health, 'normal')
                    create_bar('xp', 340, 40, player1.xp, player1.max_xp, 'normal')

                    Pause_Button.draw(screen)
                    score = draw_time(screen, player1, menus_offset, level_up_offset)

                elif game_paused:  # Pause
                    camera_offset = get_camera_offset(player1.world_x, player1.world_y)
                    render_map(camera_offset)
                    player1.rect.center = (
                    player1.world_x - camera_offset[0], player1.world_y - camera_offset[1])  # ADD THIS
                    for orb in xp_orbs[:]:  # Shallow copy
                        orb.draw(screen, camera_offset)

                    player1.draw(screen, paused=game_paused)

                    action, last_button_press, music_on, damage_numbers_on = pause_screen(screen, last_button_press,
                                                                                          music_on, damage_numbers_on,
                                                                                          player1.level, score,
                                                                                          enemies_killed)
                    if action == 'resume':  # Resumes game
                        pause_duration = pygame.time.get_ticks() - pause_start_time
                        total_pause += pause_duration
                        player1.pause_offset = total_pause  # Adds this pause to existing pause offsets
                        if player1.gun:
                            player1.gun.pause_offset = total_pause
                        game_paused = False
                    elif action == 'quit':  # Resets variables and returns to the menus
                        game_paused = False
                        total_pause = 0
                        menus_offset = pygame.time.get_ticks()
                        level_up_offset = 0
                        menus = True
                        if xp_orbs:
                            spawn, enemies, player1, player2, vertical_direction, horizontal_direction, xp_orbs = reset_game_state(
                                player1, player2, vertical_direction, horizontal_direction, xp_orbs)
                        else:
                            spawn, enemies, player1, player2, vertical_direction, horizontal_direction = reset_game_state(
                                player1, player2, vertical_direction, horizontal_direction)
                        continue  # Breaks

        elif is_server:  # Does logic in the server loop
            network.handle_logic()
            network.send_game_state(network.players)
            state = {'players': network.players, 'bullets': network.bullets}
            # Used for stats
            server_level = network.players[1].get('level', 1)
            if network.players[1]['health'] > 0:  # Server is alive
                server_time = (
                                          pygame.time.get_ticks() - network.game_start_time - network.total_pause - network.level_up_offset) // 1000


        else:  # Sends data to be handled and receives data to enact
            # If sword attacking, in ordinary gameplay and not already playing sfx
            if key_pressed.get(pygame.K_SPACE, False):
                if not pause_messages.get('both_leveling',
                                          False) and not game_paused and not sword_sfx.get_num_channels():
                    if state and 'players' in state:  # Player is alive
                        if state['players'][2]['health'] > 0:
                            if weapon_selected == 'sword':
                                sword_sfx.play()
                            elif weapon_selected == 'gun':
                                gunshot_sfx.play()

            network.send_data({
                'vertical': vertical_direction,
                'horizontal': horizontal_direction,
                'attacking': key_pressed.get(pygame.K_SPACE, False),
                'mouse_pos': pygame.mouse.get_pos(),
                'weapon': weapon_selected
            })
            state = network.received_state

            # For stats
            if state and 'game_time' in state and 'players' in state:
                if state['players'][2]['health'] > 0:
                    client_time = state['game_time']

            if state and 'players' in state:
                client_level = state['players'][2].get('level', 1)

        if state and 'players' in state:  # If multiplayer and not the very first tick
            p1 = state['players'][1]  # Updates dictionaries with player data
            p2 = state['players'][2]

            # Updates the world coordinates
            player1.world_x, player1.world_y = p1['x'], p1['y']
            player2.world_x, player2.world_y = p2['x'], p2['y']

            # Updates orientation
            player1.flip = p1['flip']
            player2.flip = p2['flip']

            # Updates animation
            player1.change_animation(p1['animation'])
            player2.change_animation(p2['animation'])

            # Updates attack states
            player1.sword_attacking = p1.get('sword_attacking', False)
            player2.sword_attacking = p2.get('sword_attacking', False)

        # *** Server main loop ***
        if not single_player and is_server:
            if network.game_start_time == 0:  # Starts timer
                network.game_start_time = pygame.time.get_ticks()

            if network.players[1]['health'] <= 0 and not death_sfx_played:
                death_sfx.play()
                death_sfx_played = True

            if network.check_deaths():  # Only if both are dead
                background_music.stop()
                fixed_time = server_time if fixed_time == 0 else fixed_time  # Prevents time updating after death
                action, last_button_press = death_screen(last_button_press, server_level, fixed_time,
                                                         network.enemies_killed)
                if action == 'quit':  # Resets variables and quits
                    death_sfx_played = False
                    spawn, enemies, player1, player2, vertical_direction, horizontal_direction, = reset_game_state(
                        player1, player2, vertical_direction, horizontal_direction)
                    try:
                        if network:
                            network.notify_disconnect()  # Alerts client of exit
                        if hasattr(network, 'close_server'):  # Closes multiplayer
                            network.close_server()
                    except:
                        print('error in disconnecting in server main loop')
                    fixed_time = 0  # Resets flag
                    total_pause = 0
                    network = None
                    game_paused = False
                    menus = True
                    continue

            else:  # Not dead
                if not background_music.get_num_channels() and music_on:  # Not playing backgrpund music
                    background_music.play()
                elif not music_on and background_music.get_num_channels():  # Currently playing but shouldn't
                    background_music.stop()

                if pause_messages['both_leveling']:  # Leveling up
                    waiting = network.level_up_state['server_ready'] and not network.level_up_state['client_ready']
                    action, selected_upgrade, last_button_press = level_up_screen(
                        screen, last_button_press, player1, waiting_for_other=waiting
                    )
                    if action == 'confirmed':
                        network.level_up_state['server_ready'] = True
                        network.level_up_state['server_upgrade'] = selected_upgrade
                        network.send_level_up_selection(selected_upgrade)
                        player1.apply_level_up(selected_upgrade)

                    # Check if it should exit level up screen
                    if not pause_messages.get('both_leveling', False):
                        network.reset_level_up_state()  # Level up complete
                    pygame.display.flip()

                elif network.game_paused:  # Game paused
                    # Determines which player to follow and draws map
                    if network.players[1]['health'] > 0:
                        camera_offset = get_camera_offset(player1.world_x, player1.world_y)
                    else:
                        camera_offset = get_camera_offset(player2.world_x, player2.world_y)
                    render_map(camera_offset)

                    for orb in network.xp_orbs:
                        pygame.draw.circle(screen, orb.colour, (orb.x - camera_offset[0], orb.y - camera_offset[1]), 4)

                    # Draws players
                    player1.rect.center = (player1.world_x - camera_offset[0], player1.world_y - camera_offset[1])
                    player2.rect.center = (player2.world_x - camera_offset[0], player2.world_y - camera_offset[1])
                    if network.players[1]['health'] > 0:
                        player1.draw(screen, paused=game_paused)
                    if network.players[2]['health'] > 0:
                        player2.draw(screen, paused=game_paused)
                    fixed_time = server_time if fixed_time == 0 else fixed_time  # Prevents time updating after death
                    action, last_button_press, music_on, damage_numbers_on = pause_screen(screen, last_button_press,
                                                                                          music_on, damage_numbers_on,
                                                                                          server_level, fixed_time,
                                                                                          network.enemies_killed,
                                                                                          pause_messages[
                                                                                              'other_disconnected'])
                    if action == 'resume':
                        pause_requests['server'] = False
                        network.request_pause(False)
                    elif action == 'quit':
                        spawn, enemies, player1, player2, vertical_direction, horizontal_direction, = reset_game_state(
                            player1, player2, vertical_direction, horizontal_direction)
                        try:
                            if network:
                                network.notify_disconnect()  # Alerts client of exit
                            if hasattr(network, 'close_server'):  # Closes multiplayer
                                network.close_server()
                        except:
                            print('error in disconnecting in server main loop')
                        network = None
                        game_paused = False
                        menus = True
                        continue

                else:  # Ordinary gameplay
                    pressed_pause, last_button_press = Pause_Button.is_pressed(last_button_press)
                    if pressed_pause and network.players[1]['health'] > 0:  # Can only pause if not dead
                        pause_requests['server'] = not pause_requests['server']
                        network.request_pause(pause_requests['server'])

                    # Determines which player to follow and draws map
                    if network.players[1]['health'] > 0:
                        camera_offset = get_camera_offset(player1.world_x, player1.world_y)
                    else:
                        camera_offset = get_camera_offset(player2.world_x, player2.world_y)
                    render_map(camera_offset)

                    # Draws xp orbs
                    for orb in network.xp_orbs:
                        pygame.draw.circle(screen, orb.colour, (orb.x - camera_offset[0], orb.y - camera_offset[1]), 4)

                    # Draws the players if they are alive
                    player1.rect.center = (player1.world_x - camera_offset[0], player1.world_y - camera_offset[1])
                    player2.rect.center = (player2.world_x - camera_offset[0], player2.world_y - camera_offset[1])
                    if network.players[1]['health'] > 0:
                        player1.draw(screen, paused=game_paused)
                    if network.players[2]['health'] > 0:
                        player2.draw(screen, paused=game_paused)

                    # Draws the weapons
                    if state and 'players' in state:
                        if network.players[1]['health'] > 0:
                            multiplayer_draw_gun(screen, state['players'][1], camera_offset)
                        if network.players[2]['health'] > 0:
                            multiplayer_draw_gun(screen, state['players'][2], camera_offset)

                    # Draws the bullets
                    if state and 'bullets' in state:
                        multiplayer_draw_bullets(screen, state['bullets'], camera_offset)

                    current_time = pygame.time.get_ticks() - network.total_pause - network.level_up_offset
                    for enemy_data in network.enemies:
                        if enemy_data.get('targeted_by') and enemy_data.get('target_time'):
                            time_since_target = current_time - enemy_data['target_time']

                            if time_since_target < 250:  # Show line for 250ms
                                player_id = enemy_data['targeted_by']
                                player_data = network.players[player_id]

                                start_pos = (player_data['x'] - camera_offset[0],
                                             player_data['y'] - camera_offset[1])
                                end_pos = (enemy_data['x'] - camera_offset[0],
                                           enemy_data['y'] - camera_offset[1])
                                pygame.draw.line(screen, BLUE, start_pos, end_pos, 3)

                    # Enemies
                    if pygame.time.get_ticks() - network.game_start_time - network.total_pause - network.level_up_offset - network.last_spawn > 10000:
                        network.spawn_enemies()
                    network.update_enemies()

                    for enemy_data in network.enemies:  # Iterates through all enemies
                        if enemy_data['health'] > 0:
                            # Animation
                            current_time = pygame.time.get_ticks() - network.total_pause - network.level_up_offset
                            frame_index = (current_time // 100) % 2
                            enemy_image = bat_enemy['idle'][frame_index]
                            scale = enemy_data.get('scale', 2)
                            enemy_image = pygame.transform.scale(enemy_image, (
                            int(enemy_image.get_width() * scale), int(enemy_image.get_height() * scale)))
                            # Flipping
                            if enemy_data['flip']:
                                enemy_image = pygame.transform.flip(enemy_image, True, False)
                            # Drawing
                            screen_x = enemy_data['x'] - camera_offset[0] - enemy_image.get_width() // 2
                            screen_y = enemy_data['y'] - camera_offset[1] - enemy_image.get_height() // 2
                            screen.blit(enemy_image, (screen_x, screen_y))

                    current_time = pygame.time.get_ticks() - network.total_pause - network.level_up_offset
                    if network.players[1]['health'] > 0 and network.players[1][
                        'area_attack_radius'] > 0:  # Player 1 area attack unlocked
                        if pygame.time.get_ticks() - network.players[1].get('last_area_attack', 0) < 1000:
                            radius = network.players[1]['area_attack_radius']
                            circle_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                            pygame.draw.circle(circle_surface, (255, 0, 0, 50), (radius, radius), radius)
                            screen_x = network.players[1]['x'] - camera_offset[0] - radius
                            screen_y = network.players[1]['y'] - camera_offset[1] - radius
                            screen.blit(circle_surface, (screen_x, screen_y))

                    if network.players[2]['health'] > 0 and network.players[2][
                        'area_attack_radius'] > 0:  # Player 2 area attack unlocked
                        if pygame.time.get_ticks() - network.players[2].get('last_area_attack', 0) < 1000:
                            radius = network.players[2]['area_attack_radius']
                            circle_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                            pygame.draw.circle(circle_surface, (255, 0, 0, 50), (radius, radius), radius)
                            screen_x = network.players[2]['x'] - camera_offset[0] - radius
                            screen_y = network.players[2]['y'] - camera_offset[1] - radius
                            screen.blit(circle_surface, (screen_x, screen_y))

                    # Draw damage numbers
                    current_time = pygame.time.get_ticks() - network.total_pause - network.level_up_offset
                    for dn in network.damage_numbers:
                        elapsed = current_time - dn['time']
                        alpha = max(0, 255 * (1 - elapsed / 1000))
                        damage_text = DEJAVUSANSMONO_SMALL.render(str(int(dn['damage'])), True, RED)
                        damage_text.set_alpha(int(alpha))
                        screen_x = dn['x'] - camera_offset[0]
                        screen_y = dn['y'] - camera_offset[1]
                        text_rect = damage_text.get_rect(center=(screen_x, screen_y))
                        screen.blit(damage_text, text_rect)

                    # Draws bars
                    p1_data = network.players[1]
                    create_bar('health', 340, 10, p1_data['health'], p1_data.get('max_health', 100),
                               'normal')  # Use server data for health
                    create_bar('xp', 340, 40, p1_data['xp'], p1_data.get('max_xp', 100),
                               'normal')  # Use server data for XP
                    if state and 'players' in state:
                        create_bar('health', 390, 70, p2['health'], p2['max_health'],
                                   'mini')  # Use server data for health
                        create_bar('xp', 390, 100, p2['xp'], p2['max_xp'], 'mini')  # Use server data for XP

                    if network.players[1]['health'] <= 0:  # Says you died to dead player
                        multiplayer_death_text(screen)

                    game_paused = network.game_paused
                    if network.players[1]['health'] > 0:  # Will only draw the pause button if the player is alive
                        Pause_Button.draw(screen)

                    time = (
                                       pygame.time.get_ticks() - network.game_start_time - network.total_pause - network.level_up_offset) // 1000
                    time_text = DEJAVUSANSMONO_LARGE.render(str(time), True, WHITE)
                    text_rect = time_text.get_rect(center=(SCREEN_WIDTH // 2, 50))
                    screen.blit(time_text, text_rect)

                    # Revive text for the server and (smaller for the) client
                    if network.players[1].get('revive_token', False):
                        revive_text = DEJAVUSANSMONO_SMALL.render('Revive Available', True, RED)
                        screen.blit(revive_text, (10, 50))

                    if network.players[2].get('revive_token', False):
                        revive_text = DEJAVUSANSMONO_MINI.render('Client Revive Available', True, RED)
                        screen.blit(revive_text, (10, 70))

                    if pause_messages['pause_requested_by']:  # Outputs pause request message
                        draw_pause_request_message(screen, pause_messages['pause_requested_by'], is_server=True,
                                                   current_game_paused=game_paused)

        # *** Client Main Loop ***
        elif not single_player and not is_server:
            if pause_messages.get('other_disconnected', False) or not network or not network.other_connected:
                if not pause_messages.get('other_disconnected', False):
                    pause_messages['other_disconnected'] = True
                    both_dead = True  # Ends the game
                    if state and 'players' in state:
                        state['players'][1]['health'] = 0
                        state['players'][2]['health'] = 0

            if state and 'players' in state:  # Checks if players are alive
                p1_alive = state['players'][1]['health'] > 0
                p2_alive = state['players'][2]['health'] > 0
                both_dead = not p1_alive and not p2_alive
                if not p2_alive and not death_sfx_played:
                    death_sfx.play()
                    death_sfx_played = True
            else:
                both_dead = False  # Assumption

            if both_dead:  # If both players are dead, show death screen
                background_music.stop()

                if pause_messages.get('other_disconnected', False):
                    # Disconnect message
                    screen.fill(BLACK)
                    disconnect_text = DEJAVUSANSMONO_LARGE.render('DISCONNECTED', True, WHITE)
                    screen.blit(disconnect_text, (40, 50))

                    message_text = DEJAVUSANSMONO_SMALL.render('Server has disconnected', True, RED)
                    message_rect = message_text.get_rect(center=(SCREEN_WIDTH // 2, 150))
                    screen.blit(message_text, message_rect)

                action, last_button_press = death_screen(last_button_press, client_level, client_time, enemies_killed,
                                                         is_client=True, pause_messages=pause_messages)
                if action == 'quit':  # Resets variables and quits
                    death_sfx_played = False
                    spawn, enemies, player1, player2, vertical_direction, horizontal_direction, = reset_game_state(
                        player1, player2, vertical_direction, horizontal_direction)
                    try:  # Closes multiplayer
                        if network:
                            network.notify_disconnect()  # Alerts server of exit
                            network.check_disconnect()
                    except:
                        print('error in disconneting in client main loop')
                    network = None
                    game_paused = False
                    menus = True
                    continue
            else:
                if not background_music.get_num_channels() and music_on:  # Not playing backgrpund music
                    background_music.play()
                elif not music_on and background_music.get_num_channels():  # Currently playing but shouldn't
                    background_music.stop()

                    # Update game_paused from server state
                game_paused = state.get('game_paused', False) if state else False

                if state and 'enemies_killed' in state:
                    enemies_killed = state.get('enemies_killed', 0)

                if not pause_messages.get('both_leveling', False) and level_up_sfx_played:  # No longer leveling up
                    level_up_sfx_played = False

                if pause_messages.get('both_leveling', False):  # Leveling up

                    if not level_up_sfx_played:
                        level_up_sfx.play()
                        level_up_sfx_played = True

                    waiting = network.level_up_state['client_ready'] and not network.level_up_state['server_ready']

                    action, selected_upgrade, last_button_press = level_up_screen(
                        screen, last_button_press, player2, waiting_for_other=waiting
                    )

                    if action == 'confirmed':
                        network.level_up_state['client_ready'] = True
                        network.level_up_state['client_upgrade'] = selected_upgrade
                        network.send_level_up_selection(selected_upgrade)
                        player2.apply_level_up(selected_upgrade)

                    if not pause_messages.get('both_leveling', False):
                        # Level up complete, reset and continue
                        network.reset_level_up_state()
                    pygame.display.flip()

                elif game_paused:
                    # Draws map
                    if state and 'players' in state:
                        if p2_alive:  # Normal map
                            camera_offset = get_camera_offset(player2.world_x, player2.world_y)
                            render_map(camera_offset)
                        else:  # Spectate the other player
                            camera_offset = get_camera_offset(player1.world_x, player1.world_y)
                            render_map(camera_offset)
                    else:  # Backup just in case
                        camera_offset = get_camera_offset(player2.world_x, player2.world_y)
                        render_map(camera_offset)

                    # Draws xp orbs
                    if state and 'xp_orbs' in state:
                        for orb_data in state['xp_orbs']:
                            pygame.draw.circle(screen, orb_data['colour'],
                                               (orb_data['x'] - camera_offset[0], orb_data['y'] - camera_offset[1]), 4)

                    # Draws the players
                    if state and 'players' in state:
                        # Only draws player if they are alive
                        if p1_alive:
                            player1.rect.center = (
                            player1.world_x - camera_offset[0], player1.world_y - camera_offset[1])
                            player1.draw(screen, paused=game_paused)
                        if p2_alive:
                            player2.rect.center = (
                            player2.world_x - camera_offset[0], player2.world_y - camera_offset[1])
                            player2.draw(screen, paused=game_paused)
                    else:  # Backup if no state data
                        player1.rect.center = (player1.world_x - camera_offset[0], player1.world_y - camera_offset[1])
                        player1.draw(screen, paused=game_paused)
                        player2.rect.center = (player2.world_x - camera_offset[0], player2.world_y - camera_offset[1])
                        player2.draw(screen, paused=game_paused)

                    action, last_button_press, music_on, damage_numbers_on = pause_screen(screen, last_button_press,
                                                                                          music_on, damage_numbers_on,
                                                                                          client_level, client_time,
                                                                                          enemies_killed,
                                                                                          pause_messages[
                                                                                              'other_disconnected'])
                    if action == 'resume':
                        pause_requests['client'] = False
                        network.send_data({'type': 'pause_request', 'pause_state': False})
                    elif action == 'quit':
                        spawn, enemies, player1, player2, vertical_direction, horizontal_direction, = reset_game_state(
                            player1, player2, vertical_direction, horizontal_direction)
                        if network.connection:
                            try:
                                network.connection.close()
                            except:  # Catch all
                                print('error in disconnecting in client main loop')
                        network = None
                        menus = True
                        continue
                else:  # Normal gameplay
                    # Check for pause button press
                    if state and 'players' in state:
                        if p2_alive:  # Can only pause if alive
                            pressed_pause, last_button_press = Pause_Button.is_pressed(last_button_press)
                            if pressed_pause:
                                pause_requests['client'] = not pause_requests['client']
                                network.send_data({'type': 'pause_request', 'pause_state': pause_requests['client']})

                    # Draws map
                    if state and 'players' in state:
                        if p2_alive:  # Normal map
                            camera_offset = get_camera_offset(player2.world_x, player2.world_y)
                            render_map(camera_offset)
                        else:  # Spectate the other player
                            camera_offset = get_camera_offset(player1.world_x, player1.world_y)
                            render_map(camera_offset)
                    else:  # Backup just in case
                        camera_offset = get_camera_offset(player2.world_x, player2.world_y)
                        render_map(camera_offset)

                    # Draws xp orbs
                    if state and 'xp_orbs' in state:
                        for orb_data in state['xp_orbs']:
                            pygame.draw.circle(screen, orb_data['colour'],
                                               (orb_data['x'] - camera_offset[0], orb_data['y'] - camera_offset[1]), 4)

                    # Draws the players
                    if state and 'players' in state:
                        # Only draws player if they are alive
                        if p1_alive:
                            player1.rect.center = (
                            player1.world_x - camera_offset[0], player1.world_y - camera_offset[1])
                            player1.draw(screen, paused=game_paused)
                        if p2_alive:
                            player2.rect.center = (
                            player2.world_x - camera_offset[0], player2.world_y - camera_offset[1])
                            player2.draw(screen, paused=game_paused)
                    else:  # Backup if no state data
                        player1.rect.center = (player1.world_x - camera_offset[0], player1.world_y - camera_offset[1])
                        player1.draw(screen, paused=game_paused)
                        player2.rect.center = (player2.world_x - camera_offset[0], player2.world_y - camera_offset[1])
                        player2.draw(screen, paused=game_paused)

                    # Draws the weapons
                    if state and 'players' in state:
                        if p1_alive:
                            multiplayer_draw_gun(screen, state['players'][1], camera_offset)
                        if p2_alive:
                            multiplayer_draw_gun(screen, state['players'][2], camera_offset)

                    if state and 'enemies' in state:
                        for enemy_data in state['enemies']:
                            # Get current animation frame
                            current_time = pygame.time.get_ticks()
                            frame_index = (current_time // 100) % 2
                            enemy_image = bat_enemy['idle'][frame_index]
                            scale = enemy_data.get('scale', 2)
                            enemy_image = pygame.transform.scale(enemy_image, (
                            int(enemy_image.get_width() * scale), int(enemy_image.get_height() * scale)))
                            # Flip
                            if enemy_data['flip']:
                                enemy_image = pygame.transform.flip(enemy_image, True, False)
                            # Position
                            screen_x = enemy_data['x'] - camera_offset[0] - enemy_image.get_width() // 2
                            screen_y = enemy_data['y'] - camera_offset[1] - enemy_image.get_height() // 2
                            screen.blit(enemy_image, (screen_x, screen_y))

                    if state and 'players' in state:
                        # Draw area attack indicators for both players
                        for playerID in [1, 2]:
                            player_data = state['players'][playerID]
                            if player_data['health'] <= 0 or player_data.get('area_attack_radius', 0) == 0:
                                continue

                            # Show border for 1 second after attack
                            if pygame.time.get_ticks() - player_data.get('last_area_attack', 0) < 1000:
                                radius = player_data['area_attack_radius']
                                circle_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                                pygame.draw.circle(circle_surface, (255, 0, 0, 50), (radius, radius), radius)

                                player_x = player_data['x']
                                player_y = player_data['y']
                                screen_x = player_x - camera_offset[0] - radius
                                screen_y = player_y - camera_offset[1] - radius
                                screen.blit(circle_surface, (screen_x, screen_y))

                    # Draw seeking attack lines
                    if state and 'enemies' in state and 'players' in state:
                        current_server_time = state.get('game_time', 0) * 1000

                        for enemy_data in state['enemies']:
                            if enemy_data.get('targeted_by') and enemy_data.get('target_time'):
                                time_since_target = current_server_time - enemy_data['target_time']

                                if time_since_target < 250:  # Show line for 250ms
                                    player_id = enemy_data['targeted_by']
                                    player_data = state['players'][player_id]

                                    start_pos = (player_data['x'] - camera_offset[0],
                                                 player_data['y'] - camera_offset[1])
                                    end_pos = (enemy_data['x'] - camera_offset[0],
                                               enemy_data['y'] - camera_offset[1])
                                    pygame.draw.line(screen, BLUE, start_pos, end_pos, 3)

                    # Draws the bullets
                    if state and 'bullets' in state:
                        multiplayer_draw_bullets(screen, state['bullets'], camera_offset)

                    # Draw damage numbers
                    if state and 'damage_numbers' in state:
                        current_time = state.get('game_time', 0) * 1000
                        for dn in state['damage_numbers']:
                            elapsed = current_time - dn['time']
                            alpha = max(0, 255 * (1 - elapsed / 1000))
                            damage_text = DEJAVUSANSMONO_SMALL.render(str(int(dn['damage'])), True, RED)
                            damage_text.set_alpha(int(alpha))
                            screen_x = dn['x'] - camera_offset[0]
                            screen_y = dn['y'] - camera_offset[1]
                            text_rect = damage_text.get_rect(center=(screen_x, screen_y))
                            screen.blit(damage_text, text_rect)

                    if state and 'players' in state:
                        if p1_alive and not p2_alive:  # Shows explanatory death text
                            multiplayer_death_text(screen)

                    # Draws the pause button if the player is alive
                    if state and 'players' in state:
                        if p2_alive:
                            Pause_Button.draw(screen)

                    # Draws timer
                    if state and 'game_time' in state:
                        time_text = DEJAVUSANSMONO_LARGE.render(str(state['game_time']), True, WHITE)
                        text_rect = time_text.get_rect(center=(SCREEN_WIDTH // 2, 50))
                        screen.blit(time_text, text_rect)

                    if state and 'players' in state:
                        # Displays the revive indicator for the client and (smaller for the) server
                        if state['players'][2].get('revive_token', False):
                            revive_text = DEJAVUSANSMONO_SMALL.render('Revive Available', True, RED)
                            screen.blit(revive_text, (10, 60))

                        if state['players'][1].get('revive_token', False):
                            revive_text = DEJAVUSANSMONO_MINI.render('Server Revive Available', True, RED)
                            screen.blit(revive_text, (10, 80))

                    if pause_messages['pause_requested_by']:
                        draw_pause_request_message(screen, pause_messages['pause_requested_by'], is_server=False,
                                                   current_game_paused=game_paused)

                    # Draws bars
                    if state and 'players' in state:
                        p2 = state['players'][2]
                        create_bar('health', 340, 10, p2['health'], p2['max_health'],
                                   'normal')  # Use server data for health
                        create_bar('xp', 340, 40, p2['xp'], p2['max_xp'], 'normal')  # Use server data for XP
                        create_bar('health', 390, 70, p1['health'], p1['max_health'],
                                   'mini')  # Use server data for health
                        create_bar('xp', 390, 100, p1['xp'], p1['max_xp'], 'mini')  # Use server data for XP
                    else:
                        # Fallback if no  data yet
                        create_bar('health', 340, 10, player2.health, player2.max_health, 'normal')
                        create_bar('xp', 340, 40, player2.xp, 100, 'normal')

    # *** Key press management ***
    for event in pygame.event.get():
        if event.type == pygame.QUIT:  # Cross pressed
            r = False
        if event.type in (pygame.KEYDOWN, pygame.KEYUP):
            is_pressed = (event.type == pygame.KEYDOWN)
            if event.key in key_pressed:
                key_pressed[event.key] = is_pressed  # Changes the dictionary to store what keys are pressed
            # North if 'W' is pressed and 'S' isn't and vice versa; if both or none is pressed, no movement
            vertical_direction = ('north' if key_pressed[pygame.K_w] and not key_pressed[pygame.K_s]
                                  else 'south' if key_pressed[pygame.K_s] and not key_pressed[pygame.K_w]
            else '')
            # East if 'D' is pressed and 'A' isn't and vice versa; if both or none is pressed, no movement
            horizontal_direction = ('east' if key_pressed[pygame.K_d] and not key_pressed[pygame.K_a]
                                    else 'west' if key_pressed[pygame.K_a] and not key_pressed[pygame.K_d]
            else '')

            if single_player:
                if key_pressed[pygame.K_SPACE]:
                    if weapon_selected == 'sword' and not player1.sword_attacking:
                        player1.sword_attack(enemies, player1.damage_addition)  # Manual sword attack
                        # Plays if in normal gameplay and not already playing SFX
                        if not player1.level_up and not game_paused and not sword_sfx.get_num_channels() and player1.health > 0:
                            sword_sfx.play()

                    elif weapon_selected == 'gun':
                        player1.shoot_gun()  # Manual gun attack
                # Checks direction is correct if player is moving
                if horizontal_direction:
                    player1.flip = True if horizontal_direction == 'west' else False

    pygame.display.flip()  # Updates the whole screen

if network:
    try:
        network.notify_disconnect()
        network.check_disconnect()
    except:
        pass
pygame.quit()