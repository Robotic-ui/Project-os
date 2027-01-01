"""World generation: seeded grid map, territories, cities, assets."""
import random

from .config import MAP_W, MAP_H, NATIONS

# Hand-authored continent outlines (80x24), each char expanded to a 2x2 block.
MAP_ROWS = [
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~...^......^......^......^....~~~~~~~~~^......^......^......^......^~~~~~",
    "~~~~~~~~..^......^......^......^.....~~~~~~~~~......^......^......^......^.~~~~~",
    "~~~~~~~~.^......^......^......^......~~~~~~~~~.....^......^......^......^..~~~~~",
    "~~~~~~~~^......^......^......^......^~~~~~~~~~....^......^......^......^...~~~~~",
    "~~~~~~~~......^......^......^......^.~~~~~~~~~...^......^......^......^....~~~~~",
    "~~~~~~~~.....^......^......^......^..~~~~~~~~~..^......^......^......^.....~~~~~",
    "~~~~~~~~....^......^......^......^...~~~~~~~~~.^......^......^......^......~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~..^......^......^......^.....~~~~~~~~~~~~~~.^......^......^......^......~~",
    "~~~~~~.^......^......^......^......~~~~~~~~~~~~~~^......^......^......^......^~~",
    "~~~~~~^......^......^......^......^~~~~~~~~~~~~~~......^......^......^......^.~~",
    "~~~~~~......^......^......^......^.~~~~~~~~~~~~~~.....^......^......^......^..~~",
    "~~~~~~.....^......^......^......^..~~~~~~~~~~~~~~....^......^......^......^...~~",
    "~~~~~~....^......^......^......^...~~~~~~~~~~~~~~...^......^......^......^....~~",
    "~~~~~~...^......^......^......^....~~~~~~~~~~~~~~..^......^......^......^.....~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
]

# Nation quadrants (grid coords, expanded 160x48)
NATION_REGIONS = {
    "AZURE": (0, 0, 79, 23),      # x0,y0,x1,y1 inclusive
    "CRIMSON": (80, 0, 159, 23),
    "AMBER": (0, 24, 79, 47),
    "VERDANT": (80, 24, 159, 47),
}

# Fixed city anchors per nation (relative coords inside region)
CITY_ANCHORS = {
    "AZURE": [(20, 6), (30, 9), (12, 12)],
    "CRIMSON": [(95, 6), (120, 9), (100, 12)],
    "AMBER": [(16, 33), (28, 37), (10, 40)],
    "VERDANT": [(96, 33), (125, 37), (100, 40)],
}


class City:
    def __init__(self, nation, x, y, population, name=None):
        self.nation = nation
        self.x = x
        self.y = y
        self.population = population
        self.max_population = population
        self.name = name or f"{nation} CITY"
        self.alive = True

    def damage(self, loss):
        self.population -= loss
        if self.population <= 0:
            self.population = 0
            self.alive = False


class Nation:
    def __init__(self, name):
        self.name = name
        self.cities = []
        self.silos = []   # deployed during buildup
        self.subs = []
        self.bombers = []
        self.aa_sites = []
        self.radar_sites = []
        self.midcourse_sites = []

    def total_population(self):
        return sum(c.population for c in self.cities)

    def total_units(self):
        return (len(self.silos) + len(self.subs) + len(self.bombers)
                + len(self.aa_sites) + len(self.radar_sites) + len(self.midcourse_sites))


def build_map():
    """Return the 160x48 terrain grid from MAP_ROWS."""
    grid = []
    for r in range(MAP_H):
        row = []
        for c in range(MAP_W):
            ch = MAP_ROWS[r // 2][(c // 2)]
            row.append(ch)
        grid.append(row)
    return grid


def nation_of(x, y):
    for name, (x0, y0, x1, y1) in NATION_REGIONS.items():
        if x0 <= x <= x1 and y0 <= y <= y1:
            return name
    return None


def build_world(seed=1):
    """Build the full world (grid, nations, cities) from a seed."""
    rng = random.Random(seed)
    grid = build_map()
    nations = {}
    for name in NATIONS:
        nations[name] = Nation(name)
    for name, anchors in CITY_ANCHORS.items():
        nat = nations[name]
        for i, (cx, cy) in enumerate(anchors):
            # snap to nearest land tile
            best, bd = (cx, cy), None
            for r in range(MAP_H):
                for c in range(MAP_W):
                    if grid[r][c] in (".", "^") and nation_of(c, r) == name:
                        d = (c - cx) ** 2 + (r - cy) ** 2
                        if bd is None or d < bd:
                            bd, best = d, (c, r)
            cx, cy = best
            pop = rng.randint(10, 50) * 1_000_000
            nat.cities.append(City(name, cx, cy, pop, name=f"{name} CITY {i+1}"))
    return {"grid": grid, "nations": nations, "seed": seed}
