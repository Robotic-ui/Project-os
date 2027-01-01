"""WOP entry point: python main.py [--smoke] [--frames N]"""
import sys
import os

# cwd-independent imports (launched from Project-os root via os.startfile/subprocess)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
from warops.config import WINDOW_W, WINDOW_H, BLACK
from warops.phases import GameState
from warops.ai import AIController
from warops.render import render
from warops.ui import UI


def run_smoke(frames=10):
    """Run a few frames headless (dummy SDL driver) and quit."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    pygame.display.set_caption("WOP")
    font = pygame.font.SysFont("monospace", 16)
    small_font = pygame.font.SysFont("monospace", 13)
    game = GameState(seed=1, player_nation="AZURE", ai_nation="CRIMSON", difficulty="normal")
    ai = AIController("CRIMSON", "normal")
    ui = UI()
    game.start_buildup()
    clock = pygame.time.Clock()
    for _ in range(frames):
        for event in pygame.event.get():
            if ui.handle_event(event, game):
                pygame.quit()
                return 0
        if not ui.paused:
            game.update(0.1)
            if game.phase == "BUILDUP":
                ai.buildup_actions(game)
            if game.phase == "ATTACK":
                ai.attack_actions(game)
        render(screen, game, font, small_font)
        clock.tick(60)
    pygame.quit()
    return 0


def run_main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    pygame.display.set_caption("WOP")
    font = pygame.font.SysFont("monospace", 16)
    small_font = pygame.font.SysFont("monospace", 13)
    game = GameState(seed=1, player_nation="AZURE", ai_nation="CRIMSON", difficulty="normal")
    ai = AIController("CRIMSON", "normal")
    ui = UI()
    game.start_buildup()
    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if ui.handle_event(event, game):
                running = False
        if not ui.paused:
            dt = 0.1 * ui.speed
            game.update(dt)
            if game.phase == "BUILDUP":
                ai.buildup_actions(game)
            if game.phase == "ATTACK":
                ai.attack_actions(game)
        render(screen, game, font, small_font)
        ui.draw(screen, game, font, small_font)
        clock.tick(60)
    pygame.quit()
    return 0


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        frames = 10
        if "--frames" in sys.argv:
            frames = int(sys.argv[sys.argv.index("--frames") + 1])
        sys.exit(run_smoke(frames))
    else:
        sys.exit(run_main())
