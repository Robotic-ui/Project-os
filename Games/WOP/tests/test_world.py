"""Map determinism, territory/city integrity."""
from warops.world import build_world, nation_of, build_map
from warops.config import MAP_W, MAP_H, NATIONS


def test_map_determinism():
    w1 = build_world(seed=42)
    w2 = build_world(seed=42)
    assert w1["grid"] == w2["grid"]
    for name in NATIONS:
        assert w1["nations"][name].cities[0].population == w2["nations"][name].cities[0].population


def test_map_dimensions():
    grid = build_map()
    assert len(grid) == MAP_H
    assert all(len(row) == MAP_W for row in grid)


def test_territory_integrity():
    w = build_world(seed=7)
    for name in NATIONS:
        nat = w["nations"][name]
        assert len(nat.cities) == 3
        for city in nat.cities:
            assert city.nation == name
            assert nation_of(city.x, city.y) == name
            assert w["grid"][city.y][city.x] in (".", "^")
            assert city.population > 0


def test_total_population_positive():
    w = build_world(seed=1)
    total = sum(n.total_population() for n in w["nations"].values())
    assert total > 0
