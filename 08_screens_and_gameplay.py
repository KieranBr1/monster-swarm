def draw_pause_request_message(screen, requested_by, is_server, current_game_paused):
    if requested_by:
        if not current_game_paused:
            # Not paused but pause message necessary
            if (is_server and requested_by == 'client') or (not is_server and requested_by == 'server'):
                message = 'Other player has requested pause'
            else:
                message = 'Waiting for other player...'
        else:
            # Paused but unpause message necessar
            if (is_server and requested_by == 'server') or (not is_server and requested_by == 'client'):
                message = 'Waiting for other to unpause...'
            else:
                message = 'Other player wants to unpause'

        # Draw the message with a transparent background behind
        message_bg = pygame.Surface((400, 40))
        message_bg.set_alpha(200)
        message_bg.fill(GREY)
        screen.blit(message_bg, (50, SCREEN_HEIGHT - 60))
        text = DEJAVUSANSMONO_SMALL.render(message, True, YELLOW)
        screen.blit(text, (60, SCREEN_HEIGHT - 50))


def multiplayer_draw_gun(screen, player_data, camera_offset):  # Draw gun function logic
    if player_data.get('weapon') == 'gun':
        angle = player_data.get('gun_angle', 0)
        player_x = player_data['x'] - camera_offset[0]
        player_y = player_data['y'] - camera_offset[1]
        gun_x = player_x + cos(angle) * 50  # 50 is the distance from the player
        gun_y = player_y + sin(angle) * 50  # 50 is the distance from the player
        gun_img = gun_image.copy()
        angle_degrees = degrees(angle)

        if cos(angle) < 0:  # Left of the player, flip sprite
            flipped_image = pygame.transform.flip(gun_img, True, False)  # Flips sprite
            rotated_gun = pygame.transform.rotate(flipped_image, -angle_degrees + 180)
        else:  # Right of the player, no flip necessary
            rotated_gun = pygame.transform.rotate(gun_img, -angle_degrees)

        gun_rect = rotated_gun.get_rect(center=(gun_x, gun_y))
        screen.blit(rotated_gun, gun_rect)


def multiplayer_draw_bullets(screen, bullets, camera_offset):  # Same logic as the gun class
    for bullet in bullets:
        if bullet['active']:
            screen_x = bullet['x'] - camera_offset[0]
            screen_y = bullet['y'] - camera_offset[1]
            pygame.draw.rect(screen, YELLOW, (screen_x, screen_y, 5, 5))


