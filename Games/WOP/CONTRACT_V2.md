# WOP v2 Build Contract — FROZEN INTERFACE SPEC

This contract pins the shared interfaces for the v2 rebuild. Two workers build
in parallel against it. **If the user's original spec (see §1) and this
contract conflict, the user's spec wins — report the conflict in your worklog.**
Do not edit any file outside your ownership list (§10). Do not run git.

## 1. The ask (Administrator's spec, condensed)

Rebuild WOP (pygame thermonuclear-war sim) to look and feel like WarGames'
WOPN and DEFCON: real country faction names, real continent outlines drawn as
vector art (no ASCII map, no ASCII unit glyphs — start/end screens may stay
text-styled), every unit movable except static installations, an expanded
nuclear-only unit roster (NO conventional units — no infantry/tanks), all
real cities with population > 800,000, a flashing "dead counter" above a city
for ~30 s after it is hit, a left-click city popup with population facts, and
a counter for every unit (ABM sites shoot down ICBMs, cruisers counter subs,
AA shoots down bombers and carrier-deployed fighters, etc.).

**Camera decision (Administrator, 2027-01-02):** the camera is FIXED. The
whole world fits the window — no pan, no scroll. (Zoom stays a future option.)

## 2. World geometry (FROZEN)

- Map: 1600 x 800 world units, equirectangular (360 deg lon -> 1600, 180 deg lat -> 800).
- Window: 1600 x 900 = map (1600x800) + HUD strip (100 px) below it.
- **1 world unit == 1 screen pixel.** Mouse coords map 1:1 into world coords.
- Constants live in `warops/world.py` (FROZEN): `WORLD_W`, `WORLD_H`, `HUD_H`,
  `WINDOW_W`, `WINDOW_H`, `OWN_CELL`. `config.py` must IMPORT them, not redefine.
- Fixed camera: render draws the whole map each frame. No camera/viewport state.

## 3. Frozen foundation (DO NOT EDIT — orchestrator-owned)

- `warops/world.py` — data loader + `City`, `Nation`, `nation_of`, `build_world`.
- `warops/data/world.json`, `warops/data/cities.json` — baked by
  `tools/build_world_data.py` (Natural Earth 110m + GeoNames cities5000).
  If you believe the data is wrong, REPORT it in your worklog — never regenerate.
- `tests/test_world.py`, `tests/conftest.py`.

### world.py API (frozen signatures)

```
build_world(seed=1) -> dict:
    {"w": 1600, "h": 800, "seed": int,
     "countries": [ {"iso2","iso3","name","faction": str|None,
                     "polys": [ polygon = [ ring = [x0,y0,x1,y1,...(flat ints)] ] ] } ],
     "nations": {name: Nation}, "ownership": {...}, "cities": [City]}
    Nation: .name, .cities (list[City]), .total_population()
    ownership: {"gw":160,"gh":80,"cell":10,"grid":[flat ints row-major;
                0=ocean/neutral, 1=USA, 2=RUSSIA, 3=CHINA, 4=UK]}
City: .name .iso2 .country .faction .lat .lon .max_population .population
      .x .y (float, world units) .capital (bool) .alive
      .damage(loss:int) -> int (casualties actually inflicted)
nation_of(x, y) -> faction name | None   (world units; ownership-grid lookup)
```

`cities.json` is sorted by population descending → world rank = index + 1.
704 cities, all >= 800,000 pop. factions: USA (185 cities), RUSSIA (60),
CHINA (241), UK (218). 177 countries; faction=None only for Antarctica /
Fr. S. Antarctic Lands (neutral grey terrain).

## 4. Factions (v2)

`NATIONS = ["USA", "RUSSIA", "CHINA", "UK"]` — order frozen (menu order,
grid value - 1 = faction index). Match model: **1v1** (player nation vs AI
nation, WarGames WOPN style). The other two factions are background
superpowers: cities exist on the map, but no AI controls them and (v2) no
AI targets them. Player may launch at ANY faction's cities.
`NATION_COLORS` (tunable): USA `(80,160,255)`, RUSSIA `(255,60,60)`,
CHINA `(255,176,0)`, UK `(60,220,90)`.

## 5. Unit roster v2 (12 kinds — costs/stat starting values, tunable via playtest)

