class Entity(pygame.sprite.Sprite):
    def __init__(self, x, y, scale, speed, animations, max_health):
        pygame.sprite.Sprite.__init__(self)  # Inherits all of pygame's built in sprite functions
        # Animations
        # Iterates through each frame of each animation passed in, scaling it by the scale parameter
        self.animations = {
            key: [pygame.transform.scale(frame, (int(frame.get_width() * scale), int(frame.get_height() * scale)))
                  for frame in frames]
            for key, frames in animations.items()  # Returns all pairs (key and value)
        }
        self.animation_state = 'idle'
        self.frame_index = 0
        self.animation_timer = 0
        self.animation_speed = 100  # Changes frame every 100 ms
        self.flip = False
        self.image = self.animations[self.animation_state][0]  # Idle frame 1
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = speed
        self.max_health = max_health
        self.health = max_health

    def change_animation(self, new_animation):
        if new_animation != self.animation_state:  # Isn't the same animation
            # Resets values to start new animation
            self.animation_state = new_animation
            self.frame_index = 0
            self.animation_timer = pygame.time.get_ticks() - getattr(self, 'pause_offset', 0)

    def update_animation(self):
        current_time = pygame.time.get_ticks() - getattr(self, 'pause_offset', 0)
        frames = self.animations[self.animation_state]
        if current_time - self.animation_timer > self.animation_speed:  # Frame changes
            #  Increments to the next frame or loops back round if the final frame has played
            self.frame_index = (self.frame_index + 1) if self.frame_index + 1 < len(frames) else 0
            self.image = frames[self.frame_index]
            self.animation_timer = current_time

    def draw(self, screen, paused=False):
        if not paused:  # Only updates if not paused
            self.update_animation()  # Increments the animation frame if necessary
        screen.blit(pygame.transform.flip(self.image, self.flip, False), self.rect)  # Flips the image if necessary


class Enemy(Entity):
    def __init__(self, x, y, scale, speed, animations, max_health):
        super().__init__(x, y, scale, speed, animations, max_health)
        self.world_x = x
        self.world_y = y
        self.rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

    def move(self, players):
        if len(players) == 1:  # single-player

            dx = players[0].world_x - self.world_x
            dy = players[0].world_y - self.world_y

            distance = sqrt(dx ** 2 + dy ** 2)

            if distance != 0:  # On the player
                dx /= distance
                dy /= distance

            self.world_x += dx * self.speed
            self.world_y += dy * self.speed

            if dx < 0:  # Calculates whether the sprite should be flipped or not
                self.flip = True
            if dx > 0:
                self.flip = False

    def check_collision(self, player):
        distance = sqrt(
            (self.world_x - player.world_x) ** 2 + (self.world_y - player.world_y) ** 2)  # Pythagoras' theoreom
        if distance < 29:
            return True  # Deal damage
        return False


