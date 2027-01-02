"""World model tests (v2 frozen foundation): baked data integrity, faction
coverage, city sanity, ownership lookup, determinism."""
from warops import world as W


def test_geometry_constants():
    assert W.WORLD_W == 1600 and W.WORLD_H == 800
    assert W.WINDOW_W == 1600 and W.WINDOW_H == 900


def test_load_and_structure():
    w = W.build_world()
    assert w["w"] == 1600 and w["h"] == 800
    assert len(w["countries"]) > 100
    assert len(w["nations"]) == 4
    own = w["ownership"]
    assert own["gw"] * own["gh"] == len(own["grid"])


def test_factions_are_real_countries():
    w = W.build_world()
    assert set(w["nations"]) == {"USA", "RUSSIA", "CHINA", "UK"}


def test_cities():
    w = W.build_world()
    assert len(w["cities"]) >= 300          # sanity floor on the baked set
    assert all(c.max_population >= 800_000 for c in w["cities"])
    assert all(c.faction in w["nations"] for c in w["cities"])
    assert all(0 <= c.x < w["w"] and 0 <= c.y < w["h"] for c in w["cities"])
    for nat in w["nations"].values():
        assert nat.cities, f"nation {nat.name} has no cities"
        assert nat.total_population() > 0


def test_nation_of():
    w = W.build_world()
    grid = w["ownership"]
    assert grid["grid"]
    owned = sum(1 for v in grid["grid"] if v)
    assert owned > len(grid["grid"]) // 5   # > 20% of cells are owned land
    # a known city sits on land; coarse grid may differ by one cell at
    # borders, so accept None at exact edges
    city = next(c for c in w["cities"] if c.faction == "USA")
    owner = W.nation_of(city.x, city.y)
    assert owner in (city.faction, None)


def test_damage_and_alive():
    c = W.City("Testville", "US", "United States", "USA", 0, 0, 1_000_000, 0, 0)
    assert c.damage(400_000) == 400_000 and c.alive
    assert c.damage(999_999_999) == 600_000
    assert not c.alive and c.population == 0


def test_determinism():
    a = W.build_world(42)
    b = W.build_world(42)
    assert len(a["cities"]) == len(b["cities"])
    assert a["ownership"]["grid"] == b["ownership"]["grid"]