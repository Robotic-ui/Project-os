"""pygame renderer: vector-continent map + code-drawn units + HUD + scanlines."""

import pygame

from .world import (WORLD_W, WORLD_H, HUD_H, WINDOW_W, WINDOW_H, OWN_CELL)

try:
    from .config import (BLACK, GREEN, AMBER, RED, DIM_GREEN, WHITE, NATION_COLORS, DEATH_TTL)
except Exception:
    BLACK = (0, 0, 0)
    GREEN = (51, 255, 102)
    AMBER = (255, 176, 0)
    RED = (255, 51, 51)
    DIM_GREEN = (20, 120, 40)
    WHITE = (220, 255, 230)
    DEATH_TTL = 30.0
    NATION_COLORS = {
        "USA": (80, 160, 255),
        "RUSSIA": (255, 60, 60),
        "CHINA": (255, 176, 0),
        "UK": (60, 220, 90),
    }

try:
    from .config import NATIONS as _NATIONS
except Exception:
    _NATIONS = None
NATIONS = _NATIONS if _NATIONS else ["USA", "RUSSIA", "CHINA", "UK"]

OCEAN = (6, 14, 32)
NEUTRAL_FILL = (52, 60, 70)
NEUTRAL_EDGE = (110, 120, 132)

_STATIC_MAP = None
_SCANLINES = None


def _dim(color, frac=0.30):
    return tuple(int(c * frac) for c in color)


def _brighten(color, frac=1.6):
    return tuple(min(255, int(c * frac)) for c in color)


def _build_static_map():
    """Pre-render ocean + country polygons + city dots + capital rings once."""
    surf = pygame.Surface((WORLD_W, WORLD_H))
    surf.fill(OCEAN)
    # countries: dim faction fill + brighter outline
    from .world import build_world
    world = build_world(1)
    for country in world["countries"]:
        faction = country.get("faction")
        color = NATION_COLORS.get(faction) if faction else None
        fill = _dim(color, 0.28) if color else NEUTRAL_FILL
        edge = _brighten(color, 1.35) if color else NEUTRAL_EDGE
        for poly in country.get("polys", []):
            for ring in poly:
                pts = [(ring[i], ring[i + 1]) for i in range(0, len(ring), 2)]
                if len(pts) >= 3:
                    pygame.draw.polygon(surf, fill, pts)
                    pygame.draw.polygon(surf, edge, pts, 1)
    # city dots sized by population tier
    for city in world["cities"]:
        pop = city.max_population
        if pop >= 10_000_000:
            r = 5
        elif pop >= 3_000_000:
            r = 4
        elif pop >= 1_500_000:
            r = 3
        else:
            r = 2
        color = NATION_COLORS.get(city.faction, NEUTRAL_EDGE)
        pygame.draw.circle(surf, color, (int(city.x), int(city.y)), r)
        pygame.draw.circle(surf, WHITE, (int(city.x), int(city.y)), r, 1)
        if city.capital:
            pygame.draw.circle(surf, AMBER, (int(city.x), int(city.y)), r + 3, 1)
    return surf


def _scanlines():
    surf = pygame.Surface((WINDOW_W, WINDOW_H))
    surf.set_alpha(0)
    line = pygame.Surface((WINDOW_W, 1))
    line.fill((0, 0, 0))
    line.set_alpha(28)
    for y in range(0, WINDOW_H, 4):
        surf.blit(line, (0, y))
    return surf


def _faction_color(name):
    return NATION_COLORS.get(name, AMBER)


