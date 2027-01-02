"""Input handling, HUD updates, and menus for WOP."""

import pygame

from .world import WORLD_W, WORLD_H, WINDOW_W, WINDOW_H
from .menu import MenuModel

try:
    from .config import UNIT_COSTS, NATIONS, NATION_COLORS
except Exception:
    UNIT_COSTS = {"silo": 20, "silo_field": 32, "tel": 26, "sub": 15, "bomber": 25,
                  "cruiser": 12, "carrier": 18, "fighter": 14, "aa": 10, "radar": 8,
                  "midcourse": 12, "abm": 16}
    NATIONS = ["USA", "RUSSIA", "CHINA", "UK"]
    NATION_COLORS = {"USA": (80, 160, 255), "RUSSIA": (255, 60, 60),
                     "CHINA": (255, 176, 0), "UK": (60, 220, 90)}

try:
    from .config import NATION_COLORS as _NC
    NATION_COLORS = _NC
except Exception:
    pass

STATIC_KINDS = {"silo", "silo_field", "aa", "radar", "midcourse", "abm"}
STRIKE_KINDS = {"silo", "silo_field", "tel", "sub", "bomber"}
POP_TIERS = [(10_000_000, 5), (3_000_000, 4), (1_500_000, 3), (0, 2)]


def _normalize_key(key):
    if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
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


def _city_rank(game, city):
    cities = game.world["cities"]
    for i, c in enumerate(cities):
        if c is city:
            return i + 1
    return None


def _faction_rank(game, city):
    nat = game.world["nations"].get(city.faction)
    if nat is None:
        return None
    ranked = sorted(nat.cities, key=lambda c: c.max_population, reverse=True)
    for i, c in enumerate(ranked):
        if c is city:
            return i + 1
    return None


def _faction_pop_pct(game, city):
    nat = game.world["nations"].get(city.faction)
    if nat is None or nat.total_population() <= 0:
        return 0.0
    return 100.0 * city.population / nat.total_population()


