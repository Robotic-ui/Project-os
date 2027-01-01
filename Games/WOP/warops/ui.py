"""Input handling, HUD updates, and menus for WOP."""

import pygame

from .menu import MenuModel


def _normalize_key(key):
    if key == pygame.K_RETURN or key == pygame.K_KP_ENTER:
        return "enter"
    if key == pygame.K_SPACE:
        return "space"
    if key == pygame.K_q:
        return "q"
    if key == pygame.K_f1:
        return "f1"
    if key == pygame.K_f2:
        return "f2"
    if key == pygame.K_f3:
        return "f3"
    if key == pygame.K_RIGHT:
        return "right"
    if key == pygame.K_LEFT:
        return "left"
    if pygame.K_1 <= key <= pygame.K_4:
        return str(key - pygame.K_1 + 1)
    if key == pygame.K_t:
        return "t"
    if key == pygame.K_g:
        return "g"
    if key == pygame.K_h:
        return "h"
    if key == pygame.K_ESCAPE:
        return "escape"
    return None


class UI:
    """Handles events and input for the game loop."""

    def __init__(self):
        self.menu = MenuModel()
        self.paused = False
        self.speed = 1
        self.grid_on = True

    def handle_event(self, event, game=None):
        """Process a pygame event. Returns True if game should quit.

        In STANDBY (game is None) keys go to the menu; returns True only
        when the menu quits or pygame quits.
        """
        if event.type == pygame.QUIT:
            return True
        if event.type == pygame.KEYDOWN:
            key = _normalize_key(event.key)
            if game is None:
                if key is None:
                    return False
                self.menu.handle_key(key)
                if self.menu.quit:
                    return True
                return False
            if key in ("enter", "space"):
                self.paused = not self.paused
            elif key == "escape" or key == "q":
                return True
            elif key == "t":
                self.speed = 1 if self.speed == 4 else self.speed * 2
            elif key == "g":
                self.grid_on = not self.grid_on
            elif key == "h":
                game.log_msg("H: controls")
        return False

    def draw(self, screen, game, font, small_font):
        """Draw the help overlay if H was pressed recently."""
        if game is not None and game.log and game.log[-1].startswith("H:"):
            screen.blit(small_font.render("CONTROLS: click=select/launch, SPACE=pause, ESC=quit, T=speed, G=grid, H=help", True, (220, 255, 230)), (10, 0))