class Player(Entity):
    def __init__(self, x, y, scale, speed, animations, max_health):
        super().__init__(x, y, scale, speed, animations, max_health)
        # Tracks coordinates on the map, not on the screen
        self.pause_offset = 0  # Necessary for the cooldowns
        self.world_x = x
        self.world_y = y
        self.max_xp = 100  # Placeholder
        self.xp = 0
        self.sword_attacking = False
        self.sword_attack_start = 0
        self.gun = None
        # Leveling up
        self.level = 1
        self.upgrades = []  # Currently had upgrades
        self.available_upgrades = []  # Upgrades for selection (3/5)
        self.level_up = False  # Displaying level up screen
        self.xp_multiplier = 1
        self.damage_addition = 0
        # Passive attacks
        self.area_attack_radius = 0
        self.area_attack_cooldown = 3000  # 3 seconds
        self.last_area_attack = 0
        self.seeking_attack_on = False
        self.seeking_attack_cooldown = 3000  # 3 seconds
        self.last_seeking_attack = 0

    def equip_gun(self, gun_image, scale):
        self.gun = Gun(gun_image, scale)  # Creates a gun instance

    def shoot_gun(self):
        if self.gun and self.health > 0:
            self.gun.shoot(self.world_x, self.world_y)

    def update_gun(self, mouse_pos, screen, camera_offset):
        if self.gun:
            # Gets players coordinates and calls the gun update method, then draws the gun
            screen_x = self.world_x - camera_offset[0]
            screen_y = self.world_y - camera_offset[1]
            self.gun.update(screen_x, screen_y, mouse_pos)
            self.gun.draw(screen)
            self.gun.draw_bullets(screen, camera_offset)

    def move(self, vertical_direction, horizontal_direction):
        # Applies components to copy of the player character and then checks validity
        dx, dy = 0, 0  # Change in position
        # Vertical component
        if vertical_direction == 'north':
            dy -= self.speed
        elif vertical_direction == 'south':
            dy += self.speed

        new_y = self.world_y + dy
        # Checks isn't a water tile and isn't out of bounds
        if not is_water_tile(self.world_x, new_y) and 25 <= new_y < MAP_SIZE * TILE_SIZE - 25:
            self.world_y = new_y  # Updates player's position

        # Horizontal component
        if horizontal_direction == 'east':
            dx += self.speed
        elif horizontal_direction == 'west':
            dx -= self.speed

        new_x = self.world_x + dx
        # Checks isn't a water tile and isn't out of bounds
        if not is_water_tile(new_x, self.world_y) and 25 <= new_x < MAP_SIZE * TILE_SIZE - 25:
            self.world_x = new_x  # Updates player's position

    def sword_attack(self, enemies, damage_addition=0):  # Runs when spacebar is pressed
        self.change_animation('sword_attack')
        self.sword_attacking = True
        self.sword_attack_start = pygame.time.get_ticks() - self.pause_offset

        for enemy in enemies:
            if enemy.health <= 0:
                continue
            distance = sqrt(
                (self.world_x - enemy.world_x) ** 2 + (self.world_y - enemy.world_y) ** 2)  # Pythagoras' theoreom
            if distance < 80:  # Player in range
                # Ensures the player is facing the enemy
                if (self.flip and self.world_x - enemy.world_x > 0) or (
                        not self.flip and self.world_x - enemy.world_x < 0):
                    enemy.health -= (75 + damage_addition)
                    damage_numbers.append(
                        Damage_Number(enemy.world_x, enemy.world_y, (75 + damage_addition), self.sword_attack_start))

    def area_attack(self, enemies, screen, camera_offset):
        if self.area_attack_radius == 0:
            return  # The attack is locked

        current_time = pygame.time.get_ticks() - self.pause_offset  # Prevents pause scumming
        if pygame.time.get_ticks() - self.last_area_attack < 1000:  # Shows border for 1s
            # Draws semi-tranparent red circle
            circle_surface = pygame.Surface((self.area_attack_radius * 2, self.area_attack_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(circle_surface, (255, 0, 0, 50), (self.area_attack_radius, self.area_attack_radius),
                               self.area_attack_radius)

            screen_x = self.world_x - camera_offset[0] - self.area_attack_radius
            screen_y = self.world_y - camera_offset[1] - self.area_attack_radius
            screen.blit(circle_surface, (screen_x, screen_y))

        if current_time - self.last_area_attack > self.area_attack_cooldown:
            for enemy in enemies:
                if enemy.health <= 0:
                    continue  # Enemy is already dead
                distance = sqrt((self.world_x - enemy.world_x) ** 2 + (self.world_y - enemy.world_y) ** 2)
                if distance <= self.area_attack_radius:  # In attack range
                    enemy.health -= (50 + self.damage_addition)
                    damage_numbers.append(
                        Damage_Number(enemy.world_x, enemy.world_y, (50 + self.damage_addition), current_time))
            self.last_area_attack = pygame.time.get_ticks()

    def seeking_attack(self, enemies, screen, camera_offset):
        if not hasattr(self, 'target'):
            self.target = None  # Adds target if necessary

        if not self.seeking_attack_on:
            return  # Not unlocked

        current_time = pygame.time.get_ticks() - self.pause_offset
        if current_time - self.last_seeking_attack > self.seeking_attack_cooldown:
            for enemy in enemies:
                # Enemy is on screen
                if sqrt((self.world_x - enemy.world_x) ** 2 + (self.world_y - enemy.world_y) ** 2) < 250:
                    damage_numbers.append(Damage_Number(enemy.world_x, enemy.world_y, enemy.health, current_time))
                    enemy.health = 0
                    self.last_seeking_attack = current_time
                    self.target = enemy
                    break
        # Draws blue line to enemy (visual indicator)
        if pygame.time.get_ticks() - self.last_seeking_attack < 250 and self.target:
            start_pos = (self.world_x - camera_offset[0], self.world_y - camera_offset[1])
            end_pos = (self.target.world_x - camera_offset[0], self.target.world_y - camera_offset[1])
            pygame.draw.line(screen, BLUE, start_pos, end_pos, 3)

    def update_attack_state(self):  # Checks if attack is over
        if self.sword_attacking:
            attack_duration = len(self.animations['sword_attack']) * self.animation_speed
            if pygame.time.get_ticks() - self.sword_attack_start - self.pause_offset >= attack_duration:
                self.sword_attacking = False  # Attack has finished

    def apply_level_up(self, selected_upgrade, weapon_selected=None, single_player=False):
        # Handles the level up after the player choses their upgrade on the level up screen
        selected_upgrade = int(selected_upgrade)
        self.xp = 0
        self.max_xp = int(self.max_xp * 1.5)  # Increases xp requirement by 50%
        self.level += 1
        self.upgrades.append(selected_upgrade)
        self.level_up = False
        self.available_upgrades = []

        if single_player:
            # Applies upgrade
            if selected_upgrade == 1:  # Health boost
                self.max_health += 25
                self.health += 25
            elif selected_upgrade == 2:  # Speed boost
                self.speed = ceil(self.speed * 1.25)
            elif selected_upgrade == 3:  # Implement when enemies are
                self.damage_addition += 25
            elif selected_upgrade == 4:  # XP boost
                self.xp_multiplier *= 1.25
            elif selected_upgrade == 5:  # Will add for passive weapons later
                if weapon_selected == 'gun':
                    self.gun.fire_rate *= 0.75
            elif selected_upgrade == 6:
                self.area_attack_radius += 50  # Increases area attack radius
            elif selected_upgrade == 7:  # Seeking attack
                if self.seeking_attack_on:
                    self.seeking_attack_cooldown /= 2
                else:
                    self.seeking_attack_on = True


class Gun:
    def __init__(self, image, scale):
        # Prevents original image losing image quality as sprite is repeatedly rotated
        self.original_image = pygame.transform.scale(image,
                                                     (int(image.get_width() * scale), int(image.get_height() * scale)))
        self.image = self.original_image.copy()
        self.rect = self.image.get_rect()
        self.angle = 0
        self.distance_from_player = 50  # Distance from the centre
        self.bullets = []  # Stores all active bullets
        self.last_shot = 0
        self.fire_rate = 200  # Shot cooldown
        self.pause_offset = 0  # Necessary for the cooldowns

    def update(self, player_screen_x, player_screen_y, mouse_pos):
        # Calculates angle from player to the mouse
        dx = mouse_pos[0] - player_screen_x
        dy = mouse_pos[1] - player_screen_y
        self.angle = atan2(dy, dx)  # Radians

        # Position of the gun around the player
        gun_x = player_screen_x + cos(self.angle) * self.distance_from_player
        gun_y = player_screen_y + sin(self.angle) * self.distance_from_player

        # Rotate the gun
        angle_degrees = degrees(self.angle)
        if dx < 0:  # Left of the player
            flipped_image = pygame.transform.flip(self.original_image, True, False)  # Flips sprite
            self.image = pygame.transform.rotate(flipped_image, -angle_degrees + 180)
        else:  # Right of the player, no flip necessary
            self.image = pygame.transform.rotate(self.original_image, -angle_degrees)
        self.rect = self.image.get_rect(center=(gun_x, gun_y))

        # Iterates through a temporary copy of the list to prevent errors caused `by removing bullets
        for bullet in self.bullets[:]:
            bullet.update()
            bullet.check_collision(enemies, player1.damage_addition)
            if not bullet.active:
                self.bullets.remove(bullet)

    def shoot(self, player_world_x, player_world_y):
        current_time = pygame.time.get_ticks() - self.pause_offset
        if current_time - self.last_shot > self.fire_rate:  # Cooldown reached
            # Gets position on circle around player and adds 20 to reach the barrel of the gun
            bullet_x = player_world_x + cos(self.angle) * (self.distance_from_player + 15)
            bullet_y = player_world_y + sin(self.angle) * (self.distance_from_player + 15)

            bullet = Bullet(bullet_x, bullet_y, self.angle, 10)
            gunshot_sfx.play()
            self.bullets.append(bullet)  # Adds bullet instance to the bullets list
            self.last_shot = current_time  # Resets cooldown

    def draw_bullets(self, screen, camera_offset):
        for bullet in self.bullets:
            bullet.draw(screen, camera_offset)

    def draw(self, screen):
        screen.blit(self.image, self.rect)


class Bullet:
    def __init__(self, x, y, angle, speed):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = speed
        self.dx = cos(angle) * speed  # Calculates change in x each frame
        self.dy = sin(angle) * speed  # Calculates change in y each frame
        self.size = 5
        self.active = True

    def update(self):
        if self.active:
            self.x += self.dx
            self.y += self.dy

            # Out of bounds
            if self.x < 0 or self.x > MAP_SIZE * TILE_SIZE or self.y < 0 or self.y > MAP_SIZE * TILE_SIZE:
                self.active = False

    def check_collision(self, enemies, damage_addition=0):
        for enemy in enemies:  # Iterates through all enemies
            if self.active and sqrt((self.x - enemy.world_x) ** 2 + (self.y - enemy.world_y) ** 2) < 29:
                damage_numbers.append(Damage_Number(enemy.world_x, enemy.world_y, (50 + damage_addition),
                                                    pygame.time.get_ticks() - player1.pause_offset))
                enemy.health -= (50 + damage_addition)
                self.active = False
                return  # Breaks to avoid iterating through needlessly

    def draw(self, screen, camera_offset):
        if self.active:
            screen_x = self.x - camera_offset[0]
            screen_y = self.y - camera_offset[1]
            # 2*2 yellow square
            pygame.draw.rect(screen, YELLOW, (screen_x, screen_y, self.size, self.size))
