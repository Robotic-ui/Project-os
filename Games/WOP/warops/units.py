"""Unit definitions, stockpile points, and the lite tech tree."""

from .config import UNIT_COSTS, TECH_COSTS, START_POINTS

# 12-kind v2 roster (contract §5)
STATIC_KINDS = {"silo", "silo_field", "aa", "radar", "midcourse", "abm"}
MOBILE_KINDS = {"tel", "sub", "bomber", "cruiser", "carrier", "fighter"}
STRIKE_KINDS = {"silo", "silo_field", "tel", "sub", "bomber"}

UNIT_WARHEADS = {
    "silo": 8,
    "silo_field": 16,
    "tel": 4,
    "sub": 5,
    "bomber": 1,
    "cruiser": 0,
    "carrier": 0,
    "fighter": 0,
    "aa": 0,
    "radar": 0,
    "midcourse": 0,
    "abm": 0,
}

MISSILE_KIND = {
    "silo": "icbm",
    "silo_field": "icbm",
    "tel": "icbm",
    "sub": "slbm",
    "bomber": "bomber",
}


class TechTree:
    """3 tracks x 3 tiers per nation, bought with stockpile points."""

    TRACKS = ["delivery", "defense", "yield"]

    def __init__(self):
        self.levels = {t: 0 for t in self.TRACKS}

    def cost(self, track):
        lvl = self.levels[track]
        return TECH_COSTS[lvl + 1] if lvl < 3 else None

    def buy(self, track, points=None):
        c = self.cost(track)
        if c is None:
            return False
        if points is not None and points < c:
            return False
        self.levels[track] += 1
        return c

    def accuracy_bonus(self):
        return self.levels["delivery"] * 0.05

    def speed_bonus(self):
        return self.levels["delivery"] * 0.1

    def decoy_chance(self):
        return self.levels["delivery"] * 0.15 if self.levels["delivery"] >= 2 else 0.0

    def radar_range_bonus(self):
        return self.levels["defense"] * 5

    def aa_hit_bonus(self):
        return self.levels["defense"] * 0.1

    def midcourse_bonus(self):
        return self.levels["defense"] * 0.1

    def abm_bonus(self):
        return self.levels["defense"] * 0.05

    def yield_tier(self):
        return min(self.levels["yield"], 2)


class Unit:
    """A deployable unit (12-kind v2 roster)."""

    def __init__(self, kind, nation, x, y):
        self.kind = kind
        self.nation = nation
        self.x = x
        self.y = y
        self.warhead_count = UNIT_WARHEADS.get(kind, 0)
        self.alive = True
        self.dest = None               # (x, y) tuple or None
        self.last_fire = None          # time of last unit-vs-unit engagement
        self.last_replenish = None     # carrier replenish timestamp

    def cost(self):
        return UNIT_COSTS[self.kind]

    def is_static(self):
        return self.kind in STATIC_KINDS


class Stockpile:
    """Per-nation point pool for units and tech."""

    def __init__(self, points=START_POINTS):
        self.points = points

    def spend(self, amount):
        if self.points < amount:
            return False
        self.points -= amount
        return True

    def total(self):
        return self.points
