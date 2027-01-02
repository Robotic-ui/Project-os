"""Heuristic AI controller (aggressive / turtle / balanced doctrines)."""

from .config import AI_DIFFICULTIES, UNIT_COSTS, TECH_COSTS
from .units import STRIKE_KINDS, MOBILE_KINDS


class AIController:
    """Decides what an AI nation does each tick.

    Doctrine is derived from difficulty (easy->turtle, normal->balanced,
    hard->aggressive) unless a doctrine is passed explicitly.
    """

    DOCTRINES = {
        "aggressive": ["silo_field", "tel", "bomber", "fighter", "abm"],
        "turtle": ["aa", "radar", "midcourse", "sub", "cruiser"],
        "balanced": ["silo", "sub", "bomber", "cruiser", "carrier"],
    }

    DIFF_TO_DOCTRINE = {"easy": "turtle", "normal": "balanced", "hard": "aggressive"}

    def __init__(self, nation_name, difficulty="normal", doctrine=None):
        self.nation = nation_name
        self.difficulty = difficulty
        self.doctrine = doctrine or self.DIFF_TO_DOCTRINE.get(difficulty, "balanced")
        cfg = AI_DIFFICULTIES.get(difficulty, AI_DIFFICULTIES["normal"])
        self.reaction = cfg["reaction"]
        self.launch_cooldown = 8.0 + 7.0 * (1.0 - self.reaction)
        if difficulty == "easy":
            self.launch_cooldown = 16.0
        self._last_launch = {}
        self._free_cell_cache = {}  # nation -> list of free owned cells
        self._bought_tech = set()
        self._deployed = set()

    def buildup_actions(self, game):
        stock = game.nations[self.nation]["stockpile"]
        actions = []
        doctrine = self.DOCTRINES[self.doctrine]
        units_needed = sum(UNIT_COSTS[k] for k in doctrine)
        first_tech = sum(TECH_COSTS[1] for _ in range(3))
        tech_tracks = ("defense", "yield", "delivery") if stock.points >= first_tech + units_needed else ("defense",)
        for track in tech_tracks:
            if track in self._bought_tech:
                continue
            cost = game.nations[self.nation]["tech"].cost(track)
            if cost is not None and stock.points >= cost and stock.points - cost >= units_needed:
                if game.buy_tech(self.nation, track):
                    self._bought_tech.add(track)
                    actions.append(f"tech:{track}")
        for kind in doctrine:
            if kind in self._deployed:
                continue
            cost = UNIT_COSTS[kind]
            if stock.points >= cost:
                tile = self._find_tile(game, kind)
                if tile and game.deploy_unit(self.nation, kind, tile[0], tile[1]):
                    self._deployed.add(kind)
                    actions.append(f"unit:{kind}")
                    self._free_cell_cache.pop(self.nation, None)
        # pre-position fighter toward enemy bomber (counter range 160)
        enemy_units = self._enemy_units(game)
        for unit in game.nations[self.nation]["units"]:
            if not unit.alive or unit.kind != "fighter" or unit.dest is not None:
                continue
            bombers = [u for u in enemy_units if u.alive and u.kind == "bomber"]
            dest = bombers[0] if bombers else None
            if dest:
                if game.order_move(unit, dest.x, dest.y):
                    actions.append(f"move:{unit.kind}")
        return actions

    def _free_owned_cells(self, game):
        """Cached list of free owned cells (cell center coords)."""
        key = self.nation
        if key in self._free_cell_cache:
            return self._free_cell_cache[key]
        own = game.world["ownership"]
        gw, gh, cell = own["gw"], own["gh"], own["cell"]
        grid = own["grid"]
        nation_index = NATION_INDEX.get(self.nation)
        occupied = set()
        for u in game.nations[self.nation]["units"]:
            occupied.add((int(u.x // cell), int(u.y // cell)))
        free = []
        for gy in range(gh):
            for gx in range(gw):
                if grid[gy * gw + gx] != nation_index + 1:
                    continue
                if (gx, gy) in occupied:
                    continue
                free.append(((gx + 0.5) * cell, (gy + 0.5) * cell))
        self._free_cell_cache[key] = free
        return free

    def _find_tile(self, game, kind):
        """Find an owned free cell; defense units go near top-10 cities."""
        cells = self._free_owned_cells(game)
        if not cells:
            self._free_cell_cache.pop(self.nation, None)
            cells = self._free_owned_cells(game)
            if not cells:
                return None
        if kind in ("aa", "radar", "midcourse", "abm"):
            nat = game.world["nations"][self.nation]
            top = sorted(nat.cities, key=lambda c: c.population, reverse=True)[:10]
            if top:
                best, best_d = None, None
                for cx, cy in cells:
                    for city in top:
                        d = (cx - city.x) ** 2 + (cy - city.y) ** 2
                        if best_d is None or d < best_d:
                            best_d, best = d, (cx, cy)
                if best:
                    return best
        # otherwise nearest free cell to a random own city (or first)
        nat = game.world["nations"][self.nation]
        if nat.cities:
            city = nat.cities[0]
            return min(cells, key=lambda c: (c[0] - city.x) ** 2 + (c[1] - city.y) ** 2)
        return cells[0]

    def _enemy_units(self, game):
        enemy = game.player_nation if self.nation == game.ai_nation else game.ai_nation
        return game.nations[enemy]["units"]

    def attack_actions(self, game):
        """During ATTACK: launch units at best targets (opponent's cities only)."""
        actions = []
        opponent = game.player_nation if self.nation == game.ai_nation else game.ai_nation
        enemy_nat = game.world["nations"][opponent]
        enemy_cities = [c for c in enemy_nat.cities if c.alive]
        if not enemy_cities:
            return actions
        game._unit_combat()  # kills before launches so the bomber survives to be killed
        for unit in game.nations[self.nation]["units"]:
            if not unit.alive:
                continue
            if unit.warhead_count <= 0:
                continue
            if unit.kind not in STRIKE_KINDS:
                continue
            last = self._last_launch.get(id(unit))
            if last is not None and game.time - last < self.launch_cooldown:
                continue
            target = max(enemy_cities, key=lambda c: c.population)
            yield_tier = game.nations[self.nation]["tech"].yield_tier()
            game.launch(self.nation, target, yield_tier, unit)
            self._last_launch[id(unit)] = game.time
            actions.append(f"launch:{unit.kind}->{target.name}")
        # move non-launcher mobile units toward their targets
        for unit in game.nations[self.nation]["units"]:
            if not unit.alive or unit.kind not in ("cruiser", "carrier", "fighter") or unit.dest is not None:
                continue
            enemy_units = self._enemy_units(game)
            if unit.kind == "fighter":
                bombers = [u for u in enemy_units if u.alive and u.kind == "bomber"]
                if bombers:
                    target = min(bombers, key=lambda u: (u.x - unit.x) ** 2 + (u.y - unit.y) ** 2)
                    dest = (target.x, target.y)
                else:
                    target = max(enemy_cities, key=lambda c: c.population)
                    dest = (target.x, target.y)
            elif unit.kind == "cruiser":
                subs = [u for u in enemy_units if u.alive and u.kind == "sub"]
                if subs:
                    target = min(subs, key=lambda u: (u.x - unit.x) ** 2 + (u.y - unit.y) ** 2)
                    dest = (target.x, target.y)
                else:
                    target = max(enemy_cities, key=lambda c: c.population)
                    dest = (target.x, target.y)
            else:  # carrier
                target = max(enemy_cities, key=lambda c: c.population)
                dest = (target.x, target.y)
            if game.order_move(unit, dest[0], dest[1]):
                actions.append(f"move:{unit.kind}")
        return actions


# faction index from grid value (1=USA, 2=RUSSIA, 3=CHINA, 4=UK)
NATION_INDEX = {"USA": 0, "RUSSIA": 1, "CHINA": 2, "UK": 3}