| kind        | static? | cost | warheads | notes                                            |
|-------------|---------|------|----------|--------------------------------------------------|
| silo        | static  | 20   | 8        | ICBM launcher (v1)                               |
| silo_field  | static  | 32   | 16       | NEW cluster silo complex; missile kind icbm      |
| tel         | MOBILE  | 26   | 4        | NEW truck-mounted mobile ICBM launcher; kind icbm|
| sub         | MOBILE  | 15   | 5        | SSBN (v1, now movable); missile kind slbm        |
| bomber      | MOBILE  | 25   | 1        | (v1); missile kind bomber                        |
| cruiser     | MOBILE  | 12   | —        | NEW ASW warship: kills enemy subs in ASW_RANGE   |
| carrier     | MOBILE  | 18   | —        | NEW air base: replenishes fighters (v2: no direct counter — flag as option) |
| fighter     | MOBILE  | 14   | —        | NEW air unit: kills enemy bombers in FIGHTER_RANGE |
| aa          | static  | 10   | —        | (v1) point defense                              |
| radar       | static  | 8    | —        | (v1) detection only                              |
| midcourse   | static  | 12   | —        | (v1) midcourse intercept                         |
| abm         | static  | 16   | —        | NEW terminal-phase intercept vs icbm/slbm        |

- STATIC_KINDS = {silo, silo_field, aa, radar, midcourse, abm}; everything else mobile.
- Strike platforms (launch + `_strike_capacity`): silo, silo_field, tel (icbm),
  sub (slbm), bomber (bomber missile).
- `Unit(kind, nation, x, y)` — x/y are FLOAT world coords. New attr: `.dest`
  (tuple (x,y) or None). Keep `.alive`, `.warhead_count`, `.kind`, `.nation`.
- MOVE_SPEED (world units/sec, tunable): tel 6, sub 5, cruiser 7, carrier 6,
  bomber 14, fighter 18. v2: no terrain restriction on movement (flag as option).

## 6. Combat / counter matrix (v2 scope)

Missile intercept layers (keep v1 `layers_attempted` once-per-missile-per-layer
rule; each layer rolls at most once per missile):
1. **radar** — detection/warning only (unchanged).
2. **midcourse** — one roll vs icbm/slbm within MIDCOURSE_RANGE (0.45 + tech).
3. **abm** (NEW) — one roll vs icbm/slbm with `progress() >= 0.75` within
   ABM_RANGE; chance ABM_INTERCEPT = 0.55 (+tech defense bonus if wired).
4. **aa** — one roll vs bomber-kind missiles AND icbm/slbm reentry
   (progress >= 0.7) within AA_RANGE (0.60 + tech, unchanged).

Unit-vs-unit combat (NEW; runs in `GameState.update` during ATTACK, each
defender unit may engage at most once per UNIT_COOLDOWN = 3 s, track per-unit
last-fire time):
- **cruiser** -> enemy **sub** within ASW_RANGE: ASW_HIT 0.35 -> sub.alive=False.
- **fighter** -> enemy **bomber** within FIGHTER_RANGE: FIGHTER_HIT 0.50 -> bomber dies.
- **aa** -> enemy **bomber or fighter** (air units) within AA_RANGE: AA_HIT 0.60 -> dies.
- **carrier** -> replenishment: every CARRIER_REPLENISH = 45 s, if the nation
  has < 2 alive fighters per alive carrier, spawn one fighter at the carrier's
  position (cost-free). Cap enforced by that rule.
- Log every kill ("ASW KILL: RUSSIA sub sunk" style). Death of a unit removes
  it from strike capacity (its missiles in flight are unaffected).

## 7. Death counters (NEW)

- `GameState.death_counters`: list of `{"city": City, "dead": int, "until": float}`.
- On city detonation: for every city that took losses > 0 (target + blast
  radius), spawn/refresh one counter per city: `dead` = losses, `until = game.time + DEATH_TTL` (30.0 s).
  One ACTIVE counter per city — a new hit refreshes it (does not stack).
- Expired counters are dropped in `update`.
- Render: flashing "DEAD: N" (thousands-separated) anchored above the city,
  fixed world position (camera is fixed — nothing to track). Blink ~2 Hz,
  fade out during the last 5 s.

## 8. Config constants (W1 defines in config.py; W2 reads — names frozen)

Import from `.world`: WORLD_W, WORLD_H, HUD_H, WINDOW_W, WINDOW_H. DELETE
MAP_W/MAP_H/TILE_SIZE. Keep BLACK, GREEN, AMBER, RED, DIM_GREEN, WHITE.
NATIONS, NATION_COLORS (§4). START_POINTS=100. UNIT_COSTS (§5). TECH_COSTS
{1:10,2:15,3:20}. BUILDUP_SECONDS=300, ATTACK_MAX_SECONDS=600, DEFCON_START=5,
DEFCON_END=2. YIELDS: keep 3 tiers (tactical/strategic/mega) with
blast/flight/pop_loss (tune blast/flight for world-unit scale). Keep
MIDCOURSE_INTERCEPT=0.45, AA_HIT=0.60, AI_DIFFICULTIES. Ranges (world units,
tunable): RADAR_RANGE=260, MIDCOURSE_RANGE=200, AA_RANGE=120, ABM_RANGE=90,
ASW_RANGE=100, FIGHTER_RANGE=160. NEW: DEATH_TTL=30.0, ABM_INTERCEPT=0.55,
ASW_HIT=0.35, FIGHTER_HIT=0.50, UNIT_COOLDOWN=3.0, CARRIER_REPLENISH=45.0,
MOVE_SPEED dict (§5).

