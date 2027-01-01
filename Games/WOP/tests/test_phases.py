"""Phase transitions, win conditions, layered defense, and an AI-vs-AI scripted match smoke test."""
from warops.phases import GameState
from warops.ai import AIController
from warops.units import Unit


def _defend(game, defender, kind, city, points=1000):
    """Give defender points and deploy a defense unit right at the city."""
    game.nations[defender]["stockpile"].points = points
    game.deploy_unit(defender, kind, city.x, city.y)


def test_radar_detects_inbound_missile():
    game = GameState(seed=7, player_nation="AZURE", ai_nation="CRIMSON")
    game.start_attack()
    city = game.world["nations"]["AZURE"].cities[0]
    _defend(game, "AZURE", "radar", city)
    m = game.launch("CRIMSON", city, 1)
    game.intercept_missiles("AZURE")
    assert m.detected
    assert any("RADAR WARNING" in msg for msg in game.log)


def test_midcourse_intercepts_icbm_with_site(monkeypatch):
    monkeypatch.setattr("warops.missiles.MIDCOURSE_INTERCEPT", 1.0)
    game = GameState(seed=7, player_nation="AZURE", ai_nation="CRIMSON")
    game.start_attack()
    city = game.world["nations"]["AZURE"].cities[0]
    _defend(game, "AZURE", "midcourse", city)
    m = game.launch("CRIMSON", city, 1)  # no unit -> kind defaults to icbm
    game.intercept_missiles("AZURE")
    assert m.intercepted
    assert m.intercepted_by == "midcourse"


def test_aa_intercepts_bomber_with_site(monkeypatch):
    monkeypatch.setattr("warops.missiles.AA_HIT", 1.0)
    game = GameState(seed=7, player_nation="AZURE", ai_nation="CRIMSON")
    game.start_attack()
    city = game.world["nations"]["AZURE"].cities[0]
    _defend(game, "AZURE", "aa", city)
    bomber = Unit("bomber", "CRIMSON", 0, 0)
    bomber.warhead_count = 1
    m = game.launch("CRIMSON", city, 0, bomber)
    assert m.kind == "bomber"
    game.intercept_missiles("AZURE")
    assert m.intercepted
    assert m.intercepted_by == "aa"


def test_midcourse_does_not_engage_bombers():
    """Midcourse layer is ICBM/SLBM-only (DESIGN §5)."""
    game = GameState(seed=7, player_nation="AZURE", ai_nation="CRIMSON")
    game.start_attack()
    city = game.world["nations"]["AZURE"].cities[0]
    _defend(game, "AZURE", "midcourse", city)
    bomber = Unit("bomber", "CRIMSON", 0, 0)
    bomber.warhead_count = 1
    m = game.launch("CRIMSON", city, 0, bomber)
    game.intercept_missiles("AZURE")
    assert not m.intercepted
    assert m in game.missiles


def test_no_defense_units_means_no_intercepts():
    game = GameState(seed=7, player_nation="AZURE", ai_nation="CRIMSON")
    game.start_attack()
    city = game.world["nations"]["AZURE"].cities[0]
    m = game.launch("CRIMSON", city, 1)
    game.intercept_missiles("AZURE")
    assert not m.intercepted
    assert m in game.missiles


def test_layers_roll_once_per_missile():
    """A layer already attempted is not re-rolled on later ticks (no per-tick spam)."""
    game = GameState(seed=7, player_nation="AZURE", ai_nation="CRIMSON")
    game.start_attack()
    city = game.world["nations"]["AZURE"].cities[0]
    _defend(game, "AZURE", "midcourse", city)
    m = game.launch("CRIMSON", city, 1)
    game.intercept_missiles("AZURE")
    assert "midcourse" in m.layers_attempted
    attempts_after_first = set(m.layers_attempted)
    game.intercept_missiles("AZURE")
    assert m.layers_attempted == attempts_after_first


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
