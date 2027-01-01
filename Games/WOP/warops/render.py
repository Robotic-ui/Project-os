"""pygame renderer: ASCII map + code-generated pixel sprites, CRT palette."""

import pygame
from .config import (BLACK, GREEN, AMBER, RED, DIM_GREEN, WHITE,
                     TILE_SIZE, MAP_W, MAP_H, WINDOW_W, WINDOW_H, HUD_H,
                     NATION_COLORS)

UNIT_GLYPHS = {
    "silo": "I",       # intercontinental
    "sub": "U",        # submarine
    "bomber": "B",     # bomber
    "aa": "A",         # anti-air
    "radar": "R",      # radar
    "midcourse": "M",  # midcourse
}


def _dim(color, frac=0.30):
    return tuple(int(c * frac) for c in color)


def draw_ascii_map(screen, game, font):
    """Render the 160x48 terrain grid: dim territory fill, ocean '~', land dots."""
    grid = game.world["grid"]
    for y in range(MAP_H):
        for x in range(MAP_W):
            ch = grid[y][x]
            nation = game.world_nation_at(x, y)
            color = NATION_COLORS.get(nation, DIM_GREEN)
            px, py = x * TILE_SIZE, y * TILE_SIZE
            if ch == "~":
                screen.fill(_dim(color, 0.12), (px, py, TILE_SIZE, TILE_SIZE))
                surf = font.render("~", True, (45, 80, 70))
                screen.blit(surf, (px, py))
            else:
                screen.fill(_dim(color, 0.30), (px, py, TILE_SIZE, TILE_SIZE))
                glyph_color = color if ch == "." else AMBER
                surf = font.render(ch, True, glyph_color)
                screen.blit(surf, (px, py))