## 9. Cross-worker API contract (frozen names — code against these)

### GameState (W1)
```
GameState(seed=1, seed_player=1, seed_ai=1, player_nation="USA",
          ai_nation="RUSSIA", difficulty="normal", seed_rng=None)
attrs: world, nations{ name: {"units":[Unit], "tech":TechTree, "stockpile":Stockpile} },
       player_nation, ai_nation, difficulty, phase, defcon, buildup_timer,
       attack_timer, time, missiles, log, verdict,
       explosions [{"x","y","age","blast","intercepted"}], radar_flash,
       death_counters (NEW §7)
methods: update(dt) -> phase   (incl. movement + unit combat + counter expiry)
         start_buildup() / start_attack() / start_aftermath()
         launch(nation, target_city, yield_tier=None, unit=None) -> Missile|None
         deploy_unit(nation, kind, x, y) -> Unit|None
         buy_tech(nation, track) -> bool
         order_move(unit, x, y) -> bool   (NEW: mobile kinds only, in-bounds;
             sets unit.dest; static kinds -> False)
         total_population(nation) / population_total() / world_nation_at(x,y)
         log_msg(msg)
```
Movement: in `update`, any alive mobile unit with `.dest` moves toward it at
MOVE_SPEED[kind]; arrives within 1 unit -> dest=None. Missiles/explosions/
phases/verdict logic: keep v1 semantics (verdict thresholds 0.35/0.7
unchanged; MAD check; ATTACK_MAX_SECONDS).

### Missile (W1)
```
Missile(nation, sx, sy, target, yield_tier, rng=None, kind="icbm")
attrs: nation, sx, sy, target, yield_def, kind, intercepted, intercepted_by,
       detected, layers_attempted (set), alive, flight_time
progress() / position() -> (x,y) / update(dt) -> bool(alive)
module: distance(ax,ay,bx,by); roll_intercept(kind, rng, tech=None) -> bool
        detonate(missile, world, rng) -> list[(city, losses)]   (v2: returns
        per-city casualty list; phases.py turns it into death counters)
```

### AIController (W1)
```
AIController(nation_name, difficulty="normal", doctrine=None)
buildup_actions(game) -> list[str]
attack_actions(game) -> list[str]
```
v2 changes: doctrines include new kinds (e.g. aggressive adds tel/abm/cruiser;
turtle keeps aa/radar/midcourse/sub/cruiser; balanced mixes). `_find_tile`
scans the OWNERSHIP GRID (160x80 cells, cell=10 world units) for free cells
owned by the faction — NOT the old land-tile scan. Performance rule: cache
free-owned-cell lists per nation (invalidate on deploy); defense units placed
near the faction's highest-population cities (limit to top 10 cities).
`attack_actions` targets ONLY the direct opponent's cities: opponent =
`game.player_nation if self.nation == game.ai_nation else game.ai_nation`.
Keep launch cooldowns + difficulty reaction scaling.

### Render (W2)
```
render(screen, game, font, small_font)      # full frame: map + dynamic layers + HUD
render_standby(screen, menu, font, small_font, time_sec=0.0)
```
- Pre-render the static map ONCE (offscreen pygame Surface: ocean, country
  polygons filled by faction dim + brighter outlines, neutral countries grey,
  city dots sized by population tier, capitals ringed) and blit per frame.
  177 countries/frame must not be re-pathed at 60 fps.
- Dynamic per frame: units (vector line-art sprites per kind, faction color,
  selection highlight), missiles (trail + head), explosions (expanding rings),
  radar flash, death counters (§7), scanlines, HUD.
- HUD (bottom 100 px): DEFCON, phase, timers, per-faction population bars,
  stockpile points, recent log, unit legend, verdict band in AFTERMATH.
- Sprites: code-drawn vector silhouettes (pygame.draw lines/polygons/circles),
  DEFCON/WarGames line-art style. NO external assets, NO ASCII glyphs for
  units/terrain. Start (STANDBY) + end (verdict) screens may stay text-styled.
- STANDBY menu panel: real faction names, per-stage cursor (keep v1 layout).

### UI (W2)
```
UI(); ui.handle_event(event, game=None) -> bool(quit)
ui.draw(screen, game, font, small_font)     # overlays: city popup, deploy menu, help
attrs: paused, speed, menu (MenuModel), show_help,
       popup_city (City|None), selected_unit (Unit|None), deploy_at (tuple|None)
```
Mouse (left button; map coords = mouse coords, valid when y < WORLD_H):
- Click a CITY (radius ~10 units) -> popup_city = city (facts panel §11) —
  UNLESS a strike unit is selected and the city belongs to the direct
  opponent -> launch(unit, city) instead.
