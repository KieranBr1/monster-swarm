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