class UI:
    """Handles events and input for the game loop."""

    def __init__(self):
        self.menu = MenuModel()
        self.paused = False
        self.speed = 1
        self.show_help = False
        self.popup_city = None
        self.selected_unit = None
        self.deploy_at = None
        self._deploy_entries = None  # cached entry rects for clicks

    # ---------- event handling ----------
    def handle_event(self, event, game=None):
        """Process a pygame event. Returns True if game should quit."""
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
            elif key == "escape":
                if self._cancel(game):
                    return False
                return True
            elif key == "q":
                return True
            elif key == "t":
                self.speed = 1 if self.speed == 4 else self.speed * 2
            elif key == "h":
                self.show_help = not self.show_help
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and game is not None:
            if event.button == 1:
                self._handle_left(event, game)
            elif event.button == 3:
                self._cancel(game)
            return False
        return False

    def _cancel(self, game=None):
        """Cancel overlay/selection; returns True if something was cancelled."""
        if self.deploy_at is not None:
            self.deploy_at = None
            return True
        if self.popup_city is not None:
            self.popup_city = None
            return True
        if self.selected_unit is not None:
            self.selected_unit = None
            if game is not None:
                game._selected_unit = None
            return True
        return False

    def _clear_game_selection(self):
        pass

    def _handle_left(self, event, game):
        mx, my = event.pos
        # deploy menu clicks first (panel overlay)
        if self.deploy_at is not None:
            if self._click_deploy_menu(mx, my, game):
                return
            self.deploy_at = None
            self.selected_unit = None
            game._selected_unit = None
            return
        # city click
        city = self._city_at(mx, my, game)
        if city is not None:
            if self.selected_unit is not None and self.selected_unit.kind in STRIKE_KINDS \
                    and city.faction == game.ai_nation and game.ai_nation != game.player_nation:
                # launch instead
                game.launch(game.player_nation, city, unit=self.selected_unit)
                self.selected_unit = None
                game._selected_unit = None
                return
            # city belongs to opponent? launch if unit selected & city is opponent
            if self.selected_unit is not None and self.selected_unit.kind in STRIKE_KINDS \
                    and city.faction != game.player_nation:
                game.launch(game.player_nation, city, unit=self.selected_unit)
                self.selected_unit = None
                game._selected_unit = None
                return
            self.popup_city = city
            return
        # unit click
        unit = self._unit_at(mx, my, game)
        if unit is not None:
            self.selected_unit = unit
            game._selected_unit = unit
            return
        # ground: order move / deploy
        if self.selected_unit is not None:
            ok = game.order_move(self.selected_unit, mx, my)
            if ok:
                self.selected_unit = None
                game._selected_unit = None
            return
        # BUILDUP: owned territory deploy
        if game.phase == "BUILDUP":
            owner = game.world_nation_at(mx, my)
            if owner == game.player_nation:
                self.deploy_at = (mx, my)
                return

    def _city_at(self, mx, my, game):
        for c in game.world["cities"]:
            if not c.alive:
                continue
            d = ((c.x - mx) ** 2 + (c.y - my) ** 2) ** 0.5
            if d <= 10:
                return c
        return None

    def _unit_at(self, mx, my, game):
        player = game.player_nation
        for u in game.nations[player]["units"]:
            if not u.alive:
                continue
            if u.kind in STATIC_KINDS:
                continue
            d = ((u.x - mx) ** 2 + (u.y - my) ** 2) ** 0.5
            if d <= 12:
                return u
        return None

    def _click_deploy_menu(self, mx, my, game):
        """Click inside deploy panel -> deploy that kind. Returns True if handled."""
        panel_rect = self._deploy_panel_rect()
        if not panel_rect:
            return False
        px, py, pw, ph = panel_rect
        if not (px <= mx < px + pw and py <= my < py + ph):
            return False
        entries = self._deploy_entries()
        for i, (kind, rect) in enumerate(entries):
            if rect[0] <= mx < rect[0] + rect[2] and rect[1] <= my < rect[1] + rect[3]:
                game.deploy_unit(game.player_nation, kind, self.deploy_at[0], self.deploy_at[1])
                self.deploy_at = None
                self.selected_unit = None
                game._selected_unit = None
                return True
        return False

    def _deploy_panel_rect(self):
        # fixed panel rect matching draw()
        return (WINDOW_W // 2 - 190, WORLD_H // 2 - 150, 380, 300)

    def _deploy_entries(self):
        """Rects for the 12 kind entries (matches draw())."""
        kinds = ["silo", "silo_field", "tel", "sub", "bomber", "cruiser",
                 "carrier", "fighter", "aa", "radar", "midcourse", "abm"]
        panel = self._deploy_panel_rect()
        px, py, _, _ = panel
        entries = []
        y = py + 44
        for kind in kinds:
            entries.append((kind, (px + 16, y, 330, 17)))
            y += 19
        return entries

    # ---------- drawing ----------
    def draw(self, screen, game, font, small_font):
        if self.popup_city is not None:
            self._draw_popup(screen, game, font, small_font)
        if self.deploy_at is not None:
            self._draw_deploy_menu(screen, game, small_font)
        if self.show_help:
            surf = small_font.render("CONTROLS: click=city/select/deploy, RIGHT-CLICK/ESC=cancel, SPACE=pause, T=speed, H=help, Q=quit", True, (220, 255, 230))
            screen.blit(surf, (10, 0))

    def _draw_popup(self, screen, game, font, small_font):
        city = self.popup_city
        faction = city.faction
        color = NATION_COLORS.get(faction, (220, 255, 230))
        panel_x = 20
        panel_y = 20
        panel_w = 330
        panel_h = 150
        pygame.draw.rect(screen, (5, 12, 10), (panel_x, panel_y, panel_w, panel_h))
        pygame.draw.rect(screen, color, (panel_x, panel_y, panel_w, panel_h), 2)
        lines = [
            f"{city.name}{' ★' if city.capital else ''}",
            f"Country: {city.country}",
            f"Faction: {faction or '—'}",
            f"Population: {city.population:,} / {city.max_population:,}",
            f"World rank: #{_city_rank(game, city) or '?'}",
            f"Faction rank: #{_faction_rank(game, city) or '?'}",
            f"{_faction_pop_pct(game, city):.1f}% of faction pop",
        ]
        for i, line in enumerate(lines):
            surf = (font if i == 0 else small_font).render(line, True, color if i == 0 else (220, 255, 230))
            screen.blit(surf, (panel_x + 12, panel_y + 10 + i * 19))

    def _draw_deploy_menu(self, screen, game, small_font):
        px, py, pw, ph = self._deploy_panel_rect()
        pygame.draw.rect(screen, (5, 12, 10), (px, py, pw, ph))
        pygame.draw.rect(screen, (51, 255, 102), (px, py, pw, ph), 2)
        title = small_font.render("DEPLOY (click kind)", True, (51, 255, 102))
        screen.blit(title, (px + 16, py + 8))
        for kind, rect in self._deploy_entries():
            cost = UNIT_COSTS.get(kind, 0)
            text = f"{kind:<12} {cost:>3} pts"
            surf = small_font.render(text, True, (220, 255, 230))
            screen.blit(surf, (rect[0], rect[1]))
        pygame.draw.rect(screen, (30, 22, 0), (px, py + ph - 26, pw, 26))
        hint = small_font.render("RIGHT-CLICK / ESC — CLOSE", True, (255, 176, 0))
        screen.blit(hint, (px + 16, py + ph - 22))
