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

