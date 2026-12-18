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
