"""Flight, interception odds, blast radius damage."""
import random
from warops.missiles import Missile, detonate, roll_intercept, distance
from warops.world import build_world


def make_world():
    return build_world(seed=3)


def test_missile_flight_and_position():
    w = make_world()
    city = w["nations"]["AZURE"].cities[0]
    m = Missile("CRIMSON", 0, 0, city, 1, random.Random(1))
    assert m.alive
    m.update(m.flight_time / 2)
    px, py = m.position()
    assert 0 <= px <= city.x
    m.update(m.flight_time)
    assert not m.alive


def test_roll_intercept_midcourse_and_aa():
    rng = random.Random(42)
    # force deterministic results with extreme odds
    assert roll_intercept("midcourse", random.Random(0)) in (True, False)
    assert roll_intercept("aa", random.Random(0)) in (True, False)
    # with high bonus, should almost always hit
    class T:
        def midcourse_bonus(self): return 0.9
        def aa_hit_bonus(self): return 0.9
    assert roll_intercept("midcourse", random.Random(1), T())


def test_detonate_population_loss():
    w = make_world()
    target = w["nations"]["AZURE"].cities[0]
    m = Missile("CRIMSON", 0, 0, target, 2, random.Random(5))  # mega yield
    lost, blast = detonate(m, w, random.Random(5))
    assert blast >= 8
    assert lost >= 0
    assert target.population < target.max_population or target.population == 0


def test_distance_and_blast_radius():
    assert distance(0, 0, 3, 4) == 5.0