def draw_sprites(screen, game, font, small_font):
    """Draw cities, units, missile trails and explosion bursts."""
    for name, nat in game.world["nations"].items():
        color = NATION_COLORS.get(name, AMBER)
        for i, city in enumerate(nat.cities):
            if not city.alive:
                continue
            x, y = city.x * TILE_SIZE, city.y * TILE_SIZE
            pygame.draw.rect(screen, color, (x, y, TILE_SIZE, TILE_SIZE))
            pygame.draw.rect(screen, BLACK, (x + 3, y + 3, TILE_SIZE - 6, TILE_SIZE - 6))
            label = small_font.render(f"{name[:2]}-C{i+1}", True, color)
            screen.blit(label, (x, y + TILE_SIZE))
        for unit in game.nations[name]["units"]:
            if not unit.alive:
                continue
            x, y = unit.x * TILE_SIZE, unit.y * TILE_SIZE
            surf = small_font.render(UNIT_GLYPHS.get(unit.kind, "?"), True, color)
            screen.blit(surf, (x + TILE_SIZE // 2 - 4, y + 2))
            pygame.draw.rect(screen, color, (x, y + TILE_SIZE - 2, TILE_SIZE, 2))
    for m in game.missiles:
        px, py = m.position()
        mx, my = int(px * TILE_SIZE), int(py * TILE_SIZE)
        color = NATION_COLORS.get(m.nation, RED)
        dirx = m.target.x - m.sx
        diry = m.target.y - m.sy
        norm = (dirx * dirx + diry * diry) ** 0.5 or 1.0
        ux, uy = dirx / norm, diry / norm
        tail_len = 3.0
        tx, ty = int((px - ux * tail_len) * TILE_SIZE), int((py - uy * tail_len) * TILE_SIZE)
        pygame.draw.line(screen, color, (tx, ty), (mx, my), 3)
        pygame.draw.circle(screen, WHITE, (mx + TILE_SIZE // 2, my + TILE_SIZE // 2), 5)
    for e in game.explosions:
        age = e["age"]
        life = 4.0
        frac = max(0.0, 1.0 - age / life)
        ex, ey = e["x"] * TILE_SIZE + TILE_SIZE // 2, e["y"] * TILE_SIZE + TILE_SIZE // 2
        blast = e.get("blast", 2)
        ring_r = int((blast + 3) * TILE_SIZE * (0.3 + 0.9 * age / 1.5))
        alpha = max(0, min(255, int(200 * frac)))
        ring_surf = pygame.Surface((ring_r * 2, ring_r * 2), pygame.SRCALPHA)
        pygame.draw.circle(ring_surf, (255, 200, 80, alpha), (ring_r, ring_r), ring_r, 2)
        screen.blit(ring_surf, (ex - ring_r, ey - ring_r))
        core_r = max(2, int((blast + 2) * TILE_SIZE * 0.5 * frac))
        pygame.draw.circle(screen, RED if not e.get("intercepted") else WHITE, (ex, ey), core_r)
        pygame.draw.circle(screen, AMBER, (ex, ey), max(1, core_r - 3))


def draw_radar_flash(screen, game, font):
    """Radar-warning flash text when a missile is detected."""
    if game.radar_flash is None:
        return
    if game.time - game.radar_flash > 3.0:
        return
    if int(game.time * 4) % 2 == 0:
        surf = font.render("RADAR WARNING", True, RED)
        screen.blit(surf, (WINDOW_W // 2 - surf.get_width() // 2, 8))


def draw_scanlines(screen):
    """Cheap CRT scanline overlay."""
    for y in range(0, WINDOW_H, 4):
        line = pygame.Surface((WINDOW_W, 1))
        line.set_alpha(30)
        line.fill(BLACK)
        screen.blit(line, (0, y))


def draw_hud(screen, game, font, small_font):
    """HUD panel below the map: DEFCON, phase, timers, pops, stockpiles, log, legend, verdict."""
    map_bottom = MAP_H * TILE_SIZE
    pygame.draw.rect(screen, (5, 12, 10), (0, map_bottom, WINDOW_W, HUD_H))
    pygame.draw.line(screen, DIM_GREEN, (0, map_bottom), (WINDOW_W, map_bottom), 2)

    # prominent verdict line during AFTERMATH
    if game.phase == "AFTERMATH" and game.verdict:
        surf = font.render(game.verdict, True, AMBER)
        pygame.draw.rect(screen, (30, 22, 0), (0, map_bottom, WINDOW_W, 34))
        screen.blit(surf, (WINDOW_W // 2 - surf.get_width() // 2, map_bottom + 5))

    y0 = map_bottom + (38 if game.phase == "AFTERMATH" else 6)
    screen.blit(font.render(f"DEFCON {game.defcon}", True, AMBER), (10, y0))
    screen.blit(font.render(game.phase, True, GREEN), (190, y0))
    screen.blit(font.render(f"TIME {game.time:.1f}s", True, GREEN), (360, y0))

    pop_y = y0 + 26
    for i, name in enumerate([game.player_nation, game.ai_nation]):
        nat = game.world["nations"][name]
        pop = nat.total_population()
        color = NATION_COLORS.get(name, GREEN)
        label = f"{name}: {pop//1_000_000}M"
        screen.blit(small_font.render(label, True, color), (10, pop_y + i * 20))
        pts = game.nations[name]["stockpile"].points
        screen.blit(small_font.render(f"PTS:{pts}", True, AMBER), (260, pop_y + i * 20))

    if game.log:
        screen.blit(small_font.render(game.log[-1], True, WHITE), (430, pop_y))

    screen.blit(small_font.render("KEY: I=silo U=sub B=bomber A=aa R=radar M=midcourse  ~=ocean ^=mountain .=land", True, (140, 170, 150)), (10, map_bottom + HUD_H - 22))


def render(screen, game, font, small_font):
    """Full frame: map + sprites + scanlines + HUD."""
    screen.fill(BLACK)
    draw_ascii_map(screen, game, font)
    draw_sprites(screen, game, font, small_font)
    draw_radar_flash(screen, game, font)
    draw_scanlines(screen)
    draw_hud(screen, game, font, small_font)
    pygame.display.flip()