- Click one of YOUR mobile units (radius ~12) -> select it (highlight).
- Click empty ground with a mobile unit selected -> game.order_move(unit, x, y).
- BUILDUP only: click owned territory with nothing selected -> deploy_at =
  (x,y) and open deploy menu (all 12 kinds + costs; click an entry ->
  game.deploy_unit; close on success/ESC/right-click).
- Right-click / ESC: close popup/deploy menu, clear selection.
Keyboard: keep v1 controls (pause, speed, help H, quit) — see current ui.py.

### Menu (W2)
```
MenuModel(nations=None, difficulties=None)  # defaults from config.NATIONS
.nation .difficulty .handle_key(key) -> bool(started/quit) .cursor_text()
```
Keep v1 two-stage selection + key handling semantics (tests/test_menu.py
defines them — update nation-name expectations only).

### main.py (W2)
Keep: `--smoke [--frames N]` (exit 0, dummy driver), crash-traceback guard,
STANDBY loop, AI nation = next in NATIONS after player. Defaults:
player_nation="USA", ai_nation="RUSSIA". Keep ui.menu / ui.paused / ui.speed API.

## 10. Ownership map (exclusive — do not touch others' files)

- **W1 sim-core**: `warops/config.py`, `warops/units.py`, `warops/missiles.py`,
  `warops/phases.py`, `warops/ai.py`, `tests/test_units.py`,
  `tests/test_missiles.py`, `tests/test_phases.py`, `tests/test_ai.py`,
  `tools/playtest.py`.
- **W2 render-ui**: `warops/render.py`, `warops/ui.py`, `warops/menu.py`,
  `main.py`, `tests/test_menu.py`, `tools/visual_playtest.py`.
- **Frozen (nobody)**: `warops/world.py`, `warops/data/*`,
  `tools/build_world_data.py`, `tests/test_world.py`, `tests/conftest.py`,
  `DESIGN.md`, `ARCHITECTURE.md`, `PROGRESS.md` (orchestrator updates docs).
- The tree is MID-MIGRATION: old render/ui/main are broken against the new
  world until W2 lands. That is EXPECTED. Never "fix" another worker's files;
  report cross-domain breakage in your worklog instead.

## 11. City popup content (W2 renders; data from frozen world.py)

name, country, faction, population (current + max), capital marker,
world rank (cities.json order), faction rank, % of faction's total city
population. (True population DENSITY is not in the baked data — do NOT
fabricate it; orchestrator flags the option to the Administrator.)

## 12. Hard constraints (both workers)

- Sim core (`config/units/missiles/phases/ai/world`) must NOT import pygame
  (pytest + future native port run headless). render/ui/menu/main may.
- No new third-party runtime deps. Runtime = stdlib + pygame only.
- Every owned .py passes `python -m py_compile <file>`.
- Non-interactive verification only: `SDL_VIDEODRIVER=dummy` for anything
  that inits a display; never leave a window/event loop open (kill within ~3 s);
  no `input()` on test/smoke paths.
- Never run git. Never commit. Never edit outside ownership.
- Use patch/write_file tools — NEVER shell heredocs/echo for file writes.
- Keep matches deterministic under fixed seeds.

## 13. Gates

- W1: `python -m pytest tests/test_units.py tests/test_missiles.py tests/test_phases.py tests/test_ai.py -q` green;
  `python tools/playtest.py` runs to completion with: ATTACK phase lasting
  > 60 s in matches; every defense mechanic (midcourse, abm, aa, fighter,
  asw/cruiser, carrier replenish) fires at least once across difficulties
  with kill/intercept rates in (0, 0.9); verdict diversity across 10 seeds
  (not all identical); zero crashes; a full AI-vs-AI match < 60 s wall time.
- W2: `python -m pytest tests/test_menu.py -q` green;
  `python main.py --smoke` exits 0; `python tools/visual_playtest.py` saves
  PNG frames (standby menu, buildup with units, attack with missiles +
  explosions + death counter, city popup open, verdict screen) to the scratch
  dir and exits cleanly. If W1's sim is not integrated yet, code against §9
  and note the gap in your worklog — the orchestrator re-runs gates after integration.

## 14. Reporting

- Detail: `worklog/wop-sim.md` (W1) / `worklog/wop-render.md` (W2) at repo
  root (gitignored) — what changed, constants, deviations, open questions.
- Chat report: <= 15 lines — files changed, gates run + results, deviations
  from contract, tunables the Administrator may want to adjust.