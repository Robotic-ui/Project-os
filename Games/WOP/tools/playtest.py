"""Headless SIM playtest for the WOP game (v2).

Runs AI-vs-AI matches (seeds 1-10 x easy/normal/hard) and a scripted
human-like player policy vs AI at each difficulty. Prints an aggregate
table, per-mechanic rates, and a short balance assessment.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from warops.phases import GameState
from warops.ai import AIController
from warops.config import UNIT_COSTS, AI_DIFFICULTIES, NATIONS

DIFFICULTIES = ["easy", "normal", "hard"]
SEEDS = list(range(1, 11))
PLAYER = "USA"
AI = "RUSSIA"


def _find_tile(game, nation, kind, used=None):
    own = game.world["ownership"]
    gw, gh, cell = own["gw"], own["gh"], own["cell"]
    grid = own["grid"]
    idx = {"USA": 1, "RUSSIA": 2, "CHINA": 3, "UK": 4}[nation]
    occupied = {(int(u.x // cell), int(u.y // cell)) for u in game.nations[nation]["units"]}
    cells = []
    for gy in range(gh):
        for gx in range(gw):
            if grid[gy * gw + gx] == idx and (gx, gy) not in occupied:
                cells.append(((gx + 0.5) * cell, (gy + 0.5) * cell))
    if kind in ("aa", "radar", "midcourse", "abm"):
        nat = game.world["nations"][nation]
        top = sorted(nat.cities, key=lambda c: c.population, reverse=True)[:10]
        if top:
            return min(cells, key=lambda c: min((c[0] - city.x) ** 2 + (c[1] - city.y) ** 2 for city in top)) if cells else None
    return cells[0] if cells else None


def run_match(seed, difficulty, player_policy=None, ai_policy=None):
    game = GameState(seed=seed, player_nation=PLAYER, ai_nation=AI,
                     difficulty=difficulty)
    initial_pop = game.population_total()
    full_log = []
    orig_log_msg = game.log_msg

    def recording_log(msg):
        full_log.append(msg)
        orig_log_msg(msg)

    game.log_msg = recording_log

    ai = AIController(AI, difficulty)
    player_ai = AIController(PLAYER, difficulty)

    wall_start = time.time()
    game.start_buildup()
    steps = 0
    max_steps = 30000
    while game.phase != "AFTERMATH" and steps < max_steps:
        steps += 1
        if player_policy is not None:
            player_policy(game, PLAYER)
        else:
            if game.phase == "BUILDUP":
                player_ai.buildup_actions(game)
            if game.phase == "ATTACK":
                player_ai.attack_actions(game)
        if ai_policy is not None:
            ai_policy(game, AI)
        else:
            if game.phase == "BUILDUP":
                ai.buildup_actions(game)
            if game.phase == "ATTACK":
                ai.attack_actions(game)
        game.update(0.1)
    wall_time = time.time() - wall_start

    log = full_log
    radar_warnings = sum(1 for msg in log if msg.startswith("RADAR WARNING"))
    launch_count = sum(1 for msg in log if "LAUNCH" in msg)
    midcourse_intercepted = sum(1 for msg in log if "MIDCOURSE INTERCEPTED" in msg)
    abm_intercepted = sum(1 for msg in log if "ABM INTERCEPTED" in msg)
    aa_intercepted = sum(1 for msg in log if "AA INTERCEPTED" in msg)
    fighter_kills = sum(1 for msg in log if "FIGHTER KILL" in msg)
    asw_kills = sum(1 for msg in log if "ASW KILL" in msg)
    aa_unit_kills = sum(1 for msg in log if "AA KILL" in msg)
    carrier_replenish = sum(1 for msg in log if "CARRIER REPLENISH" in msg)
    unit_losses = sum(1 for n in game.nations.values() for u in n["units"] if not u.alive)
    death_counter_events = len(game.death_counters)  # active counters at end

    final_pop = game.population_total()
    total_lost = initial_pop - final_pop
    units_deployed = sum(len(game.nations[n]["units"]) for n in game.nations)
    tech_bought = sum(sum(game.nations[n]["tech"].levels.values()) for n in game.nations)

    return {
        "seed": seed,
        "difficulty": difficulty,
        "duration": game.time,
        "attack_time": game.attack_timer,
        "verdict": game.verdict,
        "pop_lost": total_lost,
        "launches": launch_count,
        "midcourse": midcourse_intercepted,
        "abm": abm_intercepted,
        "aa": aa_intercepted,
        "radar": radar_warnings,
        "fighter_kills": fighter_kills,
        "asw_kills": asw_kills,
        "aa_unit_kills": aa_unit_kills,
        "carrier_replenish": carrier_replenish,
        "death_counter_events": death_counter_events,
        "unit_losses": unit_losses,
        "tech": tech_bought,
        "units": units_deployed,
        "player_pop": game.world["nations"][PLAYER].total_population(),
        "ai_pop": game.world["nations"][AI].total_population(),
        "steps": steps,
        "wall_time": wall_time,
    }


class HumanLikePolicy:
    """Scripted human-like player: balanced buildup, attack highest-value cities."""

    MIX = ["silo_field", "tel", "sub", "bomber", "cruiser", "carrier", "aa", "radar", "midcourse", "abm"]

    def __init__(self, nation=PLAYER):
        self.nation = nation
        self._last_launch = {}
        self._cooldown = 10.0

    def __call__(self, game, side):
        nat_units = game.nations[self.nation]["units"]
        stock = game.nations[self.nation]["stockpile"]
        tech = game.nations[self.nation]["tech"]
        for track in ("defense", "yield", "delivery"):
            cost = tech.cost(track)
            if cost is not None and stock.points >= cost:
                game.buy_tech(self.nation, track)
        for kind in self.MIX:
            cost = UNIT_COSTS[kind]
            if stock.points >= cost:
                tile = _find_tile(game, self.nation, kind)
                if tile and game.deploy_unit(self.nation, kind, tile[0], tile[1]):
                    pass
        if game.phase == "ATTACK":
            opponent = game.player_nation if self.nation == game.ai_nation else game.ai_nation
            enemy_nat = game.world["nations"][opponent]
            enemy_cities = [c for c in enemy_nat.cities if c.alive]
            if not enemy_cities:
                return
            target = max(enemy_cities, key=lambda c: c.population)
            yield_tier = tech.yield_tier()
            for unit in game.nations[self.nation]["units"]:
                if not unit.alive or unit.warhead_count <= 0:
                    continue
                if unit.kind not in ("silo", "silo_field", "tel", "sub", "bomber"):
                    continue
                last = self._last_launch.get(id(unit))
                if last is not None and game.time - last < self._cooldown:
                    continue
                self._last_launch[id(unit)] = game.time
                game.launch(self.nation, target, yield_tier, unit)
            from warops.units import MOBILE_KINDS
            for unit in game.nations[self.nation]["units"]:
                if not unit.alive or unit.kind not in MOBILE_KINDS or unit.dest is not None:
                    continue
                game.order_move(unit, target.x, target.y)


def main():
    print("=" * 78)
    print("AI-vs-AI matches (seeds 1-10 x easy/normal/hard)")
    print("=" * 78)
    rows = []
    for diff in DIFFICULTIES:
        for seed in SEEDS:
            r = run_match(seed, diff)
            rows.append(r)
            print(f"seed={r['seed']:2d} diff={r['difficulty']:6s} dur={r['duration']:6.1f}s verdict={r['verdict']:32s} "
                  f"pop_lost={r['pop_lost']//1_000_000}M launches={r['launches']:2d} "
                  f"MC={r['midcourse']} ABM={r['abm']} AA={r['aa']} F={r['fighter_kills']} ASW={r['asw_kills']} CR={r['carrier_replenish']} D={r['death_counter_events']} wall={r['wall_time']:.1f}s")

    print()
    print("=" * 78)
    print("Aggregate (AI-vs-AI)")
    print("=" * 78)
    print(f"{'diff':8s} {'avg dur':>8s} {'attack':>8s} {'pop lost':>10s} {'launches':>9s} {'MC rate':>8s} {'ABM rate':>9s} {'AA rate':>8s} {'F rate':>8s} {'ASW rate':>9s} {'CR rate':>8s} {'D rate':>8s}")
    for diff in DIFFICULTIES:
        sub = [r for r in rows if r["difficulty"] == diff]
        avg_dur = sum(r["duration"] for r in sub) / len(sub)
        avg_atk = sum(r["attack_time"] for r in sub) / len(sub)
        avg_lost = sum(r["pop_lost"] for r in sub) / len(sub)
        avg_launch = sum(r["launches"] for r in sub) / len(sub)
        tot_launch = sum(r["launches"] for r in sub)
        tot_mc = sum(r["midcourse"] for r in sub)
        tot_abm = sum(r["abm"] for r in sub)
        tot_aa = sum(r["aa"] for r in sub)
        tot_f = sum(r["fighter_kills"] for r in sub)
        tot_asw = sum(r["asw_kills"] for r in sub)
        tot_cr = sum(r["carrier_replenish"] for r in sub)
        tot_d = sum(r["death_counter_events"] for r in sub)
        avg_units = sum(r["units"] for r in sub) / len(sub)
        print(f"{diff:8s} {avg_dur:8.1f} {avg_atk:7.1f}s {avg_lost/1_000_000:9.1f}M {avg_launch:9.1f} {tot_mc/max(1,tot_launch):8.2f} {tot_abm/max(1,tot_launch):9.2f} {tot_aa/max(1,tot_launch):8.2f} {tot_f/max(1,tot_launch):8.2f} {tot_asw/max(1,tot_launch):9.2f} {tot_cr/max(1,tot_launch):8.2f} {tot_d/max(1,tot_launch):8.2f}")

    print()
    print("=" * 78)
    print("Human-like policy vs AI")
    print("=" * 78)
    for diff in DIFFICULTIES:
        for seed in SEEDS:
            policy = HumanLikePolicy(PLAYER)
            r = run_match(seed, diff, player_policy=policy)
            verdict = r["verdict"]
            outcome = "W" if verdict == "TOTAL VICTORY" else ("L" if verdict == "DEFEAT" else "D")
            print(f"seed={r['seed']:2d} diff={r['difficulty']:6s} dur={r['duration']:6.1f}s verdict={verdict:32s} outcome={outcome} pop_lost={r['pop_lost']//1_000_000}M launches={r['launches']:2d}")

    print()
    print("=" * 78)
    print("BALANCE ASSESSMENT")
    print("=" * 78)
    for diff in DIFFICULTIES:
        sub = [r for r in rows if r["difficulty"] == diff]
        avg_dur = sum(r["duration"] for r in sub) / len(sub)
        avg_lost = sum(r["pop_lost"] for r in sub) / len(sub) / 1_000_000
        tot_launch = sum(r["launches"] for r in sub)
        tot_mc = sum(r["midcourse"] for r in sub)
        tot_abm = sum(r["abm"] for r in sub)
        tot_aa = sum(r["aa"] for r in sub)
        mc_rate = tot_mc / max(1, tot_launch)
        abm_rate = tot_abm / max(1, tot_launch)
        aa_rate = tot_aa / max(1, tot_launch)
        f_rate = sum(r["fighter_kills"] for r in sub) / max(1, tot_launch)
        asw_rate = sum(r["asw_kills"] for r in sub) / max(1, tot_launch)
        cr_rate = sum(r["carrier_replenish"] for r in sub) / max(1, tot_launch)
        d_rate = sum(r["death_counter_events"] for r in sub) / max(1, tot_launch)
        verdicts = {}
        for r in sub:
            verdicts[r["verdict"]] = verdicts.get(r["verdict"], 0) + 1
        print(f"  {diff:6s}: avg {avg_dur:.1f}s, avg pop lost {avg_lost:.1f}M, MC {mc_rate:.2f} ABM {abm_rate:.2f} AA {aa_rate:.2f} F {f_rate:.2f} ASW {asw_rate:.2f} CR {cr_rate:.2f} D {d_rate:.2f}, verdicts {verdicts}")


if __name__ == "__main__":
    main()
