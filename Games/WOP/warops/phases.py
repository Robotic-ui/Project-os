"""GameState machine: STANDBY / BUILDUP / ATTACK / AFTERMATH."""
import random

from .config import (BUILDUP_SECONDS, ATTACK_MAX_SECONDS, DEFCON_START,
                     DEFCON_END, NATIONS, YIELDS, RADAR_RANGE,
                     MIDCOURSE_RANGE, AA_RANGE, ABM_RANGE, ASW_RANGE,
                     FIGHTER_RANGE, DEATH_TTL, ABM_INTERCEPT, ASW_HIT,
                     FIGHTER_HIT, UNIT_COOLDOWN, CARRIER_REPLENISH,
                     CARRIER_FIGHTER_CAP, MOVE_SPEED, AI_DIFFICULTIES, AA_HIT)
from .world import build_world, nation_of
from .units import TechTree, Stockpile, Unit, STATIC_KINDS, MOBILE_KINDS, STRIKE_KINDS, MISSILE_KIND
from .missiles import Missile, detonate, distance


class GameState:
    """Holds the whole match: world, nations' units, tech, missiles, phase."""

    def __init__(self, seed=1, seed_player=1, seed_ai=1, player_nation="USA",
                 ai_nation="RUSSIA", difficulty="normal", seed_rng=None):
        self.world = build_world(seed)
        self.initial_pop = {name: nat.total_population() for name, nat in self.world["nations"].items()}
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
        self.explosions = []   # {x, y, age, blast, intercepted}
        self.radar_flash = None
        self.death_counters = []  # {"city": City, "dead": int, "until": float}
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
        pp_frac = pp / self.initial_pop[self.player_nation]
        ap_frac = ap / self.initial_pop[self.ai_nation]
        if pp_frac <= 0.35 and ap_frac <= 0.35:
            return "MUTUAL ASSURED DESTRUCTION"
        if pp_frac <= 0.35:
            return "DEFEAT"
        if ap_frac <= 0.35:
            return "TOTAL VICTORY"
        if pp_frac <= 0.7 and ap_frac > pp_frac:
            return "DEFEAT"
        if ap_frac <= 0.7 and pp_frac > ap_frac:
            return "TOTAL VICTORY"
        return "SURVIVORS"

    def _strike_capacity(self, nation):
        units = self.nations[nation]["units"]
        cap = 0
        for u in units:
            if u.kind in STRIKE_KINDS and u.alive:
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
            # layered defense runs every tick for nations with inbound missiles
            for defender in {m.target.faction for m in self.missiles if not m.intercepted}:
                self.intercept_missiles(defender)
            self._unit_combat()
            self._replenish_carriers()
        # movement (any alive mobile unit with a dest)
        for name, state in self.nations.items():
            for u in state["units"]:
                if u.alive and u.dest and u.kind in MOBILE_KINDS:
                    speed = MOVE_SPEED.get(u.kind, 0.0)
                    if speed <= 0:
                        u.dest = None
                        continue
                    dx = u.dest[0] - u.x
                    dy = u.dest[1] - u.y
                    d = (dx * dx + dy * dy) ** 0.5
                    step = speed * dt
                    if d <= max(1.0, step):
                        u.x = u.dest[0]
                        u.y = u.dest[1]
                        u.dest = None
                    else:
                        u.x += dx / d * step
                        u.y += dy / d * step
        # update missiles
        surviving = []
        for m in self.missiles:
            if m.update(dt):
                surviving.append(m)
            else:
                if not m.intercepted:
                    hits = detonate(m, self.world, self.rng)
                    for city, lost in hits:
                        self._add_death_counter(city, lost)
                    self.explosions.append({"x": m.target.x, "y": m.target.y, "age": 0.0,
                                            "blast": m.yield_def["blast"], "intercepted": False})
                else:
                    px, py = m.position()
                    self.explosions.append({"x": px, "y": py, "age": 0.0,
                                            "blast": 2, "intercepted": True})
        self.missiles = surviving
        # age explosions
        surviving_exp = []
        for e in self.explosions:
            e["age"] += dt
            if e["age"] < 4.0:
                surviving_exp.append(e)
        self.explosions = surviving_exp
        # expire death counters
        self.death_counters = [c for c in self.death_counters if c["until"] > self.time]
        return self.phase

    def _add_death_counter(self, city, lost):
        for counter in self.death_counters:
            if counter["city"] is city:
                counter["dead"] = lost
                counter["until"] = self.time + DEATH_TTL
                return
        self.death_counters.append({"city": city, "dead": lost, "until": self.time + DEATH_TTL})

    def _unit_combat(self):
        """Unit-vs-unit counters (cruiser ASW, fighter vs bombers, aa vs air)."""
        for nation_name, state in self.nations.items():
            units = state["units"]
            for defender in units:
                if not defender.alive:
                    continue
                if defender.last_fire is not None and self.time - defender.last_fire < UNIT_COOLDOWN:
                    continue
                if defender.kind == "cruiser":
                    for enemy in self._enemy_units(nation_name):
                        if enemy.alive and enemy.kind == "sub" \
                                and distance(defender.x, defender.y, enemy.x, enemy.y) <= ASW_RANGE:
                            if self.rng.random() < ASW_HIT:
                                enemy.alive = False
                                defender.last_fire = self.time
                                self.log_msg(f"ASW KILL: {nation_name} cruiser sunk {enemy.nation} sub")
                                break
                elif defender.kind == "fighter":
                    for enemy in self._enemy_units(nation_name):
                        if enemy.alive and enemy.kind == "bomber" \
                                and distance(defender.x, defender.y, enemy.x, enemy.y) <= FIGHTER_RANGE:
                            if self.rng.random() < FIGHTER_HIT:
                                enemy.alive = False
                                defender.last_fire = self.time
                                self.log_msg(f"FIGHTER KILL: {nation_name} fighter shot down {enemy.nation} bomber")
                                break
                elif defender.kind == "aa":
                    for enemy in self._enemy_units(nation_name):
                        if enemy.alive and enemy.kind in ("bomber", "fighter") \
                                and distance(defender.x, defender.y, enemy.x, enemy.y) <= AA_RANGE:
                            if self.rng.random() < AA_HIT:
                                enemy.alive = False
                                defender.last_fire = self.time
                                self.log_msg(f"AA KILL: {nation_name} AA shot down {enemy.nation} {enemy.kind}")
                                break

    def _enemy_units(self, nation_name):
        enemy = self.player_nation if nation_name == self.ai_nation else self.ai_nation
        return self.nations[enemy]["units"]

    def _replenish_carriers(self):
        for nation_name, state in self.nations.items():
            for carrier in state["units"]:
                if not carrier.alive or carrier.kind != "carrier":
                    continue
                if carrier.last_replenish is not None and self.time - carrier.last_replenish < CARRIER_REPLENISH:
                    continue
                fighters = [u for u in state["units"] if u.kind == "fighter" and u.alive]
                # count fighters associated with this carrier's nation
                if len(fighters) < CARRIER_FIGHTER_CAP * sum(
                        1 for c in state["units"] if c.kind == "carrier" and c.alive):
                    new_fighter = Unit("fighter", nation_name, carrier.x, carrier.y)
                    state["units"].append(new_fighter)
                    carrier.last_replenish = self.time
                    self.log_msg(f"CARRIER REPLENISH: {nation_name} spawned fighter")

    def _update_buildup(self, dt):
        self.buildup_timer -= dt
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
        kind = MISSILE_KIND.get(unit.kind, "icbm") if unit is not None else "icbm"
        m = Missile(nation, 0, 0, target_city, yield_tier, self.rng, kind=kind)
        if unit is not None:
            m.sx, m.sy = unit.x, unit.y
            unit.warhead_count -= 1
            if unit.warhead_count <= 0:
                unit.alive = False
        m.flight_time = max(2.0, m.flight_time * (1.0 - tech_bonus))
        self.missiles.append(m)
        self.log_msg(f"{nation} LAUNCH -> {target_city.name}")
        return m

    def intercept_missiles(self, defender_nation):
        """Run layered defense for missiles inbound to defender_nation."""
        from .missiles import roll_intercept
        tech = self.nations[defender_nation]["tech"]
        units = self.nations[defender_nation]["units"]
        radars = [u for u in units if u.kind == "radar" and u.alive]
        midcourses = [u for u in units if u.kind == "midcourse" and u.alive]
        aas = [u for u in units if u.kind == "aa" and u.alive]
        abms = [u for u in units if u.kind == "abm" and u.alive]
        radar_range = RADAR_RANGE + tech.radar_range_bonus()
        new_missiles = []
        for m in self.missiles:
            if m.target.faction != defender_nation or m.intercepted:
                new_missiles.append(m)
                continue
            if not m.detected and any(
                    distance(r.x, r.y, m.target.x, m.target.y) <= radar_range
                    for r in radars):
                m.detected = True
                self.radar_flash = self.time
                self.log_msg(f"RADAR WARNING: {m.nation} {m.kind.upper()} -> {m.target.name}")
            # Midcourse
            if m.kind in ("icbm", "slbm") and "midcourse" not in m.layers_attempted \
                    and any(distance(u.x, u.y, m.target.x, m.target.y) <= MIDCOURSE_RANGE
                            for u in midcourses):
                m.layers_attempted.add("midcourse")
                if roll_intercept("midcourse", self.rng, tech):
                    m.intercepted = True
                    m.intercepted_by = "midcourse"
                    m.alive = False
                    self.log_msg(f"MIDCOURSE INTERCEPTED {m.nation} {m.kind.upper()}")
                    continue
            # ABM (terminal phase, progress >= 0.75)
            if m.kind in ("icbm", "slbm") and m.progress() >= 0.75 \
                    and "abm" not in m.layers_attempted \
                    and any(distance(u.x, u.y, m.target.x, m.target.y) <= ABM_RANGE
                            for u in abms):
                m.layers_attempted.add("abm")
                if roll_intercept("abm", self.rng, tech):
                    m.intercepted = True
                    m.intercepted_by = "abm"
                    m.alive = False
                    self.log_msg(f"ABM INTERCEPTED {m.nation} {m.kind.upper()}")
                    continue
            # AA
            reentry = m.kind in ("icbm", "slbm") and m.progress() >= 0.7
            if (m.kind == "bomber" or reentry) and "aa" not in m.layers_attempted \
                    and any(distance(u.x, u.y, m.target.x, m.target.y) <= AA_RANGE
                            for u in aas):
                m.layers_attempted.add("aa")
                if roll_intercept("aa", self.rng, tech):
                    m.intercepted = True
                    m.intercepted_by = "aa"
                    m.alive = False
                    self.log_msg(f"AA INTERCEPTED {m.nation} {m.kind.upper()}")
                    continue
            new_missiles.append(m)
        self.missiles = new_missiles

    def deploy_unit(self, nation, kind, x, y):
        """Deploy a unit; returns the Unit or None if unaffordable."""
        from .units import UNIT_COSTS
        if kind not in UNIT_COSTS:
            return None
        cost = UNIT_COSTS[kind]
        stock = self.nations[nation]["stockpile"]
        if not stock.spend(cost):
            return None
        unit = Unit(kind, nation, x, y)
        self.nations[nation]["units"].append(unit)
        self.log_msg(f"{nation} DEPLOYED {kind.upper()}")
        return unit

    def order_move(self, unit, x, y):
        """Set a mobile unit's destination (in-bounds). Returns bool."""
        if not unit.alive or unit.kind not in MOBILE_KINDS:
            return False
        if not (0 <= x <= self.world["w"] and 0 <= y <= self.world["h"]):
            return False
        unit.dest = (float(x), float(y))
        return True

    def buy_tech(self, nation, track):
        stock = self.nations[nation]["stockpile"]
        tech = self.nations[nation]["tech"]
        cost = tech.cost(track)
        if cost is None or not stock.spend(cost):
            return False
        tech.levels[track] += 1
        return True

    def world_nation_at(self, x, y):
        return nation_of(x, y)

    def total_population(self, nation):
        return self.world["nations"][nation].total_population()

    def population_total(self):
        return sum(n.total_population() for n in self.world["nations"].values())


