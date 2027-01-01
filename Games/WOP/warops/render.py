"""pygame renderer: ASCII map + code-generated pixel sprites, CRT palette."""

import pygame
from .config import (BLACK, GREEN, AMBER, RED, DIM_GREEN, WHITE,
                     TILE_SIZE, MAP_W, MAP_H, WINDOW_W, WINDOW_H)


def make_surface(w, h, color=BLACK):
    return pygame.Surface((w, h))


def draw_ascii_map(screen, game, font):
    """Render the 160x48 terrain grid as ASCII characters."""
    grid = game.world["grid"]
    # map occupies left ~ 1600x480 area
    map_h = MAP_H * TILE_SIZE
    for y in range(MAP_H):
        for x in range(MAP_W):
            ch = grid[y][x]
            color = GREEN if ch != "^" else AMBER
            if ch == "~":
                color = DIM_GREEN
            surf = font.render(ch, True, color)
            screen.blit(surf, (x * TILE_SIZE, y * TILE_SIZE))


def draw_sprites(screen, game):
    """Draw pixel sprites for cities, units, and missiles."""
    for name, nat in game.world["nations"].items():
        for city in nat.cities:
            if not city.alive:
                continue
            # city sprite: small amber block cluster
            x, y = city.x * TILE_SIZE, city.y * TILE_SIZE
            pygame.draw.rect(screen, AMBER, (x, y, TILE_SIZE, TILE_SIZE))
            pygame.draw.rect(screen, BLACK, (x + 2, y + 2, TILE_SIZE - 4, TILE_SIZE - 4))
        for unit in game.nations[name]["units"]:
            if not unit.alive:
                continue
            x, y = unit.x * TILE_SIZE, unit.y * TILE_SIZE
            color = GREEN if unit.nation == game.player_nation else RED
            pygame.draw.rect(screen, color, (x + 1, y + 1, TILE_SIZE - 2, TILE_SIZE - 2))
    for m in game.missiles:
        x, y = m.position()
        px, py = int(x * TILE_SIZE), int(y * TILE_SIZE)
        pygame.draw.circle(screen, RED, (px + TILE_SIZE // 2, py + TILE_SIZE // 2), 4)


def draw_scanlines(screen):
    """Cheap CRT scanline overlay."""
    for y in range(0, WINDOW_H, 4):
        line = pygame.Surface((WINDOW_W, 1))
        line.set_alpha(30)
        line.fill(BLACK)
        screen.blit(line, (0, y))


def draw_hud(screen, game, font, small_font):
    """HUD: DEFCON, phase, timers, populations, stockpiles, log."""
    defcon_text = f"DEFCON {game.defcon}"
    phase_text = game.phase
    pygame.draw.rect(screen, DIM_GREEN, (0, MAP_H * TILE_SIZE, WINDOW_W, 20))
    screen.blit(font.render(defcon_text, True, AMBER), (10, MAP_H * TILE_SIZE + 2))
    screen.blit(font.render(phase_text, True, GREEN), (120, MAP_H * TILE_SIZE + 2))
    screen.blit(font.render(f"TIME {game.time:.1f}s", True, GREEN), (300, MAP_H * TILE_SIZE + 2))
    # population bars
    for i, name in enumerate([game.player_nation, game.ai_nation]):
        nat = game.world["nations"][name]
        pop = nat.total_population()
        label = f"{name}: {pop//1_000_000}M"
        screen.blit(small_font.render(label, True, GREEN), (10, MAP_H * TILE_SIZE + 25 + i * 20))
    # stockpiles
    for i, name in enumerate([game.player_nation, game.ai_nation]):
        pts = game.nations[name]["stockpile"].points
        label = f"{name} PTS: {pts}"
        screen.blit(small_font.render(label, True, AMBER), (200, MAP_H * TILE_SIZE + 25 + i * 20))
    # log ticker
    if game.log:
        screen.blit(small_font.render(game.log[-1], True, WHITE), (400, MAP_H * TILE_SIZE + 25))


def render(screen, game, font, small_font):
    """Full frame: map + sprites + scanlines + HUD."""
    screen.fill(BLACK)
    draw_ascii_map(screen, game, font)
    draw_sprites(screen, game)
    draw_scanlines(screen)
    draw_hud(screen, game, font, small_font)
    pygame.display.flip()