def _draw_sprite(screen, kind, x, y, color, selected=False):
    """Code-drawn vector silhouette per kind (no glyphs/assets)."""
    x = int(x)
    y = int(y)
    if selected:
        pygame.draw.circle(screen, WHITE, (x, y), 13, 1)
    if kind == "silo":
        pygame.draw.rect(screen, color, (x - 3, y - 9, 6, 14))
        pygame.draw.line(screen, WHITE, (x, y - 9), (x, y + 5), 1)
    elif kind == "silo_field":
        pygame.draw.rect(screen, color, (x - 6, y - 5, 4, 9))
        pygame.draw.rect(screen, color, (x - 1, y - 6, 4, 10))
        pygame.draw.rect(screen, color, (x + 4, y - 4, 4, 8))
    elif kind == "tel":
        pygame.draw.rect(screen, color, (x - 7, y + 1, 14, 5))
        pygame.draw.line(screen, color, (x - 7, y + 1), (x - 7, y - 6), 2)
        pygame.draw.line(screen, color, (x + 7, y + 1), (x + 7, y - 6), 2)
        pygame.draw.line(screen, color, (x, y - 6), (x, y - 9), 2)
        pygame.draw.circle(screen, color, (x, y - 10), 2)
    elif kind == "sub":
        pygame.draw.ellipse(screen, color, (x - 10, y - 3, 20, 7))
        pygame.draw.line(screen, color, (x - 2, y - 3), (x + 2, y - 8), 2)
        pygame.draw.line(screen, WHITE, (x + 2, y - 8), (x + 4, y - 8), 1)
    elif kind == "cruiser":
        pygame.draw.polygon(screen, color, [(x - 10, y + 4), (x + 10, y + 4), (x + 7, y - 3), (x - 7, y - 3)])
        pygame.draw.line(screen, color, (x - 3, y - 3), (x - 3, y - 8), 2)
        pygame.draw.line(screen, color, (x + 3, y - 3), (x + 3, y - 8), 2)
    elif kind == "carrier":
        pygame.draw.polygon(screen, color, [(x - 12, y + 5), (x + 12, y + 5), (x + 9, y - 3), (x - 9, y - 3)])
        pygame.draw.line(screen, color, (x, y - 3), (x, y - 7), 2)
        pygame.draw.line(screen, color, (x - 4, y - 7), (x + 4, y - 7), 1)
    elif kind == "bomber":
        pygame.draw.polygon(screen, color, [(x - 12, y + 1), (x + 12, y + 1), (x + 2, y - 4), (x - 2, y - 4)])
        pygame.draw.line(screen, color, (x, y - 4), (x, y - 9), 2)
    elif kind == "fighter":
        pygame.draw.polygon(screen, color, [(x, y - 10), (x - 6, y + 6), (x, y + 2), (x + 6, y + 6)])
    elif kind == "aa":
        pygame.draw.line(screen, color, (x, y + 6), (x, y - 4), 2)
        pygame.draw.line(screen, color, (x, y - 4), (x - 6, y - 9), 2)
        pygame.draw.line(screen, color, (x, y - 4), (x + 6, y - 9), 2)
        pygame.draw.circle(screen, color, (x, y - 10), 2)
    elif kind == "radar":
        pygame.draw.line(screen, color, (x, y + 6), (x, y - 4), 2)
        pygame.draw.arc(screen, color, (x - 8, y - 10, 16, 12), 3.5, 5.9, 2)
    elif kind == "midcourse":
        pygame.draw.circle(screen, color, (x, y), 7, 2)
        pygame.draw.line(screen, color, (x, y - 7), (x, y + 7), 1)
    elif kind == "abm":
        pygame.draw.polygon(screen, color, [(x, y - 10), (x + 8, y + 6), (x - 8, y + 6)])
        pygame.draw.circle(screen, WHITE, (x, y + 2), 2)
    else:
        pygame.draw.circle(screen, color, (x, y), 6, 2)


def draw_units(screen, game):
    for name, nat in game.nations.items():
        color = _faction_color(name)
        for unit in nat["units"]:
            if not unit.alive:
                continue
            selected = (game_ui_selected(game) is unit)
            _draw_sprite(screen, unit.kind, unit.x, unit.y, color, selected)


def game_ui_selected(game):
    """UI stores selected_unit on the ui object, not the game; use attr if present."""
    return getattr(game, "_selected_unit", None)


def draw_missiles(screen, game):
    for m in game.missiles:
        px, py = m.position()
        color = _faction_color(m.nation)
        dirx = m.target.x - m.sx
        diry = m.target.y - m.sy
        norm = (dirx * dirx + diry * diry) ** 0.5 or 1.0
        ux, uy = dirx / norm, diry / norm
        tail_len = 14.0
        tx, ty = px - ux * tail_len, py - uy * tail_len
        pygame.draw.line(screen, color, (int(tx), int(ty)), (int(px), int(py)), 2)
        pygame.draw.circle(screen, WHITE, (int(px), int(py)), 4)


