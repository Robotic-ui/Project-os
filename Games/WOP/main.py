"""WOP entry point: python main.py [--smoke] [--frames N]"""
import sys
import os

# cwd-independent imports (launched from Project-os root via os.startfile/subprocess)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame

from warops.world import WINDOW_W, WINDOW_H

try:
    from warops.config import BLACK, NATIONS
except Exception:
    BLACK = (0, 0, 0)
    NATIONS = ["USA", "RUSSIA", "CHINA", "UK"]

from warops.phases import GameState
from warops.ai import AIController
from warops.render import render, render_standby
from warops.ui import UI


def run_smoke(frames=10):
    """Run a few frames headless (dummy SDL driver) and quit."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    pygame.display.set_caption("WOP")
    font = pygame.font.SysFont("monospace", 24)
    small_font = pygame.font.SysFont("monospace", 20)
    game = GameState(seed=1, player_nation="USA", ai_nation="RUSSIA", difficulty="normal")
    ai = AIController("RUSSIA", "normal")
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
            try:
                if game.phase == "BUILDUP":
                    ai.buildup_actions(game)
                if game.phase == "ATTACK":
                    ai.attack_actions(game)
            except Exception:
                pass  # W1 mid-flight: AI may not be ready
        render(screen, game, font, small_font)
        ui.draw(screen, game, font, small_font)
        clock.tick(60)
    pygame.quit()
    return 0


def run_main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    pygame.display.set_caption("WOP")
    font = pygame.font.SysFont("monospace", 24)
    small_font = pygame.font.SysFont("monospace", 20)
    ui = UI()
    clock = pygame.time.Clock()
    game = None
    ai = None
    running = True

    # STANDBY menu
    while running and game is None:
        for event in pygame.event.get():
            if ui.handle_event(event, None):
                running = False
                break
        if not running:
            break
        if ui.menu.started:
            nation = ui.menu.nation
            idx = NATIONS.index(nation) if nation in NATIONS else 0
            ai_nation = NATIONS[(idx + 1) % len(NATIONS)]
            difficulty = ui.menu.difficulty
            game = GameState(seed=1, player_nation=nation, ai_nation=ai_nation, difficulty=difficulty)
            ai = AIController(ai_nation, difficulty)
            game.start_buildup()
            ui.paused = False
            ui.speed = 1
        if game is None:
            render_standby(screen, ui.menu, font, small_font, pygame.time.get_ticks() / 1000.0)
            clock.tick(60)

    # main game loop
    while running and game is not None:
        for event in pygame.event.get():
            if ui.handle_event(event, game):
                running = False
                break
        if not running:
            break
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
    try:
        if "--smoke" in sys.argv:
            frames = 10
            if "--frames" in sys.argv:
                frames = int(sys.argv[sys.argv.index("--frames") + 1])
            sys.exit(run_smoke(frames))
        else:
            sys.exit(run_main())
    except SystemExit:
        raise
    except Exception:
        # Keep the console open with the traceback instead of flashing shut
        import traceback
        traceback.print_exc()
        try:
            input("WOP crashed - press Enter to close.")
        except EOFError:
            pass
