"""Stockpile math and tech costs."""
from warops.units import TechTree, Stockpile, Unit
from warops.config import TECH_COSTS, UNIT_COSTS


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
    assert Unit("silo", "AZURE", 0, 0).cost() == UNIT_COSTS["silo"]


def test_tech_bonus_scaling():
    t = TechTree()
    t.buy("defense", 100)
    assert t.aa_hit_bonus() == 0.1
    assert t.radar_range_bonus() == 5
