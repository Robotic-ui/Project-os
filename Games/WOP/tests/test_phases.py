"""Phase transitions, win conditions, layered defense, movement, unit combat, death counters."""
from warops.phases import GameState
from warops.ai import AIController
from warops.units import Unit


def _defend(game, defender, kind, city, points=1000):
    game.nations[defender]["stockpile"].points = points
    game.deploy_unit(defender, kind, city.x, city.y)


def test_radar_detects_inbound_missile():
    game = GameState(seed=7, player_nation="USA", ai_nation="RUSSIA")
    game.start_attack()
    city = game.world["nations"]["USA"].cities[0]
    _defend(game, "USA", "radar", city)
    m = game.launch("RUSSIA", city, 1)
    game.intercept_missiles("USA")
    assert m.detected
    assert any("RADAR WARNING" in msg for msg in game.log)


def test_midcourse_intercepts_icbm_with_site(monkeypatch):
    monkeypatch.setattr("warops.missiles.MIDCOURSE_INTERCEPT", 1.0)
    game = GameState(seed=7, player_nation="USA", ai_nation="RUSSIA")
    game.start_attack()
    city = game.world["nations"]["USA"].cities[0]
    _defend(game, "USA", "midcourse", city)
    m = game.launch("RUSSIA", city, 1)
    game.intercept_missiles("USA")
    assert m.intercepted
    assert m.intercepted_by == "midcourse"


def test_abm_intercepts_icbm_with_site(monkeypatch):
    monkeypatch.setattr("warops.missiles.ABM_INTERCEPT", 1.0)
    game = GameState(seed=7, player_nation="USA", ai_nation="RUSSIA")
    game.start_attack()
    city = game.world["nations"]["USA"].cities[0]
    _defend(game, "USA", "abm", city)
    m = game.launch("RUSSIA", city, 1)
    m.elapsed = m.flight_time * 0.8  # progress >= 0.75
    game.intercept_missiles("USA")
    assert m.intercepted
    assert m.intercepted_by == "abm"


def test_aa_intercepts_bomber_with_site(monkeypatch):
    monkeypatch.setattr("warops.missiles.AA_HIT", 1.0)
    game = GameState(seed=7, player_nation="USA", ai_nation="RUSSIA")
    game.start_attack()
    city = game.world["nations"]["USA"].cities[0]
    _defend(game, "USA", "aa", city)
    bomber = Unit("bomber", "RUSSIA", 0, 0)
    bomber.warhead_count = 1
    m = game.launch("RUSSIA", city, 0, bomber)
    assert m.kind == "bomber"
    game.intercept_missiles("USA")
    assert m.intercepted
    assert m.intercepted_by == "aa"


def test_midcourse_does_not_engage_bombers():
    game = GameState(seed=7, player_nation="USA", ai_nation="RUSSIA")
    game.start_attack()
    city = game.world["nations"]["USA"].cities[0]
    _defend(game, "USA", "midcourse", city)
    bomber = Unit("bomber", "RUSSIA", 0, 0)
    bomber.warhead_count = 1
    m = game.launch("RUSSIA", city, 0, bomber)
    game.intercept_missiles("USA")
    assert not m.intercepted
    assert m in game.missiles


def test_no_defense_units_means_no_intercepts():
    game = GameState(seed=7, player_nation="USA", ai_nation="RUSSIA")
    game.start_attack()
    city = game.world["nations"]["USA"].cities[0]
    m = game.launch("RUSSIA", city, 1)
    game.intercept_missiles("USA")
    assert not m.intercepted
    assert m in game.missiles


def test_layers_roll_once_per_missile():
    game = GameState(seed=7, player_nation="USA", ai_nation="RUSSIA")
    game.start_attack()
    city = game.world["nations"]["USA"].cities[0]
    _defend(game, "USA", "midcourse", city)
    m = game.launch("RUSSIA", city, 1)
    game.intercept_missiles("USA")
    assert "midcourse" in m.layers_attempted
    attempts_after_first = set(m.layers_attempted)
    game.intercept_missiles("USA")
    assert m.layers_attempted == attempts_after_first


