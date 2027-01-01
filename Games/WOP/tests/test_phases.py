"""Phase transitions, win conditions, and an AI-vs-AI scripted match smoke test."""
from warops.phases import GameState
from warops.ai import AIController


def test_phase_transition_buildup_to_attack():
    game = GameState(seed=1, player_nation="AZURE", ai_nation="CRIMSON")
    game.start_buildup()
    assert game.phase == "BUILDUP"
    # advance until attack begins (DEFCON hits 2 or timer expires)
    for _ in range(10000):
        game.update(0.1)
        if game.phase == "ATTACK":
            break
    assert game.phase == "ATTACK"


def test_game_state_init():
    game = GameState(seed=1, player_nation="AZURE", ai_nation="CRIMSON")
    assert game.phase == "STANDBY"
    assert game.defcon == 5
    assert game.population_total() > 0


def test_scripted_full_match_ai_vs_ai_reaches_terminal():
    """Run AI vs AI until AFTERMATH (terminal phase)."""
    game = GameState(seed=1, player_nation="AZURE", ai_nation="CRIMSON",
                     difficulty="normal")
    ai = AIController("CRIMSON", "normal")
    player_ai = AIController("AZURE", "normal")
    game.start_buildup()
    steps = 0
    while game.phase != "AFTERMATH" and steps < 50000:
        ai.buildup_actions(game)
        player_ai.buildup_actions(game)
        ai.attack_actions(game)
        player_ai.attack_actions(game)
        game.update(0.1)
        game.intercept_missiles("AZURE")
        game.intercept_missiles("CRIMSON")
        steps += 1
    assert game.phase == "AFTERMATH"
    assert game.verdict is not None
