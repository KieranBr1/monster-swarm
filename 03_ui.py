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
