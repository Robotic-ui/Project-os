"""Headless visual playtest: render real frames and save PNGs."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame

from warops.world import WINDOW_W, WINDOW_H, WORLD_H

try:
    from warops.config import NATIONS, NATION_COLORS, START_POINTS
except Exception:
    NATIONS = ["USA", "RUSSIA", "CHINA", "UK"]
    NATION_COLORS = {"USA": (80, 160, 255), "RUSSIA": (255, 60, 60),
                     "CHINA": (255, 176, 0), "UK": (60, 220, 90)}
    START_POINTS = 100

from warops.phases import GameState
from warops.ai import AIController
from warops.render import render, render_standby
from warops.menu import MenuModel
from warops.ui import UI

outdir = os.path.join(os.environ.get("TMPDIR", os.path.expanduser("~/AppData/Local/hermes/cache/scratch")), "wop_shots")
if not os.path.isdir(outdir):
    outdir = os.path.join(os.path.expanduser("~"), "AppData", "Local", "hermes", "cache", "scratch", "wop_shots")
os.makedirs(outdir, exist_ok=True)

pygame.init()
screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
font = pygame.font.SysFont("monospace", 22)
small_font = pygame.font.SysFont("monospace", 18)

# STANDBY menu
menu = MenuModel()
menu.handle_key("2")  # RUSSIA selected, stage -> difficulty
render_standby(screen, menu, font, small_font, time_sec=0.1)
pygame.image.save(screen, os.path.join(outdir, "wop_standby.png"))

game = GameState(seed=3, player_nation="USA", ai_nation="RUSSIA", difficulty="normal")
ai = AIController("RUSSIA", "normal")
ui = UI()
game.start_buildup()

# Deploy a few player units so the buildup frame shows them
try:
    game.deploy_unit("USA", "silo", 100, 200)
    game.deploy_unit("USA", "sub", 150, 300)
    game.deploy_unit("USA", "bomber", 120, 180)
    game.deploy_unit("USA", "aa", 100, 240)
except Exception:
    pass

# Frame 1: buildup with deployed units
render(screen, game, font, small_font)
pygame.display.flip()
pygame.image.save(screen, os.path.join(outdir, "wop_buildup.png"))

# Advance until ATTACK begins
while game.phase != "ATTACK" and game.time < 400:
    if game.phase == "BUILDUP":
        try:
            ai.buildup_actions(game)
        except Exception:
            pass  # W1 mid-flight: AI may not be ready
    game.update(0.1)

# Step until the frame has missiles AND explosions
for _ in range(2000):
    if game.phase == "ATTACK":
        try:
            ai.attack_actions(game)
        except Exception:
            pass
    game.update(0.1)
    if len(game.missiles) >= 2 and len(game.explosions) >= 1:
        break

# Ensure a death counter exists for the attack frame (W1 may not have landed §7 yet)
counters = getattr(game, "death_counters", None)
if not counters and game.explosions:
    # pick the city nearest the first explosion
    ex = game.explosions[0]
    best = None
    best_d = None
    for c in game.world["cities"]:
        d = ((c.x - ex["x"]) ** 2 + (c.y - ex["y"]) ** 2) ** 0.5
        if best_d is None or d < best_d:
            best_d = d
            best = c
    if best is not None:
        try:
            game.death_counters.append({"city": best, "dead": 1200, "until": game.time + 30.0})
        except AttributeError:
            pass

render(screen, game, font, small_font)
pygame.display.flip()
pygame.image.save(screen, os.path.join(outdir, "wop_attack.png"))

# Frame 2: city popup open
ui.popup_city = None
for c in game.world["cities"]:
    if c.faction == "USA" and c.alive:
        ui.popup_city = c
        break
render(screen, game, font, small_font)
ui.draw(screen, game, font, small_font)
pygame.display.flip()
pygame.image.save(screen, os.path.join(outdir, "wop_popup.png"))
ui.popup_city = None

# Advance until AFTERMATH
steps = 0
while game.phase != "AFTERMATH" and steps < 40000:
    if game.phase == "BUILDUP":
        try:
            ai.buildup_actions(game)
        except Exception:
            pass
    if game.phase == "ATTACK":
        try:
            ai.attack_actions(game)
        except Exception:
            pass
    game.update(0.1)
    steps += 1

render(screen, game, font, small_font)
pygame.display.flip()
pygame.image.save(screen, os.path.join(outdir, "wop_aftermath.png"))

pygame.quit()
print("saved to", outdir)
