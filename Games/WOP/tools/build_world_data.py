#!/usr/bin/env python3
"""Bake WOP v2 world data: real country outlines + faction ownership + cities.

Sources (downloaded once, cached under the given --src dir):
  - Natural Earth 110m admin-0 countries GeoJSON (public domain)
  - GeoNames cities5000 (CC BY 4.0)

Outputs (committed; loaded by warops/world.py — the runtime NEVER regenerates):
  - Games/WOP/warops/data/world.json
  - Games/WOP/warops/data/cities.json

The map is an equirectangular projection: WORLD_W x WORLD_H world units
(360 deg -> 1600, 180 deg -> 800). The whole world fits the window; the
camera is fixed (no pan/scroll).

Usage:
  python tools/build_world_data.py --src <dir-containing-sources>

Re-running is deterministic. Faction blocs are the FACTIONS/BLOCS tables
below — edit them and re-run to change territory assignments.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import urllib.request
import zipfile

WORLD_W = 1600   # equirectangular: 360 deg -> 1600 world units
WORLD_H = 800    # 180 deg -> 800 world units
OWN_GW = 160     # ownership grid width  (cell = 10 world units)
OWN_GH = 80      # ownership grid height (cell = 10 world units)
CITY_MIN_POP = 800_000

NE_GEOJSON_URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
                  "master/geojson/ne_110m_admin_0_countries.geojson")
GEONAMES_URL = "https://download.geonames.org/export/dump/cities5000.zip"

# Playable factions — real country names (v2). Order matters: index = grid value - 1.
FACTIONS = ["USA", "RUSSIA", "CHINA", "UK"]

# Cold-War-era bloc mapping (ISO 3166-1 alpha-2). Tunable: edit and re-run.
# Every country belongs to exactly one bloc; unmapped countries (Antarctica,
# disputed "-99" codes) get faction=None and render as neutral terrain.
BLOCS = {
    "USA": set("""US CA MX GT BZ SV HN NI CR PA CU JM HT DO PR TT BS BB LC VC GD AG DM KN MS AI
        CO VE BR AR CL PE EC BO PY UY GY SR GL JP KR PH TH SG ID MY BN TL AU NZ FJ PG SB VU TO WS
        KI TV FM MH PW NR IL SA KW QA BH OM AE""".split()),
    "RUSSIA": set("""RU BY UA MD KZ UZ TM TJ KG AM AZ GE PL CZ SK HU RO BG LT LV EE MN AF SY IQ
        LY ET AO MZ RS HR BA SI MK ME XK""".split()),
    "CHINA": set("CN KP VN LA KH MM AL TW CN-TW".split()),
    "UK": set("""GB IE FR DE IT ES PT NL BE LU CH AT DK NO SE FI IS GR CY MT TR IN PK BD LK NP BT
        MV EG JO LB IR YE SD DZ TN MA EH PS FK MR GQ NC SS CM GA CG CD CF TD NE NG GH CI LR SL GN
        BJ TG SN GM GW ML BF BI RW MW TZ KE UG ZM ZW ZA NA BW LS SZ MG MU SC KM DJ ER SO""".split()),
}

CITY_FC = {"PPLC", "PPLA", "PPLA1", "PPLA2", "PPLA3", "PPLA4", "PPLA5", "PPL"}


def ensure_sources(src: str) -> tuple[str, str]:
    os.makedirs(src, exist_ok=True)
    gj = os.path.join(src, "ne_110m_admin_0_countries.geojson")
    zc = os.path.join(src, "cities5000.zip")
    if not os.path.exists(gj):
        print(f"downloading {NE_GEOJSON_URL}")
        urllib.request.urlretrieve(NE_GEOJSON_URL, gj)
    if not os.path.exists(zc):
        print(f"downloading {GEONAMES_URL}")
        urllib.request.urlretrieve(GEONAMES_URL, zc)
    return gj, zc


def project(lon: float, lat: float) -> tuple[int, int]:
    x = (lon + 180.0) / 360.0 * WORLD_W
    y = (90.0 - lat) / 180.0 * WORLD_H
    return int(round(x)), int(round(y))


def faction_of_iso(iso2: str):
    if not iso2 or iso2 == "-99":
        return None
    for fac, members in BLOCS.items():
        if iso2 in members:
            return fac
    return None


def load_countries(path: str):
    with open(path, encoding="utf-8") as fh:
        gj = json.load(fh)
    out = []
    unknown = []
    lon_min = lon_max = None
    for ft in gj["features"]:
        props = ft.get("properties") or {}
        geom = ft.get("geometry")
        if not geom:
            continue
        iso2 = (props.get("ISO_A2") or "").strip()
        if iso2 in ("-99", None, ""):
            iso2 = ""
        iso3 = (props.get("ISO_A3") or "").strip()
        name = props.get("NAME") or props.get("ADMIN") or iso3 or "?"
        if geom["type"] == "Polygon":
            polys = [geom["coordinates"]]
        elif geom["type"] == "MultiPolygon":
            polys = list(geom["coordinates"])
        else:
            continue
        # normalize to: polys = [ polygon = [ ring = [[lon,lat],...], ... ], ... ]
        quantized = []
        for poly in polys:
            rings = []
            for ring in poly:
                pts = []
                for lon, lat in ring:
                    if lon_min is None or lon < lon_min:
                        lon_min = lon
                    if lon_max is None or lon > lon_max:
                        lon_max = lon
                    pts.append(project(lon, lat))
                # dedupe consecutive identical points
                deduped = []
                for p in pts:
                    if not deduped or p != deduped[-1]:
                        deduped.append(p)
                if len(deduped) >= 3:
                    rings.append(deduped)
            if rings:
                quantized.append(rings)
        if not quantized:
            continue
        fac = faction_of_iso(iso2)
        if fac is None and iso2:
            unknown.append((iso2, iso3, name))
        out.append({"iso2": iso2, "iso3": iso3, "name": name,
                    "faction": fac, "polys": quantized})
    return out, unknown, (lon_min, lon_max)


def ring_bbox_area(poly):
    xs = [p[0] for p in poly[0]]
    ys = [p[1] for p in poly[0]]
    return (max(xs) - min(xs)) * (max(ys) - min(ys))


def rasterize_ownership(countries):
    """Paint faction blocs onto an OWN_GW x OWN_GH grid via PIL.

    Countries are drawn largest-first so enclaves (Lesotho in South Africa,
    San Marino in Italy) overwrite the country that surrounds them.
    """
    from PIL import Image, ImageDraw
    img = Image.new("L", (OWN_GW, OWN_GH), 0)
    draw = ImageDraw.Draw(img)
    fac_idx = {fac: i + 1 for i, fac in enumerate(FACTIONS)}
    sx = OWN_GW / WORLD_W
    sy = OWN_GH / WORLD_H

    def total_area(c):
        return sum(ring_bbox_area(p) for p in c["polys"])

    for country in sorted(countries, key=total_area, reverse=True):
        fac = country["faction"]
        if fac not in fac_idx:
            continue
        val = fac_idx[fac]
        for poly in country["polys"]:
            outer = poly[0]
            pts = [(x * sx, y * sy) for x, y in outer]
            if len(pts) >= 3:
                draw.polygon(pts, fill=val)
    return list(img.tobytes())


def load_cities(zpath: str):
    zf = zipfile.ZipFile(zpath)
    inner = next(n for n in zf.namelist() if n.endswith(".txt"))
    best: dict[tuple[str, str], dict] = {}
    skipped = 0
    with zf.open(inner) as fh:
        for raw in fh:
            line = raw.decode("utf-8", errors="replace").rstrip("\n")
            if not line:
                continue
            f = line.split("\t")
            if len(f) < 19 or f[6] != "P" or f[7] not in CITY_FC:
                continue
            try:
                pop = int(f[14])
            except ValueError:
                continue
            if pop < CITY_MIN_POP:
                continue
            iso2 = f[8].upper()
            if faction_of_iso(iso2) is None:
                skipped += 1
                continue
            key = (f[2].lower(), iso2)
            rec = {
                "name": f[1] if f[1].isascii() else f[2],
                "iso2": iso2,
                "lat": round(float(f[4]), 4),
                "lon": round(float(f[5]), 4),
                "population": pop,
                "capital": f[7] == "PPLC",
            }
            cur = best.get(key)
            if (cur is None or pop > cur["population"]
                    or (pop == cur["population"] and rec["capital"] and not cur["capital"])):
                best[key] = rec
    cities = []
    for rec in best.values():
        x, y = project(rec["lon"], rec["lat"])
        rec["x"] = x
        rec["y"] = y
        rec["faction"] = faction_of_iso(rec["iso2"])
        cities.append(rec)
    cities.sort(key=lambda c: -c["population"])
    return cities, skipped


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", default=os.path.join(tempfile.gettempdir(), "wop_geo"),
                    help="directory containing the downloaded source files")
    args = ap.parse_args()

    gj_path, zip_path = ensure_sources(args.src)
    countries, unknown, lon_range = load_countries(gj_path)
    cities, skipped = load_cities(zip_path)
    grid = rasterize_ownership(countries)

    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "warops", "data")
    os.makedirs(out_dir, exist_ok=True)

    world = {
        "meta": {
            "w": WORLD_W,
            "h": WORLD_H,
            "projection": "equirectangular",
            "lon_min": -180, "lon_max": 180, "lat_top": 90, "lat_bottom": -90,
            "ownership": {"gw": OWN_GW, "gh": OWN_GH,
                          "cell": WORLD_W // OWN_GW, "grid": grid},
            "nations": FACTIONS,
            "generated_by": "tools/build_world_data.py",
            "sources": {"countries": "Natural Earth 110m admin-0 (public domain)",
                        "cities": "GeoNames cities5000 (CC BY 4.0)"},
        },
        "countries": [
            {"iso2": c["iso2"], "iso3": c["iso3"], "name": c["name"],
             "faction": c["faction"],
             "polys": [[[v for pt in ring for v in pt] for ring in poly]
                       for poly in c["polys"]]}
            for c in countries
        ],
    }
    with open(os.path.join(out_dir, "world.json"), "w", encoding="utf-8") as fh:
        json.dump(world, fh, ensure_ascii=False, separators=(",", ":"))

    cities_doc = {
        "count": len(cities),
        "min_population": CITY_MIN_POP,
        "source": "GeoNames cities5000 (CC BY 4.0)",
        "cities": cities,
    }
    with open(os.path.join(out_dir, "cities.json"), "w", encoding="utf-8") as fh:
        json.dump(cities_doc, fh, ensure_ascii=False, separators=(",", ":"))

    # --- report ---
    fac_count = {}
    fac_cities = {}
    fac_pop = {}
    for c in countries:
        fac_count[c["faction"] or "NEUTRAL"] = fac_count.get(c["faction"] or "NEUTRAL", 0) + 1
    for c in cities:
        fac_cities[c["faction"]] = fac_cities.get(c["faction"], 0) + 1
        fac_pop[c["faction"]] = fac_pop.get(c["faction"], 0) + c["population"]
    owned = sum(1 for v in grid if v)
    print(f"countries: {len(countries)}  cities(>={CITY_MIN_POP:,}): {len(cities)}  "
          f"city rows skipped (no bloc): {skipped}")
    print(f"lon range in data: {lon_range[0]:.2f} .. {lon_range[1]:.2f}")
    print(f"ownership grid: {OWN_GW}x{OWN_GH} owned cells: {owned}/{len(grid)} "
          f"({100.0 * owned / len(grid):.1f}%)")
    for fac in FACTIONS:
        print(f"  {fac:8s} countries={fac_count.get(fac, 0):3d} "
              f"cities={fac_cities.get(fac, 0):3d} city-pop={fac_pop.get(fac, 0):,}")
    if fac_count.get("NEUTRAL"):
        print(f"  NEUTRAL  countries={fac_count['NEUTRAL']}")
    if unknown:
        print("unmapped ISO codes:", unknown)
    wj = os.path.getsize(os.path.join(out_dir, "world.json"))
    cj = os.path.getsize(os.path.join(out_dir, "cities.json"))
    print(f"wrote world.json ({wj:,} bytes) + cities.json ({cj:,} bytes) -> {out_dir}")


if __name__ == "__main__":
    sys.exit(main())