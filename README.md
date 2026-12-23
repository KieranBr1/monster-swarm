# monster-swarm
## Monster Swarm
This is my reverse bullet-hell game written in Python with Pygame called Monster Swarm. You can kill enemies, collect XP, pick upgrades and the goal is to survive for as long as you can. This is either single player or multiplayer over the same WIFI network. 

## Features
Single player and two-player multiplayer over a single WIFI network

Two weapons, a sword or a gun

Upgrades for health, speed, damage, special weapons and weapon upgrades.

Boss enemies

Randomly generated maps with lakes 

Revive tokens in multiplayer

A scoring system 

Comically bad sound effects!

## Setting up
This game requires at least Python 3. Run:

    git clone https://github.com/KieranBr1/monster-swarm.git
    cd monster-swarm
    pip install -r requirements.txt
    python main.py
	

Run the game from the project folder so it can access from Images and Sound

## Controls
Movement - WASD

Attack - Space

Aim - Mouse

Menus and upgrades - Left Click

You must be facing an enemy to hit it with the sword. Music and damage numbers can be turned off in the menus. 

## Multiplayer
Both computers need to be over the same network.

One player must select server and the other client. Connect to the server from the client using their ipv4 address.

The game uses pickle so only play with people you trust and never expose port 5555 to the internet.

## Limitations
I wrote this code and made this project a while back and while fun to make, this is quite unmaintainable. Firstly, its one giant file and due to an overreliance on global variables, would be very difficult to split up. Moreover, many functions are very large and could benefit from being split up. The program itself contains many redundancies between single and multiplayer and player1 and player2 so breaking down functions would help to reduce this. Moreover, I made this project in a limited window so it lacks the third weapon and few upgrades I wished to implement. However, this was a significant project and helped me develop the skills and mindset towards future projects and ensures I think of maintenance from day 1 to save it being such a Sisyphean task. Nevertheless, the project is still functional and is quite fun to play. 

## References 
Bat image: Caz (2023). Bat by Caz Creates Games [Game asset library]. itch.io. Available at: https://caz-creates-games.itch.io/bat [accessed 8/11/25]

Main character: Zerie (n.d.). Tiny RPG Character Asset Pack [Game asset library]. itch.io. Available at: https://zerie.itch.io/tiny-rpg-character-asset-pack [accessed 30 May 2025]

Beep sound: Quobodup (2012). Beep Tone Sound [SFX]. OpenGameArt. Available at: https://opengameart.org/content/beep-tone-sound-sfx [accessed 20 November 2025]

Level up sound: King, P. (2022). Army Rank Up 2 [SFX]. Pixabay. Available at: https://pixabay.com/sound-effects/army-rank-up-2-84543/ [accessed 20 November 2025]

Death sound: Universfield (2025). Male Death Scream Horror [SFX]. Pixabay. Available at: https://pixabay.com/sound-effects/male-death-scream-horror-352706/ [accessed 20 November 2025]

Gun sound: Universfield (2025). Gunshot [SFX]. Pixabay. Available at: https://pixabay.com/sound-effects/gunshot-352466/ [accessed 20 November 2025]

Sword sound: MusicHolder (2024). Sword Sound [SFX]. Pixabay. https://pixabay.com/sound-effects/sword-sound-260274/ Available at: [accessed 20 November 2025]

Background music: DELOSound (2025). Background Music. Pixabay. Available at: https://pixabay.com/music/beats-background-music-438663/ [accessed 20 November 2025]