def pause_screen(screen, last_button_press, music_on, damage_numbers_on, level=None, score=None, enemies_killed=None,
                 other_disconnected=False):
    # Transparent overlay shows the paused gameplay as identified in the design section
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    overlay.set_alpha(128)
    overlay.fill(BLACK)
    screen.blit(overlay, (0, 0))

    if other_disconnected:
        # Show disconnect message
        disconnect_text = DEJAVUSANSMONO_SMALL.render('Other player has left', True, WHITE)
        text_rect = disconnect_text.get_rect(center=(SCREEN_WIDTH // 2, 50))
        screen.blit(disconnect_text, text_rect)
        # Only show quit button
        buttons = [Quit_To_Menus_Button]
        pressed, last_button_press = handle_buttons(screen, buttons, last_button_press)
        if pressed.get(Quit_To_Menus_Button):
            return 'quit', last_button_press, music_on, damage_numbers_on

    else:  # Normal multiplayer or single player
        # Stats
        stat1_text = DEJAVUSANSMONO_SMALL.render(f'Level: {level}', True, WHITE)
        stat1_rect = stat1_text.get_rect(center=(SCREEN_WIDTH // 2, 230))
        screen.blit(stat1_text, stat1_rect)

        stat2_text = DEJAVUSANSMONO_SMALL.render(f'Score: {score}', True, WHITE)
        stat2_rect = stat2_text.get_rect(center=(SCREEN_WIDTH // 2, 250))
        screen.blit(stat2_text, stat2_rect)

        stat3_text = DEJAVUSANSMONO_SMALL.render(f'Enemies killed: {enemies_killed}', True, WHITE)
        stat3_rect = stat3_text.get_rect(center=(SCREEN_WIDTH // 2, 270))
        screen.blit(stat3_text, stat3_rect)
        # Manages buttons
        buttons = [Resume_Button, Quit_To_Menus_Button, Music_Button, Damage_Numbers_Button]
        pressed, last_button_press = handle_buttons(screen, buttons, last_button_press)
        if pressed.get(Resume_Button):
            return 'resume', last_button_press, music_on, damage_numbers_on
        elif pressed.get(Quit_To_Menus_Button):
            return 'quit', last_button_press, music_on, damage_numbers_on
        elif pressed.get(Music_Button):
            music_on = not music_on  # Flips flag
            if music_on:
                Music_Button.change_image(music_on_icon, 54, 54)
            else:
                Music_Button.change_image(music_off_icon, 54, 54)
        elif pressed.get(Damage_Numbers_Button):
            damage_numbers_on = not damage_numbers_on  # Flips flag
            if damage_numbers_on:
                Damage_Numbers_Button.change_image(damage_numbers_on_icon, 54, 54)
            else:
                Damage_Numbers_Button.change_image(damage_numbers_off_icon, 54, 54)

    return None, last_button_press, music_on, damage_numbers_on  # No button press


def death_screen(last_button_press, level=None, score=None, enemies_killed=None, is_client=False, pause_messages=None):
    # Creates black screen with text
    screen.fill(BLACK)
    death_text = DEJAVUSANSMONO_LARGE.render('YOU DIED!', True, WHITE)
    screen.blit(death_text, (40, 50))

    if not level:
        level = 1
        score = 0
        enemies_killed = 0

    # Stats
    stat1_text = DEJAVUSANSMONO_SMALL.render(f'Level: {level}', True, WHITE)
    stat1_rect = stat1_text.get_rect(center=(SCREEN_WIDTH // 2, 200))
    screen.blit(stat1_text, stat1_rect)

    stat2_text = DEJAVUSANSMONO_SMALL.render(f'Score: {score}', True, WHITE)
    stat2_rect = stat2_text.get_rect(center=(SCREEN_WIDTH // 2, 220))
    screen.blit(stat2_text, stat2_rect)

    stat3_text = DEJAVUSANSMONO_SMALL.render(f'Enemies killed: {enemies_killed}', True, WHITE)
    stat3_rect = stat3_text.get_rect(center=(SCREEN_WIDTH // 2, 240))
    screen.blit(stat3_text, stat3_rect)

    if is_client and pause_messages:  # Server disconnects from client
        if pause_messages.get('other_disconnected', False):
            # Disconnect message
            message_text = DEJAVUSANSMONO_SMALL.render('Game terminated by server disconnect', True, WHITE)
            message_rect = message_text.get_rect(center=(SCREEN_WIDTH // 2, 450))
            screen.blit(message_text, message_rect)
    if not is_client and pause_messages:  # Client disconnects from server
        if pause_messages.get('other_disconnected', False):  # Only True if multiplayer and not client
            # Disconnect message
            message_text = DEJAVUSANSMONO_SMALL.render('Game terminated by client disconnect', True, WHITE)
            message_rect = message_text.get_rect(center=(SCREEN_WIDTH // 2, 450))
            screen.blit(message_text, message_rect)

    # Quit button
    buttons = [Quit_To_Menus_Button]
    pressed, last_button_press = handle_buttons(screen, buttons, last_button_press)
    if pressed.get(Quit_To_Menus_Button):
        return 'quit', last_button_press  # Indicates to return to menus
    return None, last_button_press


def multiplayer_death_text(screen):
    death_text = DEJAVUSANSMONO_LARGE.render('YOU DIED!', True, RED)
    text_rect = death_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50))
    # Semi transparent background for text
    message_bg = pygame.Surface((text_rect.width + 20, text_rect.height + 10))
    message_bg.set_alpha(200)
    message_bg.fill(GREY)
    # Draws each on screen
    screen.blit(message_bg, (text_rect.x - 10, text_rect.y - 5))
    screen.blit(death_text, text_rect)


def reset_game_state(player1, player2, vertical_direction, horizontal_direction, xp_orbs=None):
    # Resets players when the game is quit
    map_centre = MAP_SIZE * TILE_SIZE // 2
    player1.world_x = map_centre
    player1.world_y = map_centre
    player1.health = 100
    player1.xp = 0
    player1.gun = None
    player1.sword_attacking = False
    player1.pause_offset = 0
    player1.animation_state = 'idle'
    player1.frame_index = 0
    player1.rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
    player1.level = 1
    player1.upgrades = []
    player1.level_up = False
    player1.available_upgrades = []
    player1.max_xp = 100
    player1.max_health = 100
    player1.speed = 3
    player1.xp_multiplier = 1
    player1.area_attack_radius = 0
    player1.seeking_attack_on = False
    player1.seeking_attack_cooldown = 3000  # 3 seconds
    player1.damage_addition = 0

    player2.world_x = map_centre + 10
    player2.world_y = map_centre
    player2.health = 100
    player2.xp = 0
    player2.gun = None
    player2.sword_attacking = False
    player2.pause_offset = 0
    player2.animation_state = 'idle'
    player2.frame_index = 0
    player2.rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
    player2.level = 1
    player2.upgrades = []
    player2.level_up = False
    player2.available_upgrades = []
    player2.max_xp = 100
    player2.max_health = 100
    player2.speed = 3
    player2.xp_multiplier = 1
    player2.area_attack_radius = 0
    player2.seeking_attack_on = False
    player2.seeking_attack_cooldown = 3000  # 3 seconds
    player2.damage_addition = 0

    horizontal_direction, vertical_direction = '', ''
    # Resets key presses
    for key in key_pressed:
        key_pressed[key] = False
    # Resets messages too
    pause_requests['server'] = False
    pause_requests['client'] = False
    pause_messages['pause_requested_by'] = None
    pause_messages['other_disconnected'] = False
    pause_messages['both_leveling'] = False
    pause_messages['waiting_for_other'] = False

    spawn = 10
    enemies = []

    if xp_orbs:
        xp_orbs = []
        return spawn, enemies, player1, player2, vertical_direction, horizontal_direction, xp_orbs
    else:  # Multiplayer orbs reset seperately
        return spawn, enemies, player1, player2, vertical_direction, horizontal_direction


def get_enemy_position(player):
    side = randint(1, 4)
    if side == 1:  # Left
        x = player.world_x - SCREEN_WIDTH // 2 - 100
        y = player.world_y - SCREEN_HEIGHT // 2 - randint(-250, 250)
    if side == 2:  # Right
        x = player.world_x + SCREEN_WIDTH // 2 + 100
        y = player.world_y + SCREEN_HEIGHT // 2 + randint(-250, 250)
    if side == 3:  # Up
        x = player.world_x - SCREEN_WIDTH // 2 - randint(-250, 250)
        y = player.world_y - SCREEN_HEIGHT // 2 - 100
    if side == 4:  # Bottom
        x = player.world_x - SCREEN_WIDTH // 2 - randint(-250, 250)
        y = player.world_y + SCREEN_HEIGHT // 2 + 100

    x = max(25, min(x, MAP_SIZE * TILE_SIZE - 25))
    y = max(25, min(y, MAP_SIZE * TILE_SIZE - 25))

    return x, y  # x, y coords of the enemy


def spawn_enemies(player, enemies, number, boss=False):
    for _ in range(number):  # Iterates through wave to spawn
        x, y = get_enemy_position(player)
        enemy = Enemy(x=x, y=y, scale=2, speed=2, animations=bat_enemy, max_health=100)
        enemies.append(enemy)  # Adds enemy instance to list of enemies to act on
    if boss:  # Spawns boss too
        x, y = get_enemy_position(player)
        enemy = Enemy(x=x, y=y, scale=4, speed=4, animations=bat_enemy, max_health=500)
        enemies.append(enemy)  # Adds enemy instance to list of enemies to act on

    return enemies


def draw_time(screen, player, menus_offset, level_up_offset):  # Draws time on top of screen
    time_text = DEJAVUSANSMONO_LARGE.render(str((pygame.time.get_ticks() -
                                                 player.pause_offset - menus_offset - level_up_offset) // 1000),
                                            True, WHITE)
    text_rect = time_text.get_rect(center=(SCREEN_WIDTH // 2, 50))
    screen.blit(time_text, text_rect)
    return (pygame.time.get_ticks() - player.pause_offset - menus_offset - level_up_offset) // 1000

def level_up_screen(screen, last_button_press, player, waiting_for_other=False):
    # Creates black screen with text LEVEL UP! at top
    screen.fill(BLACK)
    level_up_text = DEJAVUSANSMONO_LARGE.render('LEVEL UP!', True, WHITE)
    text_rect = level_up_text.get_rect(center=(SCREEN_WIDTH // 2, 50))
    screen.blit(level_up_text, text_rect)

    num_upgrades = 3 if player.level >= 3 else 5  # Determine number of upgrades based on level
    # Selects upgrades for this level up screen if not already selected
    if not player.available_upgrades:
        player.available_upgrades = sample(['1', '2', '3', '4', '5', '6', '7'], num_upgrades)
    upgrade_buttons = []
    start_x = (SCREEN_WIDTH - (80 * num_upgrades + 20 * (num_upgrades - 1))) // 2  # Button size 80, spacing 20
    start_y = 150

    # Initialises function attributes
    if not hasattr(level_up_screen, 'selected_upgrade'):
        level_up_screen.selected_upgrade = None
    if not hasattr(level_up_screen, 'error_message'):
        level_up_screen.error_message = False

    for i, upgrade_id in enumerate(player.available_upgrades):
        x = start_x + i * 100  # 100 = spacing + button size
        btn = ImageButton(x, start_y, 80, 80, UPGRADES[upgrade_id]['image'])

        if level_up_screen.selected_upgrade == upgrade_id:
            btn.selected = True
        upgrade_buttons.append((btn, upgrade_id))

        btn.draw(screen)  # Draws the button

        # Draw name and description
        name_text = DEJAVUSANSMONO_MINI.render(UPGRADES[upgrade_id]['name'], True, WHITE)
        name_rect = name_text.get_rect(center=(x + 80 // 2, start_y + 80 + 15))
        screen.blit(name_text, name_rect)

        # Splits the words into a list to seperate them, if necessary, onto two lines
        desc_words = UPGRADES[upgrade_id]['description'].split()
        line1 = ' '.join(desc_words[:2])
        line2 = ' '.join(desc_words[2:]) if len(desc_words) > 2 else ''

        desc_text1 = DEJAVUSANSMONO_MINI.render(line1, True, WHITE)
        desc_rect1 = desc_text1.get_rect(center=(x + 80 // 2, start_y + 80 + 40))
        screen.blit(desc_text1, desc_rect1)

        if line2:
            desc_text2 = DEJAVUSANSMONO_MINI.render(line2, True, WHITE)
            desc_rect2 = desc_text2.get_rect(center=(x + 80 // 2, start_y + 80 + 60))
            screen.blit(desc_text2, desc_rect2)

    # Create confirm button
    confirm_button = Button(x=50, y=350, width=400, height=80, text='CONFIRM')
    confirm_button.draw(screen)

    # Waiting message
    if waiting_for_other:
        waiting_text = DEJAVUSANSMONO_SMALL.render('Waiting for other player...', True, YELLOW)
        waiting_rect = waiting_text.get_rect(center=(SCREEN_WIDTH // 2, 450))
        screen.blit(waiting_text, waiting_rect)

    # Display error message if no upgrade selected
    if level_up_screen.error_message and not waiting_for_other:
        error_text = DEJAVUSANSMONO_SMALL.render('Please select an upgrade first', True, RED)
        error_rect = error_text.get_rect(center=(SCREEN_WIDTH // 2, 450))
        screen.blit(error_text, error_rect)

    # Handle button presses
    for button, upgrade_id in upgrade_buttons:
        pressed, last_button_press = button.is_pressed(last_button_press)
        if pressed:
            # Keeps through iterations
            level_up_screen.selected_upgrade = upgrade_id

    level_up_screen.error_message = False

    # Handle confirm button
    confirm_pressed, last_button_press = confirm_button.is_pressed(last_button_press)
    if confirm_pressed and not waiting_for_other:
        if level_up_screen.selected_upgrade:
            selected = level_up_screen.selected_upgrade
            level_up_screen.selected_upgrade = None
            level_up_screen.error_message = False
            return 'confirmed', selected, last_button_press
        else:
            level_up_screen.error_message = True

    return None, None, last_button_press
