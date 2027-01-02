"""WOP world model (v2 frozen foundation).

Real-Earth map: equirectangular projection, WORLD_W x WORLD_H world units.
The whole world fits the window (fixed camera — no pan/scroll). Country
outlines, faction ownership and cities (population > 800k) are baked offline
by tools/build_world_data.py (Natural Earth 110m + GeoNames cities5000) into
data/world.json + data/cities.json.

This module only LOADS that data; it never downloads or regenerates anything
at runtime, and stays pygame-free so the pytest suite and the future native
port run headless.
"""
from __future__ import annotations

import json
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_HERE, "data")

# --- Window geometry (FROZEN — config.py imports these; never redefine) ---
WORLD_W = 1600            # map width  in world units == 360 deg longitude
WORLD_H = 800             # map height in world units == 180 deg latitude
HUD_H = 100               # HUD strip below the map
WINDOW_W = WORLD_W        # 1600
WINDOW_H = WORLD_H + HUD_H  # 900

OWN_CELL = 10             # world units per ownership-grid cell (frozen)

_DATA_CACHE: dict = {}


def load_data():
    """Load + cache the baked world/city data (read-only, deterministic)."""
    if not _DATA_CACHE:
        with open(os.path.join(_DATA, "world.json"), encoding="utf-8") as fh:
            world = json.load(fh)
        with open(os.path.join(_DATA, "cities.json"), encoding="utf-8") as fh:
            cities = json.load(fh)
        _DATA_CACHE["world"] = world
        _DATA_CACHE["cities"] = cities
    return _DATA_CACHE["world"], _DATA_CACHE["cities"]


class City:
    """One real-world city (pop > 800k): strike target + info popup."""
    __slots__ = ("name", "iso2", "country", "faction", "lat", "lon",
                 "max_population", "population", "x", "y", "capital", "alive")

    def __init__(self, name, iso2, country, faction, lat, lon,
                 population, x, y, capital=False):
        self.name = name
        self.iso2 = iso2
        self.country = country          # resolved country name (or iso2)
        self.faction = faction
        self.lat = lat
        self.lon = lon
        self.max_population = population
        self.population = population
        self.x = float(x)
        self.y = float(y)
        self.capital = capital
        self.alive = True

    def damage(self, loss):
        """Apply population loss; returns casualties actually inflicted."""
        loss = int(min(loss, self.population))
        self.population -= loss
        if self.population <= 0:
            self.alive = False
        return loss

    def __repr__(self):
        return f"City({self.name!r}, pop={self.population:,}, faction={self.faction!r})"


class Nation:
    """A playable faction (real country name) owning a bloc of countries."""
    __slots__ = ("name", "cities")

    def __init__(self, name, cities=None):
        self.name = name
        self.cities = list(cities or [])

    def total_population(self):
        return sum(c.population for c in self.cities)

    def __repr__(self):
        return f"Nation({self.name!r}, cities={len(self.cities)})"


def nation_of(x, y):
    """Faction owning the map cell at (x, y) in world units, or None.

    Coarse ownership lookup (OWN_CELL world units per cell) rasterized from
    the baked polygons — used for placement legality and AI tile scanning.
    Rendering uses the exact polygons instead.
    """
    world, _ = load_data()
    own = world["meta"]["ownership"]
    gx = int(x // own["cell"])
    gy = int(y // own["cell"])
    if gx < 0 or gy < 0 or gx >= own["gw"] or gy >= own["gh"]:
        return None
    val = own["grid"][gy * own["gw"] + gx]
    return world["meta"]["nations"][val - 1] if val else None


def build_world(seed=1):
    """Build the v2 world: baked countries, ownership grid, live City
    objects grouped into Nation objects.

    The baked data is seed-independent; `seed` is accepted for API
    compatibility with v1 callers and future procedural decoration.
    """
    world, cities_doc = load_data()
    meta = world["meta"]
    countries = world["countries"]
    country_names = {c["iso2"]: c["name"] for c in countries
                     if c["iso2"] and c["iso2"] != "-99"}
    nations = {name: Nation(name) for name in meta["nations"]}
    cities = []
    for cd in cities_doc["cities"]:
        city = City(cd["name"], cd["iso2"],
                    country_names.get(cd["iso2"], cd["iso2"]),
                    cd["faction"], cd["lat"], cd["lon"],
                    cd["population"], cd["x"], cd["y"],
                    capital=cd.get("capital", False))
        cities.append(city)
        if city.faction in nations:
            nations[city.faction].cities.append(city)
    return {
        "w": meta["w"],
        "h": meta["h"],
        "seed": seed,
        "countries": countries,
        "nations": nations,
        "ownership": meta["ownership"],
        "cities": cities,
    }