"""Input handling, HUD updates, and menus for WOP."""

import pygame


class UI:
    """Handles events and input for the game loop."""

    def __init__(self):
        self.paused = False
        self.speed = 1
        self.grid_on = True

    def handle_event(self, event, game):
        """Process a pygame event. Returns True if game should quit."""
        if event.type == pygame.QUIT:
            return True
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.paused = not self.paused
            elif event.key == pygame.K_ESCAPE:
                return True
            elif event.key == pygame.K_t:
                self.speed = 1 if self.speed == 4 else self.speed * 2
            elif event.key == pygame.K_g:
                self.grid_on = not self.grid_on
            elif event.key == pygame.K_h:
                game.log_msg("H: controls")
        return False

    def draw(self, screen, game, font, small_font):
        """Draw the help overlay if H was pressed recently."""
        if game.log and game.log[-1].startswith("H:"):
            screen.blit(small_font.render("CONTROLS: click=select/launch, SPACE=pause, ESC=quit, T=speed, G=grid, H=help", True, (220, 255, 230)), (10, 0))
