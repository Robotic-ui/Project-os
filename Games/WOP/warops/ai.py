"""Heuristic AI controller (aggressive / turtle / balanced doctrines)."""

from .config import AI_DIFFICULTIES, UNIT_COSTS


class AIController:
    """Decides what an AI nation does each tick.

    Doctrine is derived from difficulty (easy->turtle, normal->balanced,
    hard->aggressive) unless a doctrine is passed explicitly.
    """

    DOCTRINES = {
        "aggressive": ["silo", "bomber", "midcourse", "aa", "radar"],
        "turtle": ["aa", "radar", "sub", "midcourse"],
        "balanced": ["silo", "aa", "radar", "sub", "midcourse", "bomber"],
    }

    DIFF_TO_DOCTRINE = {"easy": "turtle", "normal": "balanced", "hard": "aggressive"}

    def __init__(self, nation_name, difficulty="normal", doctrine=None):
        self.nation = nation_name
        self.difficulty = difficulty
        self.doctrine = doctrine or self.DIFF_TO_DOCTRINE.get(difficulty, "balanced")
        cfg = AI_DIFFICULTIES.get(difficulty, AI_DIFFICULTIES["normal"])
        self.reaction = cfg["reaction"]
        # per-unit launch cooldown (seconds) — higher reaction = faster launches
        self.launch_cooldown = 8.0 + 7.0 * (1.0 - self.reaction)
        if difficulty == "easy":
            self.launch_cooldown = 16.0
        self._last_launch = {}

    def buildup_actions(self, game):
        """Spend points during BUILDUP: deploy units + buy tech. Returns actions taken."""
        nat = game.world["nations"][self.nation]
        stock = game.nations[self.nation]["stockpile"]
        actions = []
        # tech first: defense then yield then delivery (skip maxed tracks)
        for track in ("defense", "yield", "delivery"):
            cost = game.nations[self.nation]["tech"].cost(track)
            if cost is not None and stock.points >= cost:
                if game.buy_tech(self.nation, track):
                    actions.append(f"tech:{track}")
        # deploy units
        for kind in self.DOCTRINES[self.doctrine]:
            cost = UNIT_COSTS[kind]
            if stock.points >= cost:
                # find an owned land tile without a unit
                tile = self._find_tile(game, kind)
                if tile and game.deploy_unit(self.nation, kind, tile[0], tile[1]):
                    actions.append(f"unit:{kind}")
        return actions

    def _find_tile(self, game, kind):
        """Find an owned land tile without a unit.

        Defense units (aa/radar/midcourse) go near the nation's own cities;
        strike units can go anywhere.
        """
        grid = game.world["grid"]
        occupied = {(u.x, u.y) for u in game.nations[self.nation]["units"]}
        if kind in ("aa", "radar", "midcourse"):
            nat = game.world["nations"][self.nation]
            if nat.cities:
                # pick closest free owned tile to any own city
                best, best_d = None, None
                for city in nat.cities:
                    for y in range(len(grid)):
                        for x in range(len(grid[y])):
                            if grid[y][x] not in (".", "^"):
                                continue
                            if game.world_nation_at(x, y) != self.nation:
                                continue
                            if (x, y) in occupied:
                                continue
                            d = (x - city.x) ** 2 + (y - city.y) ** 2
                            if best_d is None or d < best_d:
                                best_d, best = d, (x, y)
                if best:
                    return best
        for y in range(len(grid)):
            for x in range(len(grid[y])):
                if grid[y][x] in (".", "^") and game.world_nation_at(x, y) == self.nation and (x, y) not in occupied:
                    return (x, y)
        return None

    def attack_actions(self, game):
        """During ATTACK: launch units at best targets."""
        actions = []
        for unit in game.nations[self.nation]["units"]:
            if not unit.alive:
                continue
            if unit.warhead_count <= 0:
                continue
            if unit.kind not in ("silo", "sub", "bomber"):
                continue
            # per-unit launch cooldown so attacks unfold over time
            last = self._last_launch.get(id(unit))
            if last is not None and game.time - last < self.launch_cooldown:
                continue
            # find target: highest population enemy city
            enemy_cities = []
            for name, n in game.world["nations"].items():
                if name == self.nation:
                    continue
                for c in n.cities:
                    if c.alive:
                        enemy_cities.append(c)
            if not enemy_cities:
                break
            target = max(enemy_cities, key=lambda c: c.population)
            yield_tier = game.nations[self.nation]["tech"].yield_tier()
            game.launch(self.nation, target, yield_tier, unit)
            self._last_launch[id(unit)] = game.time
            actions.append(f"launch:{unit.kind}->{target.name}")
        return actions
