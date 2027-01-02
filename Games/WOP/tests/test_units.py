"""Stockpile math, tech costs, roster, dest/movement."""
from warops.units import TechTree, Stockpile, Unit, STATIC_KINDS, MOBILE_KINDS, STRIKE_KINDS, MISSILE_KIND
from warops.config import TECH_COSTS, UNIT_COSTS, MOVE_SPEED


def test_stockpile_spend():
    s = Stockpile(100)
    assert s.spend(30)
    assert s.points == 70
    assert not s.spend(100)
    assert s.points == 70


def test_tech_costs_and_levels():
    t = TechTree()
    for tier in (1, 2, 3):
        c = t.cost("delivery")
        assert c == TECH_COSTS[tier]
        assert t.buy("delivery", 100)
    assert t.levels["delivery"] == 3
    assert t.cost("delivery") is None


def test_unit_cost():
    assert Unit("silo", "USA", 0, 0).cost() == UNIT_COSTS["silo"]


def test_tech_bonus_scaling():
    t = TechTree()
    t.buy("defense", 100)
    assert t.aa_hit_bonus() == 0.1
    assert t.radar_range_bonus() == 5
    assert t.abm_bonus() == 0.05


def test_roster_kinds():
    assert STATIC_KINDS == {"silo", "silo_field", "aa", "radar", "midcourse", "abm"}
    assert MOBILE_KINDS == {"tel", "sub", "bomber", "cruiser", "carrier", "fighter"}
    assert STRIKE_KINDS == {"silo", "silo_field", "tel", "sub", "bomber"}
    for kind in STATIC_KINDS | MOBILE_KINDS:
        assert kind in UNIT_COSTS


def test_unit_dest_defaults_none():
    u = Unit("tel", "USA", 10, 10)
    assert u.dest is None
    assert u.alive
    assert not u.is_static()


def test_unit_warheads_and_missile_kind():
    assert Unit("silo", "USA", 0, 0).warhead_count == 8
    assert Unit("silo_field", "USA", 0, 0).warhead_count == 16
    assert Unit("tel", "USA", 0, 0).warhead_count == 4
    assert Unit("sub", "USA", 0, 0).warhead_count == 5
    assert Unit("bomber", "USA", 0, 0).warhead_count == 1
    assert MISSILE_KIND["silo"] == "icbm"
    assert MISSILE_KIND["silo_field"] == "icbm"
    assert MISSILE_KIND["tel"] == "icbm"
    assert MISSILE_KIND["sub"] == "slbm"
    assert MISSILE_KIND["bomber"] == "bomber"


def test_move_speed_covers_mobile_kinds():
    for kind in MOBILE_KINDS:
        assert kind in MOVE_SPEED
