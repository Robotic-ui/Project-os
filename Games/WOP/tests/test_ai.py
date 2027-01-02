"""AI spends points, launches at DEFCON 1, no crashes."""
from warops.phases import GameState
from warops.ai import AIController


def test_doctrine_wired_to_difficulty():
    assert AIController("X", "easy").doctrine == "turtle"
    assert AIController("X", "normal").doctrine == "balanced"
    assert AIController("X", "hard").doctrine == "aggressive"
    assert AIController("X", "hard", doctrine="turtle").doctrine == "turtle"


def test_maxed_tech_track_skipped_gracefully():
    game = GameState(seed=9, player_nation="USA", ai_nation="RUSSIA")
    ai = AIController("RUSSIA", "normal")
    game.start_buildup()
    for track in ("defense", "yield", "delivery"):
        for _ in range(3):
            game.buy_tech("RUSSIA", track)
    actions = ai.buildup_actions(game)
    assert isinstance(actions, list)


def test_ai_spends_points_in_buildup():
    game = GameState(seed=2, player_nation="USA", ai_nation="RUSSIA", difficulty="normal")
    ai = AIController("RUSSIA", "normal")
    game.start_buildup()
    actions = ai.buildup_actions(game)
    assert len(actions) > 0
    assert game.nations["RUSSIA"]["stockpile"].points < 100
    assert len(game.nations["RUSSIA"]["units"]) > 0


def test_ai_launches_in_attack():
    game = GameState(seed=2, player_nation="USA", ai_nation="RUSSIA", difficulty="normal")
    ai = AIController("RUSSIA", "normal")
    game.start_buildup()
    ai.buildup_actions(game)
    game.start_attack()
    actions = ai.attack_actions(game)
    assert len(actions) > 0
    assert len(game.missiles) > 0


def test_attack_targets_direct_opponent_only():
    game = GameState(seed=2, player_nation="USA", ai_nation="RUSSIA", difficulty="normal")
    ai = AIController("RUSSIA", "normal")
    game.start_attack()
    game.nations["RUSSIA"]["units"].append(
        __import__("warops.units", fromlist=["Unit"]).Unit("silo", "RUSSIA", 100, 100))
    ai.attack_actions(game)
    for m in game.missiles:
        assert m.target.faction == "USA"


def test_ai_no_crash_over_long_match():
    game = GameState(seed=5, player_nation="USA", ai_nation="RUSSIA", difficulty="hard")
    ai = AIController("RUSSIA", "hard")
    game.start_buildup()
    for _ in range(2000):
        ai.buildup_actions(game)
        ai.attack_actions(game)
        game.update(0.1)
        if game.phase == "AFTERMATH":
            break
    assert game.phase in ("STANDBY", "BUILDUP", "ATTACK", "AFTERMATH")