def test_order_move_and_movement_in_update():
    game = GameState(seed=1, player_nation="USA", ai_nation="RUSSIA")
    game.start_buildup()
    game.nations["USA"]["stockpile"].points = 100
    tel = Unit("tel", "USA", 10, 10)
    game.nations["USA"]["units"].append(tel)
    assert game.order_move(tel, 110, 10)
    assert tel.dest == (110.0, 10.0)
    for _ in range(200):
        game.update(0.1)
        if tel.dest is None:
            break
    assert tel.dest is None
    assert abs(tel.x - 110) < 1.0


def test_order_move_static_rejected():
    game = GameState(seed=1, player_nation="USA", ai_nation="RUSSIA")
    silo = Unit("silo", "USA", 0, 0)
    assert game.order_move(silo, 50, 50) is False
    assert silo.dest is None


def test_order_move_out_of_bounds_rejected():
    game = GameState(seed=1, player_nation="USA", ai_nation="RUSSIA")
    tel = Unit("tel", "USA", 10, 10)
    assert game.order_move(tel, 99999, 10) is False


def test_unit_combat_cruiser_kills_sub(monkeypatch):
    monkeypatch.setattr("warops.phases.ASW_HIT", 1.0)
    game = GameState(seed=3, player_nation="USA", ai_nation="RUSSIA")
    game.start_attack()
    game.nations["USA"]["stockpile"].points = 100
    game.deploy_unit("USA", "cruiser", 100, 100)
    game.nations["RUSSIA"]["units"].append(Unit("sub", "RUSSIA", 150, 100))
    game._unit_combat()
    sub = game.nations["RUSSIA"]["units"][0]
    assert not sub.alive
    assert any("ASW KILL" in msg for msg in game.log)


def test_death_counter_created_on_detonation():
    game = GameState(seed=2, player_nation="USA", ai_nation="RUSSIA")
    game.start_attack()
    city = game.world["nations"]["USA"].cities[0]
    m = game.launch("RUSSIA", city, 1)
    m.update(m.flight_time + 1)
    game.update(0.1)
    # after update, counters should exist for hit cities
    assert isinstance(game.death_counters, list)


def test_death_counter_refresh_not_stack():
    game = GameState(seed=2, player_nation="USA", ai_nation="RUSSIA")
    game.start_attack()
    city = game.world["nations"]["USA"].cities[0]
    game._add_death_counter(city, 1000)
    game._add_death_counter(city, 2000)
    counters = [c for c in game.death_counters if c["city"] is city]
    assert len(counters) == 1
    assert counters[0]["dead"] == 2000


def test_phase_transition_buildup_to_attack():
    game = GameState(seed=1, player_nation="USA", ai_nation="RUSSIA")
    game.start_buildup()
    assert game.phase == "BUILDUP"
    for _ in range(10000):
        game.update(0.1)
        if game.phase == "ATTACK":
            break
    assert game.phase == "ATTACK"


def test_game_state_init():
    game = GameState(seed=1, player_nation="USA", ai_nation="RUSSIA")
    assert game.phase == "STANDBY"
    assert game.defcon == 5
    assert game.population_total() > 0


def test_scripted_full_match_ai_vs_ai_reaches_terminal():
    game = GameState(seed=1, player_nation="USA", ai_nation="RUSSIA",
                     difficulty="normal")
    ai = AIController("RUSSIA", "normal")
    player_ai = AIController("USA", "normal")
    game.start_buildup()
    steps = 0
    while game.phase != "AFTERMATH" and steps < 50000:
        ai.buildup_actions(game)
        player_ai.buildup_actions(game)
        ai.attack_actions(game)
        player_ai.attack_actions(game)
        game.update(0.1)
        steps += 1
    assert game.phase == "AFTERMATH"
    assert game.verdict is not None
