"""Headless visual playtest: render real frames and save PNGs."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
from warops.config import WINDOW_W, WINDOW_H, MAP_H, TILE_SIZE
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

# STANDBY menu (new)
menu = MenuModel()
menu.handle_key("2")  # CRIMSON selected, stage -> difficulty
render_standby(screen, menu, font, small_font, time_sec=0.1)
pygame.image.save(screen, os.path.join(outdir, "wop_standby.png"))

game = GameState(seed=3, player_nation="AZURE", ai_nation="CRIMSON", difficulty="normal")
ai = AIController("CRIMSON", "normal")
ui = UI()
game.start_buildup()

# Frame 1: early buildup (before missiles fly)
render(screen, game, font, small_font)
pygame.image.save(screen, os.path.join(outdir, "wop_buildup.png"))

# Advance deterministically until ATTACK begins, then step until the frame
# has multiple missiles AND an active explosion (deterministic pick, not hope).
while game.phase != "ATTACK" and game.time < 400:
    if game.phase == "BUILDUP":
        ai.buildup_actions(game)
    game.update(0.1)

attack_frame = None
for _ in range(800):
    if game.phase == "ATTACK":
        ai.attack_actions(game)
        # force extra launches so >=3 missiles are in flight
        if len(game.missiles) < 3:
            strike_units = [u for u in game.nations[game.ai_nation]["units"]
                            if u.alive and u.warhead_count > 0 and u.kind in ("silo", "sub", "bomber")]
            enemy_cities = [c for name, n in game.world["nations"].items()
                             if name != game.ai_nation for c in n.cities if c.alive]
            enemy_cities.sort(key=lambda c: c.population, reverse=True)
            for k, u in enumerate(strike_units[: max(0, 3 - len(game.missiles))]):
                if enemy_cities:
                    game.launch(game.ai_nation, enemy_cities[k % len(enemy_cities)], unit=u)
    game.update(0.1)
    if len(game.missiles) >= 3 and sum(1 for e in game.explosions if e["age"] < 3.5) >= 2:
        attack_frame = (game.missiles[:], [dict(e) for e in game.explosions])
        break

render(screen, game, font, small_font)
pygame.display.flip()
pygame.image.save(screen, os.path.join(outdir, "wop_attack.png"))

# HUD close-up: crop the bottom HUD band
hud_rect = (0, MAP_H * TILE_SIZE - 20, WINDOW_W, 170)
hud_surface = screen.subsurface(hud_rect).copy()
pygame.image.save(hud_surface, os.path.join(outdir, "wop_hud.png"))

# Advance until aftermath (missiles resolve)
steps = 0
while game.phase != "AFTERMATH" and steps < 20000:
    if game.phase == "BUILDUP":
        ai.buildup_actions(game)
    if game.phase == "ATTACK":
        ai.attack_actions(game)
    game.update(0.1)
    steps += 1

render(screen, game, font, small_font)
pygame.image.save(screen, os.path.join(outdir, "wop_aftermath.png"))

pygame.quit()
print("saved to", outdir)
print("attack frame:", attack_frame if attack_frame else "no good frame (kept last)")