def draw_explosions(screen, game):
    for e in game.explosions:
        age = e["age"]
        life = 4.0
        frac = max(0.0, 1.0 - age / life)
        ex, ey = e["x"], e["y"]
        blast = e.get("blast", 2)
        ring_r = int((blast + 6) * (0.4 + 0.9 * age / 1.5))
        alpha = max(0, min(255, int(200 * frac)))
        ring_surf = pygame.Surface((ring_r * 2, ring_r * 2), pygame.SRCALPHA)
        pygame.draw.circle(ring_surf, (255, 200, 80, alpha), (ring_r, ring_r), ring_r, 2)
        screen.blit(ring_surf, (int(ex - ring_r), int(ey - ring_r)))
        core_r = max(2, int((blast + 3) * 0.5 * frac))
        pygame.draw.circle(screen, RED if not e.get("intercepted") else WHITE, (int(ex), int(ey)), core_r)
        pygame.draw.circle(screen, AMBER, (int(ex), int(ey)), max(1, core_r - 3))


def draw_radar_flash(screen, game, font):
    if getattr(game, "radar_flash", None) is None:
        return
    if game.time - game.radar_flash > 3.0:
        return
    if int(game.time * 4) % 2 == 0:
        surf = font.render("RADAR WARNING", True, RED)
        screen.blit(surf, (WORLD_W // 2 - surf.get_width() // 2, 8))


def draw_death_counters(screen, game, small_font):
    counters = getattr(game, "death_counters", None) or []
    for c in counters:
        city = c.get("city")
        if city is None:
            continue
        until = c.get("until", 0.0)
        remaining = until - game.time
        if remaining <= 0:
            continue
        blink = int(game.time * 2) % 2 == 0
        if not blink:
            continue
        alpha_frac = min(1.0, remaining / 5.0)
        surf = small_font.render(f"DEAD: {c['dead']:,}", True, AMBER)
        if alpha_frac < 1.0:
            surf = surf.convert_alpha()
            surf.set_alpha(int(255 * alpha_frac))
        x = int(city.x - surf.get_width() // 2)
        y = int(city.y - 22)
        screen.blit(surf, (x, y))


def draw_scanlines(screen):
    global _SCANLINES
    if _SCANLINES is None:
        _SCANLINES = _scanlines()
    screen.blit(_SCANLINES, (0, 0))


def _population_bar(screen, x, y, w, h, frac, color, label, small_font):
    pygame.draw.rect(screen, (20, 30, 26), (x, y, w, h))
    pygame.draw.rect(screen, color, (x, y, int(w * max(0.0, min(1.0, frac))), h))
    pygame.draw.rect(screen, DIM_GREEN, (x, y, w, h), 1)
    screen.blit(small_font.render(label, True, color), (x, y - 16))


def draw_hud(screen, game, font, small_font):
    map_bottom = WORLD_H
    pygame.draw.rect(screen, (5, 12, 10), (0, map_bottom, WINDOW_W, HUD_H))
    pygame.draw.line(screen, DIM_GREEN, (0, map_bottom), (WINDOW_W, map_bottom), 2)

    if game.phase == "AFTERMATH" and game.verdict:
        surf = font.render(game.verdict, True, AMBER)
        pygame.draw.rect(screen, (30, 22, 0), (0, map_bottom, WINDOW_W, 36))
        screen.blit(surf, (WINDOW_W // 2 - surf.get_width() // 2, map_bottom + 6))

    y0 = map_bottom + (38 if game.phase == "AFTERMATH" else 6)
    screen.blit(font.render(f"DEFCON {game.defcon}", True, AMBER), (10, y0))
    screen.blit(font.render(game.phase, True, GREEN), (200, y0))
    screen.blit(font.render(f"TIME {game.time:.1f}s", True, GREEN), (370, y0))
    timer_txt = ""
    if game.phase == "BUILDUP":
        timer_txt = f"BUILDUP {max(0.0, game.buildup_timer):.0f}s"
    elif game.phase == "ATTACK":
        timer_txt = f"ATTACK {game.attack_timer:.0f}s"
    if timer_txt:
        screen.blit(font.render(timer_txt, True, GREEN), (620, y0))

    # per-faction population bars (all four factions)
    pop_x = 10
    pop_y = y0 + 34
    bar_w = 330
    bar_h = 8
    for i, name in enumerate(NATIONS):
        nat = game.world["nations"].get(name)
        if nat is None:
            continue
        initial = getattr(game, "initial_pop", {}).get(name, nat.total_population() or 1)
        frac = nat.total_population() / initial if initial else 0.0
        color = _faction_color(name)
        _population_bar(screen, pop_x + (i % 2) * (bar_w + 40), pop_y + (i // 2) * 30,
                        bar_w, bar_h, frac, color, f"{name} {nat.total_population()//1_000_000}M", small_font)

    # stockpile points
    for i, name in enumerate([game.player_nation, game.ai_nation]):
        stock = game.nations[name]["stockpile"]
        screen.blit(small_font.render(f"{name} PTS:{stock.points}", True, AMBER),
                    (10 + (i * 220), pop_y + 64))

    # log
    if game.log:
        screen.blit(small_font.render(game.log[-1], True, WHITE), (560, pop_y + 34))

    screen.blit(small_font.render(
        "LEGEND: SILO/SILO_FIELD/TEL/SUB/CRUISER/CARRIER/BOMBER/FIGHTER/AA/RADAR/MIDCOURSE/ABM",
        True, (190, 230, 200)), (10, map_bottom + HUD_H - 18))


def render(screen, game, font, small_font):
    """Full frame: static map + dynamic layers + scanlines + HUD."""
    global _STATIC_MAP
    if _STATIC_MAP is None:
        _STATIC_MAP = _build_static_map()
    screen.fill(BLACK)
    screen.blit(_STATIC_MAP, (0, 0))
    draw_units(screen, game)
    draw_missiles(screen, game)
    draw_explosions(screen, game)
    draw_death_counters(screen, game, small_font)
    draw_radar_flash(screen, game, font)
    draw_scanlines(screen)
    draw_hud(screen, game, font, small_font)
    pygame.display.flip()


def render_standby(screen, menu, font, small_font, time_sec=0.0):
    """STANDBY menu: centered bordered panel, both lists shown with per-stage cursor."""
    screen.fill(BLACK)
    panel_x, panel_y = WINDOW_W // 2 - 480, (WINDOW_H - 400) // 2
    panel_w, panel_h = 960, 400
    pygame.draw.rect(screen, GREEN, (panel_x, panel_y, panel_w, panel_h), 3)
    pygame.draw.rect(screen, (5, 12, 10), (panel_x + 3, panel_y + 3, panel_w - 6, panel_h - 6))
    for gx, gy in [(panel_x - 16, panel_y - 14), (panel_x + panel_w + 8, panel_y - 14),
                   (panel_x - 16, panel_y + panel_h + 2), (panel_x + panel_w + 8, panel_y + panel_h + 2)]:
        screen.blit(font.render("+", True, GREEN), (gx, gy))

    title = font.render("WAR OPERATIONS PLAN", True, AMBER)
    screen.blit(title, (WINDOW_W // 2 - title.get_width() // 2, panel_y + 28))
    sub = small_font.render("STANDING BY — AWAITING COMMANDER", True, DIM_GREEN)
    screen.blit(sub, (WINDOW_W // 2 - sub.get_width() // 2, panel_y + 70))

    def draw_list(title_text, items, selected_index, stage_key, colors, x, y):
        screen.blit(font.render(title_text, True, GREEN), (x, y))
        y += 40
        for i, item in enumerate(items):
            selected = (selected_index == i)
            color = colors.get(item, WHITE)
            cursor = ">" if selected else " "
            text = f"{cursor} {i+1}. {item}"
            surf = small_font.render(text, True, color if selected else WHITE)
            if selected:
                pygame.draw.rect(screen, (30, 22, 0), (x - 6, y - 3, surf.get_width() + 12, surf.get_height() + 6))
            screen.blit(surf, (x, y))
            y += 34
        return y

    col_y = panel_y + 120
    draw_list("NATION  (1-4)", menu.nations, menu.nation_index, 0,
              NATION_COLORS, panel_x + 80, col_y)
    draw_list("DIFFICULTY  (1-3 / F1-F3)", [d.upper() for d in menu.difficulties], menu.difficulty_index, 1,
              {d.upper(): AMBER for d in menu.difficulties}, panel_x + panel_w // 2 + 60, col_y)

    blink = (time_sec % 0.8) < 0.4
    if blink:
        surf = font.render("ENTER / SPACE — START    Q — QUIT", True, WHITE)
        screen.blit(surf, (WINDOW_W // 2 - surf.get_width() // 2, panel_y + panel_h - 40))
    pygame.display.flip()
