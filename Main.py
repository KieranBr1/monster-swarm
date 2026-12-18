# *** Libraries ***
import pygame  # Game logic and GUI
import socket  # Multiplayer

socket.setdefaulttimeout(None)
from pickle import loads, dumps  # Sending of data
from threading import Thread  # Running subprograms in the background
from random import choice, randint, shuffle, seed, sample
from math import atan2, cos, sin, degrees, sqrt, ceil

pygame.init()  # Initialises pygame

# *** Constants ***
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREY = (76, 74, 74)
BLUE = (0, 0, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
PINK = (255, 192, 203)

SCREEN_WIDTH = 500
SCREEN_HEIGHT = 500
MAP_SIZE = 50
TILE_SIZE = 60
DEJAVUSANSMONO_LARGE = pygame.font.SysFont('dejavusansmono', 80)
DEJAVUSANSMONO_SMALL = pygame.font.SysFont('dejavusansmono', 20)
DEJAVUSANSMONO_MINI = pygame.font.SysFont('dejavusansmono', 9)
BUTTON_COOLDOWN = 300

FLAIR_TEXT = [
    'Pink XP is worth 10 Green',
    'Blue XP is worth 4 Green',
    'Base sword damage is 75',
    'Base bullet damage is 50',
    'Enemies have 100 health',
    'Face the enemy to sword attack them',
    'Turn off the music on the pause screen',
    'Turn off damage number on the pause screen',
    'Upgrade area attack to increase it radius',
    'Upgrade seeking attack to lower cooldown',
    'Get health boost to regain health',
    'Bosses spawn every 30 seconds',
    'Use WASD to move',
    'Use space to attack'
]

# *** Audio ***
button_sfx = pygame.mixer.Sound('Sound/beep.wav')
death_sfx = pygame.mixer.Sound('Sound/death.mp3')
death_sfx_played = False
level_up_sfx = pygame.mixer.Sound('Sound/level_up.mp3')
level_up_sfx_played = False  # Client exclusive
sword_sfx = pygame.mixer.Sound('Sound/sword.mp3')
gunshot_sfx = pygame.mixer.Sound('Sound/gunshot.mp3')
background_music = pygame.mixer.Sound('Sound/background.mp3')

# Screen initialised
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption('Monster Swarm')


# *** Images ***
def load_sprite_sheet(sheet, frame_width, frame_height, num_frames, scale):
    frames = []
    for i in range(num_frames):  # Takes each frame of the sprite sheet and stores it in a list
        frame = sheet.subsurface(pygame.Rect(i * frame_width, 0, frame_width, frame_height))
        # Trims the area by removing all the transparent pixels surrounding the image
        trimmed_frame = frame.subsurface(frame.get_bounding_rect()).copy()
        if scale:  # Scales tiles
            trimmed_frame = pygame.transform.scale(trimmed_frame, (TILE_SIZE, TILE_SIZE))

        frames.append(trimmed_frame)  # Adds frame to the list
    return frames


# Icons
sword_icon = pygame.image.load('Images/sword_icon.png').convert_alpha()
test_icon = pygame.image.load('Images/test.png').convert_alpha()
gun_image = pygame.image.load('Images/gun.png').convert_alpha()
pause_icon = pygame.image.load('Images/pause.png').convert_alpha()
resume_icon = pygame.image.load('Images/resume.png').convert_alpha()
music_on_icon = pygame.image.load('Images/music.png').convert_alpha()
music_off_icon = pygame.image.load('Images/no_music.png').convert_alpha()
damage_numbers_on_icon = pygame.image.load('Images/damage_number_on.png').convert_alpha()
damage_numbers_off_icon = pygame.image.load('Images/damage_number_off.png').convert_alpha()
health_icon = pygame.image.load('Images/Upgrade_Icons/Health.png').convert_alpha()
speed_icon = pygame.image.load('Images/Upgrade_Icons/Speed.png').convert_alpha()
damage_icon = pygame.image.load('Images/Upgrade_Icons/Damage.png').convert_alpha()
xp_icon = pygame.image.load('Images/Upgrade_Icons/XP.png').convert_alpha()
cooldown_icon = pygame.image.load('Images/Upgrade_Icons/Cooldown.png').convert_alpha()
area_attack_icon = pygame.image.load('Images/Upgrade_Icons/Area_Attack.png').convert_alpha()
seeking_attack_icon = pygame.image.load('Images/Upgrade_Icons/Seeking_Attack.png').convert_alpha()

player_animations = {
    'idle': load_sprite_sheet(pygame.image.load('Images/Player/Idle.png').convert_alpha(), 100, 100, 6, False),
    'walk': load_sprite_sheet(pygame.image.load('Images/Player/Walk.png').convert_alpha(), 100, 100, 8, False),
    'sword_attack': load_sprite_sheet(pygame.image.load('Images/Player/Attack.png').convert_alpha(), 100, 100, 6, False)
}
client_animations = {
    'idle': load_sprite_sheet(pygame.image.load('Images/Player2/Idle.png').convert_alpha(), 100, 100, 6, False),
    'walk': load_sprite_sheet(pygame.image.load('Images/Player2/Walk.png').convert_alpha(), 100, 100, 8, False),
    'sword_attack': load_sprite_sheet(pygame.image.load('Images/Player2/Attack.png').convert_alpha(), 100, 100, 6,
                                      False)
}
tiles = {
    'grass': load_sprite_sheet(pygame.image.load('Images/Tiles/Grass.png').convert_alpha(), 20, 20, 3, True),
    'water': load_sprite_sheet(pygame.image.load('Images/Tiles/Water.png').convert_alpha(), 20, 20, 9, True)
}
bat_enemy = {
    'idle': load_sprite_sheet(pygame.image.load('Images/bat.png').convert_alpha(), 32, 32, 2, False)
}

# Game Upgrades
UPGRADES = {
    '1': {'name': 'Health Boost', 'description': 'Boost Health by 25', 'image': health_icon},
    '2': {'name': 'Speed Boost', 'description': 'Increase speed by 25%', 'image': speed_icon},
    '3': {'name': 'Damage Boost', 'description': 'Increase damage by 25', 'image': damage_icon},
    '4': {'name': 'XP Boost', 'description': 'Increase XP gain by 25%', 'image': xp_icon},
    '5': {'name': 'Fire Rate Boost', 'description': 'Increase fire rate by 25%', 'image': cooldown_icon},
    '6': {'name': 'Area Attack', 'description': 'Unlock/Improve: Deal damage around player', 'image': area_attack_icon},
    '7': {'name': 'Seeking Attack', 'description': 'Unlock/Improve: Kill random enemy nearby',
          'image': seeking_attack_icon}
}

# *** Variables ***
horizontal_direction, vertical_direction = '', ''
last_button_press = 0
clock = pygame.time.Clock()
# Pausing
pause_requests = {'server': False, 'client': False}
pause_start_time = 0
pause_messages = {'pause_requested_by': None, 'other_disconnected': False, 'both_leveling': False,
                  'waiting_for_other': False}
# Keys
key_pressed = {pygame.K_w: False,  # W (North)
               pygame.K_a: False,  # A (East)
               pygame.K_s: False,  # S (South)
               pygame.K_d: False,  # D (West)
               pygame.K_SPACE: False,  # Space (Attack)
               pygame.K_l: False,  # DEBUG: Kill server/local
               pygame.K_k: False,  # DEBUG:  Kill client
               pygame.K_j: False,  # DEBUG: give local/Server 100 xp
               pygame.K_h: False,  # DEBUG gives client 100 xp
               pygame.K_g: False  # DEBUG: Spawns XP orb
               }


def render_map(camera_offset):
    # Only draws tiles on the screen
    offset_x, offset_y = camera_offset
    # Calculates the start and end of the screens tiles
    start_x = max(0, offset_x // TILE_SIZE)
    start_y = max(0, offset_y // TILE_SIZE)
    end_x = min(MAP_SIZE, start_x + SCREEN_WIDTH // 2 + 2)
    end_y = min(MAP_SIZE, start_y + SCREEN_HEIGHT // 2 + 2)

    for y in range(start_y, end_y):  # Iterates through the tile map grid on screen, blitting each
        for x in range(start_x, end_x):
            if 0 <= x < MAP_SIZE and 0 <= y < MAP_SIZE:
                tile_img = tile_map[y][x]
                screen_x = (x * TILE_SIZE) - offset_x
                screen_y = (y * TILE_SIZE) - offset_y
                screen.blit(tile_img, (screen_x, screen_y))


def create_lake(tile_map):  # Map generation for water
    size = randint(10, 20)
    x, y = randint(5, MAP_SIZE - 6), randint(5, MAP_SIZE - 6)
    lake_tiles = [(x, y)]
    tile_map[x][y] = tiles['water'][0]
    directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]

    while len(lake_tiles) < size:
        x, y = choice(lake_tiles)
        shuffle(directions)
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            if 0 <= nx < MAP_SIZE and 0 <= ny < MAP_SIZE and (nx, ny) not in lake_tiles:
                lake_tiles.append((nx, ny))
                tile_map[ny][nx] = tiles['water'][0]
                break  # Stop after adding one new tile
    return tile_map


def add_water_borders(tile_map):
    for y in range(1, MAP_SIZE - 1):
        for x in range(1, MAP_SIZE - 1):
            if tile_map[y][x] == tiles['water'][0]:
                continue  # skip water tiles

            # Check surrounding tiles for water
            surroundings = {
                'N': tile_map[y - 1][x] == tiles['water'][0],
                'E': tile_map[y][x + 1] == tiles['water'][0],
                'S': tile_map[y + 1][x] == tiles['water'][0],
                'W': tile_map[y][x - 1] == tiles['water'][0],
                'NE': tile_map[y - 1][x + 1] == tiles['water'][0],
                'SE': tile_map[y + 1][x + 1] == tiles['water'][0],
                'SW': tile_map[y + 1][x - 1] == tiles['water'][0],
                'NW': tile_map[y - 1][x - 1] == tiles['water'][0],
            }

            cardinal = [d for d in ['N', 'E', 'S', 'W'] if surroundings[d]]
            ordinal = [d for d in ['NE', 'SE', 'SW', 'NW'] if surroundings[d]]

            # A corner is placed if it is ordinal to one water tile and cardinal to none
            if len(ordinal) == 1 and len(cardinal) == 0:
                if surroundings['SE']:
                    tile_map[y][x] = tiles['water'][2]
                elif surroundings['NE']:
                    tile_map[y][x] = tiles['water'][4]
                elif surroundings['NW']:
                    tile_map[y][x] = tiles['water'][6]
                elif surroundings['SW']:
                    tile_map[y][x] = tiles['water'][8]

            # Vertical/horizontal if only one cardinal to one water tile
            if len(cardinal) == 1:
                if surroundings['N']:
                    tile_map[y][x] = tiles['water'][5]
                elif surroundings['E']:
                    tile_map[y][x] = tiles['water'][3]
                elif surroundings['S']:
                    tile_map[y][x] = tiles['water'][1]
                elif surroundings['W']:
                    tile_map[y][x] = tiles['water'][7]

    for y in range(1, MAP_SIZE - 1):
        for x in range(1, MAP_SIZE - 1):
            if tile_map[y][x] in tiles['water']:
                continue  # skip water tiles

            # Check surrounding tiles for water
            surroundings = {
                'N': tile_map[y - 1][x] == tiles['water'][0],
                'E': tile_map[y][x + 1] == tiles['water'][0],
                'S': tile_map[y + 1][x] == tiles['water'][0],
                'W': tile_map[y][x - 1] == tiles['water'][0],
                'NE': tile_map[y - 1][x + 1] == tiles['water'][0],
                'SE': tile_map[y + 1][x + 1] == tiles['water'][0],
                'SW': tile_map[y + 1][x - 1] == tiles['water'][0],
                'NW': tile_map[y - 1][x - 1] == tiles['water'][0],
            }

            cardinal = [d for d in ['N', 'E', 'S', 'W'] if surroundings[d]]
            ordinal = [d for d in ['NE', 'SE', 'SW', 'NW'] if surroundings[d]]

            if len(cardinal) > 1 or len(ordinal) > 1:  # Replace with a water tile
                tile_map[y][x] = tiles['water'][0]

    return tile_map


def is_water_tile(x, y):
    tile_x = x // TILE_SIZE
    tile_y = y // TILE_SIZE

    # Checks if in bounds to prevent error
    if 0 <= tile_x < MAP_SIZE and 0 <= tile_y < MAP_SIZE:
        return tile_map[tile_y][tile_x] in tiles['water']
    return False  # Prevents moving out of bounds


def get_camera_offset(world_x, world_y):
    # Calculates the offset of the camera based on the player's position
    offset_x = world_x - SCREEN_WIDTH // 2
    offset_y = world_y - SCREEN_HEIGHT // 2

    # Limits the left and top of the screen
    offset_x = max(0, offset_x)
    offset_y = max(0, offset_y)
    # Limits the right and bottom
    offset_x = min(offset_x, MAP_SIZE * TILE_SIZE - SCREEN_WIDTH)
    offset_y = min(offset_y, MAP_SIZE * TILE_SIZE - SCREEN_HEIGHT)

    return offset_x, offset_y


def create_bar(type, x, y, current_value, total_value, size):
    bar = current_value / total_value  # Percent of bar coloured in
    if type == 'health':  # Health bar
        pygame.draw.rect(screen, BLACK, (x - 2, y - 2, 154 if size == 'normal' else 104, 24))  # Border bar
        pygame.draw.rect(screen, RED, (x, y, 150 if size == 'normal' else 100, 20))
        pygame.draw.rect(screen, GREEN, (x, y, 150 * bar if size == 'normal' else 100 * bar, 20))
    elif type == 'xp':  # XP bar
        pygame.draw.rect(screen, BLACK, (x - 2, y - 2, 154 if size == 'normal' else 104, 24))  # Border bar
        pygame.draw.rect(screen, GREY, (x, y, 150 if size == 'normal' else 100, 20))
        pygame.draw.rect(screen, BLUE, (x, y, 150 * bar if size == 'normal' else 100 * bar, 20))


# Button class for menus
class Button:
    def __init__(self, x, y, width, height, text):
        self.rect = pygame.Rect(x, y, width, height)  # Creates the rectangle for the button
        self.text = text
        self.clicked = False

    def draw(self, screen):
        pygame.draw.rect(screen, GREY, self.rect)  # Draws rectangle for button
        text_to_draw = DEJAVUSANSMONO_LARGE.render(self.text, True, WHITE)  # Returns a surface that can be drawn
        text_rect = text_to_draw.get_rect(center=self.rect.center)
        screen.blit(text_to_draw, text_rect)  # Draws the text over the rectangle

    def is_pressed(self, last_button_press):
        pos = pygame.mouse.get_pos()
        # Checks if the mouse is colliding with the buttons rectangle and that the button cooldown has been reached
        if self.rect.collidepoint(pos) and int(pygame.time.get_ticks() - BUTTON_COOLDOWN) > last_button_press:
            # Left mouse button is currently down and not already being clicked
            if pygame.mouse.get_pressed()[0] == 1 and not self.clicked:
                self.clicked = True
                last_button_press = pygame.time.get_ticks()
                button_sfx.play()  # Button click SFX
                return True, last_button_press
            elif pygame.mouse.get_pressed()[0] == 0:  # Left mouse button isn't down
                self.clicked = False  # Resets the is clicked flag

        return False, last_button_press


# Button subclass with an image instead of text
class ImageButton(Button):
    def __init__(self, x, y, width, height, image):
        super().__init__(x, y, width, height,
                         text=None)  # Inherits methods and attributes (importantly the is_pressed method)
        self.image = pygame.transform.scale(image, (width, height))
        self.selected = False

    def change_image(self, new_image, width, height):
        self.image = pygame.transform.scale(new_image, (width, height))

    def draw(self, screen):
        screen.blit(self.image, self.rect)
        if self.selected:
            pygame.draw.rect(screen, BLUE, self.rect, 4)  # Blue border to indicate chosen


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


# *** Objects ***
# * Buttons *
# Main menus
Back_Button = Button(x=100, y=320, width=300, height=100, text='BACK')
Start_Button = Button(x=100, y=100, width=300, height=100, text='START')
Quit_Button = Button(x=100, y=300, width=300, height=100, text='QUIT')
Single_Button = Button(x=100, y=80, width=300, height=100, text='SINGLE')
Multi_Button = Button(x=100, y=200, width=300, height=100, text='MULTI')
Server_Button = Button(x=100, y=80, width=300, height=100, text='SERVER')
Client_Button = Button(x=100, y=200, width=300, height=100, text='CLIENT')
Play_Button = Button(x=100, y=200, width=300, height=100, text='PLAY')
Sword_Button = ImageButton(x=100, y=80, width=80, height=80, image=sword_icon)
Gun_Button = ImageButton(x=200, y=80, width=80, height=80, image=gun_image)
Test_Button2 = ImageButton(x=300, y=80, width=80, height=80, image=test_icon)
Music_Button = ImageButton(x=430, y=20, width=54, height=54, image=music_on_icon)
Damage_Numbers_Button = ImageButton(x=20, y=20, width=54, height=54, image=damage_numbers_on_icon)

# Gameplay
Pause_Button = ImageButton(x=10, y=10, width=40, height=40, image=pause_icon)
Resume_Button = Button(x=100, y=100, width=300, height=100, text='RESUME')
Quit_To_Menus_Button = Button(x=100, y=300, width=300, height=100, text='QUIT')

map_centre = MAP_SIZE * TILE_SIZE // 2
player1 = Player(x=map_centre, y=map_centre, scale=3, speed=3, animations=player_animations, max_health=100)
player2 = Player(x=map_centre + 10, y=map_centre, scale=3, speed=3, animations=client_animations, max_health=100)
xp_orbs = []
damage_numbers = []

enemies = []
music_on = True
damage_numbers_on = True

# Timer
menus_offset = 0
level_up_offset = 0
level_up_start = 0

# Spawning
last_spawn = 0
spawn = 10
boss_spawn = 0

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
