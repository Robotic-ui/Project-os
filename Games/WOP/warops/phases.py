"""GameState machine: STANDBY / BUILDUP / ATTACK / AFTERMATH."""
import random

from .config import (BUILDUP_SECONDS, ATTACK_MAX_SECONDS, DEFCON_START,
                     DEFCON_END, NATIONS, YIELDS)
from .world import build_world
from .units import TechTree, Stockpile, Unit
from .missiles import Missile, detonate, distance


class GameState:
    """Holds the whole match: world, nations' units, tech, missiles, phase."""

    def __init__(self, seed=1, seed_player=1, seed_ai=1, player_nation="AZURE",
                 ai_nation="CRIMSON", difficulty="normal", seed_rng=None):
        self.world = build_world(seed)
        self.rng = random.Random(seed_rng if seed_rng is not None else seed)
        self.player_nation = player_nation
        self.ai_nation = ai_nation
        self.difficulty = difficulty
        self.phase = "STANDBY"
        self.defcon = DEFCON_START
        self.buildup_timer = BUILDUP_SECONDS
        self.attack_timer = 0.0
        self.time = 0.0
        self.missiles = []
        self.log = []
        self.verdict = None
        # per-nation state
        self.nations = {}
        for name in NATIONS:
            self.nations[name] = {
                "units": [],
                "tech": TechTree(),
                "stockpile": Stockpile(),
            }
        self.nations[self.player_nation]["stockpile"].points = 100
        self.nations[self.ai_nation]["stockpile"].points = 100
        self._setup_player_ai()

    def _setup_player_ai(self):
        """Initialize player/AI stockpile points from difficulty."""
        from .config import AI_DIFFICULTIES
        ai_cfg = AI_DIFFICULTIES.get(self.difficulty, AI_DIFFICULTIES["normal"])
        self.nations[self.ai_nation]["stockpile"].points = ai_cfg["points"]

    def log_msg(self, msg):
        self.log.append(msg)
        if len(self.log) > 50:
            self.log.pop(0)

    def phase_enter(self, phase):
        self.phase = phase
        self.log_msg(f"PHASE: {phase}")

    def start_buildup(self):
        self.phase_enter("BUILDUP")
        self.defcon = DEFCON_START
        self.buildup_timer = BUILDUP_SECONDS

    def start_attack(self):
        self.phase_enter("ATTACK")
        self.defcon = 1
        self.attack_timer = 0.0

    def start_aftermath(self):
        self.phase_enter("AFTERMATH")
        self.verdict = self._compute_verdict()

    def _compute_verdict(self):
        pp = self.world["nations"][self.player_nation].total_population()
        ap = self.world["nations"][self.ai_nation].total_population()
        if pp <= 0 and ap <= 0:
            return "MUTUAL ASSURED DESTRUCTION"
        if pp <= 0:
            return "DEFEAT"
        if ap <= 0:
            return "TOTAL VICTORY"
        return "SURVIVORS"

    def _strike_capacity(self, nation):
        n = self.world["nations"][nation]
        units = self.nations[nation]["units"]
        cap = 0
        for u in units:
            if u.kind in ("silo", "sub", "bomber") and u.alive:
                cap += u.warhead_count
        return cap

    def update(self, dt):
        """Advance the simulation by dt seconds. Returns the current phase."""
        self.time += dt
        if self.phase == "STANDBY":
            return self.phase
        if self.phase == "BUILDUP":
            self._update_buildup(dt)
        elif self.phase == "ATTACK":
            self._update_attack(dt)
        # update missiles
        surviving = []
        for m in self.missiles:
            if m.update(dt):
                surviving.append(m)
            else:
                if not m.intercepted:
                    detonate(m, self.world, self.rng)
        self.missiles = surviving
        return self.phase

    def _update_buildup(self, dt):
        self.buildup_timer -= dt
        # DEFCON ticks down automatically every ~75s
        elapsed = BUILDUP_SECONDS - self.buildup_timer
        self.defcon = max(DEFCON_END, DEFCON_START - int(elapsed / 75))
        if self.buildup_timer <= 0 or self.defcon <= DEFCON_END:
            self.start_attack()

    def _update_attack(self, dt):
        self.attack_timer += dt
        pp = self.world["nations"][self.player_nation].total_population()
        ap = self.world["nations"][self.ai_nation].total_population()
        if pp <= 0 or ap <= 0:
            self.start_aftermath()
            return
        # MAD check: no strike capacity left on either side
        if self._strike_capacity(self.player_nation) <= 0 and self._strike_capacity(self.ai_nation) <= 0:
            self.start_aftermath()
            return
        if self.attack_timer >= ATTACK_MAX_SECONDS:
            self.start_aftermath()

    def launch(self, nation, target_city, yield_tier=None, unit=None):
        """Launch a missile from a unit toward a target city."""
        tech = self.nations[nation]["tech"]
        if yield_tier is None:
            yield_tier = tech.yield_tier()
        tech_bonus = tech.speed_bonus()
        m = Missile(nation, 0, 0, target_city, yield_tier, self.rng)
        if unit is not None:
            m.sx, m.sy = unit.x, unit.y
            unit.warhead_count -= 1
            if unit.warhead_count <= 0:
                unit.alive = False
        # speed bonus reduces flight time
        m.flight_time = max(2.0, m.flight_time * (1.0 - tech_bonus))
        self.missiles.append(m)
        self.log_msg(f"{nation} LAUNCH -> {target_city.name}")
        return m

    def intercept_missiles(self, defender_nation):
        """Roll midcourse interception for missiles inbound to defender_nation."""
        tech = self.nations[defender_nation]["tech"]
        new_missiles = []
        for m in self.missiles:
            if m.target.nation == defender_nation and not m.intercepted:
                from .missiles import roll_intercept
                if roll_intercept("midcourse", self.rng, tech):
                    m.intercepted = True
                    m.intercepted_by = "midcourse"
                    m.alive = False
                    self.log_msg(f"MIDCOURSE INTERCEPTED {m.nation} missile")
                    continue
            new_missiles.append(m)
        self.missiles = new_missiles

    def deploy_unit(self, nation, kind, x, y):
        """Deploy a unit on an owned tile; returns the Unit or None if unaffordable."""
        from .units import UNIT_COSTS
        cost = UNIT_COSTS[kind]
        stock = self.nations[nation]["stockpile"]
        if not stock.spend(cost):
            return None
        unit = Unit(kind, nation, x, y)
        self.nations[nation]["units"].append(unit)
        self.log_msg(f"{nation} DEPLOYED {kind.upper()}")
        return unit

    def buy_tech(self, nation, track):
        stock = self.nations[nation]["stockpile"]
        tech = self.nations[nation]["tech"]
        cost = tech.cost(track)
        if cost is None or not stock.spend(cost):
            return False
        tech.levels[track] += 1
        return True

    def world_nation_at(self, x, y):
        from .world import nation_of
        return nation_of(x, y)

    def total_population(self, nation):
        return self.world["nations"][nation].total_population()

    def population_total(self):
        return sum(n.total_population() for n in self.world["nations"].values())
