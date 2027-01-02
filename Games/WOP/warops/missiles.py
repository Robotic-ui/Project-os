"""Missile flight sim, interception layers, detonation and blast damage."""

from .config import YIELDS, MIDCOURSE_INTERCEPT, AA_HIT, ABM_INTERCEPT


class Missile:
    """A launched projectile heading toward a target city.

    kind: "icbm" (silo/silo_field/tel), "slbm" (sub), or "bomber" — decides
    which interception layers can engage it.
    """

    def __init__(self, nation, start_x, start_y, target, yield_tier, rng=None, kind="icbm"):
        self.nation = nation
        self.sx, self.sy = start_x, start_y
        self.target = target  # City
        self.yield_tier = yield_tier
        self.yield_def = YIELDS[yield_tier]
        self.kind = kind
        self.flight_time = self.yield_def["flight"]
        self.elapsed = 0.0
        self.alive = True
        self.intercepted = False
        self.intercepted_by = None
        self.detected = False          # radar has warned the defender
        self.layers_attempted = set()  # one roll per missile per layer
        self._rng = rng

    def progress(self):
        return min(1.0, self.elapsed / self.flight_time)

    def position(self):
        p = self.progress()
        x = self.sx + (self.target.x - self.sx) * p
        y = self.sy + (self.target.y - self.sy) * p
        return x, y

    def update(self, dt):
        self.elapsed += dt
        if self.elapsed >= self.flight_time:
            self.alive = False
        return self.alive


def distance(ax, ay, bx, by):
    return ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5


def roll_intercept(kind, rng, tech=None):
    """Roll an interception layer. Returns True if the missile is intercepted."""
    if kind == "midcourse":
        chance = MIDCOURSE_INTERCEPT
        if tech is not None:
            chance += tech.midcourse_bonus()
        return rng.random() < chance
    if kind == "abm":
        chance = ABM_INTERCEPT
        if tech is not None and hasattr(tech, "abm_bonus"):
            chance += tech.abm_bonus()
        return rng.random() < chance
    if kind == "aa":
        chance = AA_HIT
        if tech is not None:
            chance += tech.aa_hit_bonus()
        return rng.random() < chance
    return False


def detonate(missile, world, rng):
    """Resolve detonation: population loss scaled by yield and proximity.

    Returns list of (city, losses) for every city that took losses > 0
    (target + blast radius).
    """
    blast = missile.yield_def["blast"]
    loss_frac = missile.yield_def["pop_loss"]
    hits = []
    for nation in world["nations"].values():
        for city in nation.cities:
            if not city.alive:
                continue
            d = distance(city.x, city.y, missile.target.x, missile.target.y)
            if d <= blast:
                frac = loss_frac * max(0.2, 1.0 - d / (blast + 1))
                lost = int(city.population * frac)
                city.damage(lost)
                if lost > 0:
                    hits.append((city, lost))
    return hits
