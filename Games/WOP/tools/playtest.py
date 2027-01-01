"""Headless SIM playtest for the WOP game.

Runs AI-vs-AI matches (seeds 1-10 x easy/normal/hard) and a scripted
human-like player policy vs AI at each difficulty. Prints an aggregate
table and a short balance assessment.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from warops.phases import GameState
from warops.ai import AIController
from warops.config import UNIT_COSTS, AI_DIFFICULTIES

DIFFICULTIES = ["easy", "normal", "hard"]
SEEDS = list(range(1, 11))


def run_match(seed, difficulty, player_policy=None, ai_policy=None):
    """One match. player_policy/ai_policy are callables (game, side) -> actions.

    Returns a record dict.
    """
    game = GameState(seed=seed, player_nation="AZURE", ai_nation="CRIMSON",
                     difficulty=difficulty)
    initial_pop = game.population_total()
    # keep a full, untruncated log for stats
    full_log = []
    orig_log_msg = game.log_msg
    def recording_log(msg):
        full_log.append(msg)
        orig_log_msg(msg)
    game.log_msg = recording_log
    launch_count = 0
    midcourse_intercepted = 0
    aa_intercepted = 0
    radar_warnings = 0

    ai = AIController("CRIMSON", difficulty)
    # player side defaults to an AI controller too (AI-vs-AI)
    player_ai = AIController("AZURE", difficulty)

    game.start_buildup()
    steps = 0
    max_steps = 20000  # safety cap
    while game.phase != "AFTERMATH" and steps < max_steps:
        steps += 1
        # count launches via log messages since GameState.launch appends them
        # (simple, robust to policy changes)
        if player_policy is not None:
            player_policy(game, "AZURE")
        else:
            if game.phase == "BUILDUP":
                player_ai.buildup_actions(game)
            if game.phase == "ATTACK":
                player_ai.attack_actions(game)
        if ai_policy is not None:
            ai_policy(game, "CRIMSON")
        else:
            if game.phase == "BUILDUP":
                ai.buildup_actions(game)
            if game.phase == "ATTACK":
                ai.attack_actions(game)
        game.update(0.1)

    # derive records from the full log (not the 50-message truncated one)
    log = full_log
    radar_warnings = sum(1 for msg in log if msg.startswith("RADAR WARNING"))
    launch_count = sum(1 for msg in log if "LAUNCH" in msg)
    midcourse_intercepted = sum(1 for msg in log if "MIDCOURSE INTERCEPTED" in msg)
    aa_intercepted = sum(1 for msg in log if "AA INTERCEPTED" in msg)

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
        "aa": aa_intercepted,
        "radar": radar_warnings,
        "tech": tech_bought,
        "units": units_deployed,
        "player_pop": game.world["nations"]["AZURE"].total_population(),
        "ai_pop": game.world["nations"]["CRIMSON"].total_population(),
        "steps": steps,
    }


class HumanLikePolicy:
    """Scripted human-like player: balanced buildup, attack highest-value cities."""

    MIX = ["silo", "sub", "aa", "radar", "midcourse", "bomber"]

    def __init__(self, nation="AZURE"):
        self.nation = nation
        self._last_launch = {}
        self._cooldown = 10.0

    def __call__(self, game, side):
        nat_units = game.nations[self.nation]["units"]
        stock = game.nations[self.nation]["stockpile"]
        tech = game.nations[self.nation]["tech"]
        # tech first
        for track in ("defense", "yield", "delivery"):
            cost = tech.cost(track)
            if cost is not None and stock.points >= cost:
                game.buy_tech(self.nation, track)
        # balanced deploy
        for kind in self.MIX:
            cost = UNIT_COSTS[kind]
            if stock.points >= cost:
                # find owned land tile without a unit
                tile = self._find_tile(game)
                if tile and game.deploy_unit(self.nation, kind, tile[0], tile[1]):
                    pass
        # attack: launch at highest-value enemy city
        if game.phase == "ATTACK":
            enemy_cities = []
            for name, n in game.world["nations"].items():
                if name == self.nation:
                    continue
                for c in n.cities:
                    if c.alive:
                        enemy_cities.append(c)
            if not enemy_cities:
                return
            target = max(enemy_cities, key=lambda c: c.population)
            yield_tier = tech.yield_tier()
            for unit in game.nations[self.nation]["units"]:
                if not unit.alive or unit.warhead_count <= 0:
                    continue
                if unit.kind not in ("silo", "sub", "bomber"):
                    continue
                last = self._last_launch.get(id(unit))
                if last is not None and game.time - last < self._cooldown:
                    continue
                self._last_launch[id(unit)] = game.time
                game.launch(self.nation, target, yield_tier, unit)

    def _find_tile(self, game):
        grid = game.world["grid"]
        occupied = {(u.x, u.y) for u in game.nations[self.nation]["units"]}
        for y in range(len(grid)):
            for x in range(len(grid[y])):
                if grid[y][x] in (".", "^") and game.world_nation_at(x, y) == self.nation and (x, y) not in occupied:
                    return (x, y)
        return None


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
                  f"MC={r['midcourse']} AA={r['aa']} radar={r['radar']} tech={r['tech']} units={r['units']}")

    print()
    print("=" * 78)
    print("Aggregate (AI-vs-AI)")
    print("=" * 78)
    print(f"{'diff':8s} {'avg dur':>8s} {'attack':>8s} {'avg pop lost':>13s} {'avg launches':>13s} {'MC rate':>8s} {'AA rate':>8s} {'avg tech':>8s} {'avg units':>9s}")
    for diff in DIFFICULTIES:
        sub = [r for r in rows if r["difficulty"] == diff]
        avg_dur = sum(r["duration"] for r in sub) / len(sub)
        avg_atk = sum(r["attack_time"] for r in sub) / len(sub)
        avg_lost = sum(r["pop_lost"] for r in sub) / len(sub)
        avg_launch = sum(r["launches"] for r in sub) / len(sub)
        avg_mc = sum(r["midcourse"] for r in sub) / len(sub)
        avg_aa = sum(r["aa"] for r in sub) / len(sub)
        avg_tech = sum(r["tech"] for r in sub) / len(sub)
        avg_units = sum(r["units"] for r in sub) / len(sub)
        print(f"{diff:8s} {avg_dur:8.1f} {avg_atk:7.1f}s {avg_lost/1_000_000:12.1f}M {avg_launch:13.1f} {avg_mc:8.2f} {avg_aa:8.2f} {avg_tech:8.1f} {avg_units:9.1f}")

    # interception rate: intercepts / launches (per layer)
    print()
    print("Interception rate (intercepted / launches):")
    for diff in DIFFICULTIES:
        sub = [r for r in rows if r["difficulty"] == diff]
        tot_mc = sum(r["midcourse"] for r in sub)
        tot_aa = sum(r["aa"] for r in sub)
        tot_launch = sum(r["launches"] for r in sub)
        print(f"  {diff:6s}: midcourse {tot_mc/tot_launch:.2f}  aa {tot_aa/tot_launch:.2f}  total {(tot_mc+tot_aa)/tot_launch:.2f}")

    print()
    print("=" * 78)
    print("Human-like policy vs AI")
    print("=" * 78)
    for diff in DIFFICULTIES:
        for seed in SEEDS:
            policy = HumanLikePolicy("AZURE")
            r = run_match(seed, diff, player_policy=policy)
            verdict = r["verdict"]
            # human won if verdict indicates AZURE victory (TOTAL VICTORY / SURVIVORS with AZURE alive)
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
        tot_aa = sum(r["aa"] for r in sub)
        mc_rate = tot_mc / max(1, tot_launch)
        aa_rate = tot_aa / max(1, tot_launch)
        verdicts = {}
        for r in sub:
            verdicts[r["verdict"]] = verdicts.get(r["verdict"], 0) + 1
        print(f"  {diff:6s}: avg {avg_dur:.1f}s, avg pop lost {avg_lost:.1f}M, MC rate {mc_rate:.2f}, AA rate {aa_rate:.2f}, verdicts {verdicts}")


if __name__ == "__main__":
    main()
