"""Heuristic AI controller (aggressive / turtle / balanced doctrines)."""

from .config import AI_DIFFICULTIES, UNIT_COSTS


class AIController:
    """Decides what an AI nation does each tick.

    Doctrine is derived from difficulty (easy->turtle, normal->balanced,
    hard->aggressive) unless a doctrine is passed explicitly.
    """

    DOCTRINES = {
        "aggressive": ["silo", "bomber", "midcourse", "radar"],
        "turtle": ["aa", "radar", "sub", "midcourse"],
        "balanced": ["silo", "aa", "radar", "sub", "bomber"],
    }

    DIFF_TO_DOCTRINE = {"easy": "turtle", "normal": "balanced", "hard": "aggressive"}

    def __init__(self, nation_name, difficulty="normal", doctrine=None):
        self.nation = nation_name
        self.difficulty = difficulty
        self.doctrine = doctrine or self.DIFF_TO_DOCTRINE.get(difficulty, "balanced")
        cfg = AI_DIFFICULTIES.get(difficulty, AI_DIFFICULTIES["normal"])
        self.reaction = cfg["reaction"]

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
        """Find an owned land tile without a unit."""
        grid = game.world["grid"]
        occupied = {(u.x, u.y) for u in game.nations[self.nation]["units"]}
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
            actions.append(f"launch:{unit.kind}->{target.name}")
        return actions
