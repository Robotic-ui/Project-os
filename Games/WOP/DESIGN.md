# WAR OPERATIONS PLAN (WOP) — Design Doc v1

A real-time thermonuclear war simulation game in the spirit of **DEFCON** (Introversion) and
**ICBM / ICBM: Escalation** (Slitherine), rendered entirely in **ASCII art + simple 2D pixel
sprites** on a pygame window. Inspired by the "big board" aesthetic of WarGames (1983),
Dr. Strangelove, and Fail-Safe. Single-player vs. AI for v1; hotseat/multiplayer is future work.

Scope rule: **nothing too complicated.** Pure-python simulation core (headless, pytest-testable),
thin pygame rendering layer. No external assets — fonts and sprites drawn in code.

## 1. Reference mechanics (from research)

**DEFCON:** real-time global nuclear war sim; 6 territories with population centers; player
positions silos, submarines, and air defenses; launches bombers/subs/ICBMs; every attack
reveals your own vulnerabilities; DEFCON 5→1 buildup then attack phase; post-war population
counters decide the winner; CRT "big board" green/amber visuals.

**ICBM:** real-time strategy of nuclear destruction — research tech, build nuclear stockpile,
combine ships/planes/missiles to strike enemy cities while protecting your own population.
**ICBM: Escalation** adds: tech tree progression, conventional + nuclear warfare, layered
defense (point defense + midcourse interception sites — overlapping sites recommended because
defenses can never stop everything), diplomacy, and Standoff/Conquest modes.

## 2. Game phases (state machine)

1. **STANDBY** — menu/setup: pick nation, map size, AI difficulty.
2. **BUILDUP** — DEFCON 5 → 2 over a fixed timer (~5 min real time). Player and AI spend
   stockpile points deploying units (silos, subs, bombers, AA sites, radars) and buying
   tech upgrades. No launches allowed. DEFCON ticks down automatically; at DEFCON 2 the
   timer stops and units may be repositioned/launched at any time.
3. **ATTACK** — DEFCON 1. Open-ended real-time war. All units active; missile flights,
   interceptions, strikes, escalation all live. Ends when one side's population hits 0,
   or both sides' strike capacity is exhausted (MAD), or a timer limit.
4. **AFTERMATH** — population counters animate down to final values; verdict screen:
   `MUTUAL ASSURED DESTRUCTION` / `TOTAL VICTORY` / `DEFEAT` / `SURVIVORS`.

## 3. World model

- Grid map: **160 x 48 tiles**, each tile a character. Terrain: ocean `~`, land `.`,
  mountain `^`, city blocks (rendered as small sprite clusters).
- **4 nations** (NATO-blue, RED, BROWN, YELLOW equivalents — use codenames: `AZURE`,
  `CRIMSON`, `AMBER`, `VERDANT`). Each nation owns territories (contiguous tile regions)
  with **cities** (population 1M–50M), **silo fields**, **airbases**, **ports**.
- Fixed procedural-ish map generated from a seed (deterministic; same seed = same world).
  Hand-authored continent outlines stored as ASCII strings in `world.py` for simplicity.
- Visibility: in v1 everything is visible (DEFCON-style omniscient board) — no fog.

## 4. Entities & units

| Unit | Sprite/ASCII | Role | Key stats |
|------|--------------|------|-----------|
| Silo (ICBM) | `[S]` / sprite | launches nukes at cities | warhead count, accuracy, flight time |
| Submarine (SLBM) | `~S~` / sprite | hidden second-strike launcher | patrol area, launch yield |
| Bomber wing | `>B>` | slow, survivable, interceptable | payload, speed |
| AA site | `^` sprite | point defense vs. bombers/reentry | range, hit chance |
| Radar site | `(R)` | early warning: reveals inbound missiles, boosts AA | range |
| Midcourse site | `(M)` | ICBM-style intercept layer (Escalation ref) | intercept chance vs. ICBMs |

- **Stockpiles:** each nation starts with a point pool; units and tech cost points
  (ICBM-style "build your stockpile").
- **Warhead yields:** tactical (low), strategic (medium), mega (high) — escalating yield is
  an explicit lever (Escalation theme). Bigger yield = bigger blast radius, slower flights.

## 5. Missiles & combat resolution

- Launched missiles are projectiles with a start, target, flight time, and arc. Rendered as
  animated ASCII arcs (`*`, `/`, `\`, `|`) + a small pixel sprite head; trails fade.
- **Interception layers** (ICBM: Escalation lesson — overlap them, defenses can't stop
  everything): radar detection → midcourse intercept (vs. ICBMs) → AA/point defense
  (vs. bombers and reentry). Each layer rolls hit chance; surviving warheads detonate.
- **Detonation:** blast radius in tiles scales with yield; kills units, destroys/damages
  cities (population loss ∝ yield × proximity), creates fire sprites that fade.
- Every attack reveals your assets (targets react: AI retargets wounded silos, etc.).

## 6. Tech tree (lite, ICBM-style)

Per nation, 3 tracks, 3 tiers each, bought with stockpile points during BUILDUP:
- **Delivery:** accuracy+, speed+, decoys (beat interception).
- **Defense:** radar range+, AA hit+, midcourse intercept+.
- **Yield:** unlock tactical→strategic→mega warheads.

## 7. AI (heuristic, 3 difficulties)

- BUILDUP: spend points on a doctrine (aggressive: silos+bombers; turtle: AA+radar+subs;
  balanced). Difficulty scales point pool and reaction quality.
- ATTACK: target selection by value (population, military assets), retarget on loss,
  escalate yield when losing, hold subs for second strike, commit everything at DEFCON 1 + grace.

## 8. Rendering & audio (all procedural)

- pygame window 1600x900, monospace font (default pygame font ok), tile size ~10px.
- CRT palette: black bg, phosphor green `#33ff66` base, amber `#ffb000` warnings, red `#ff3333`
  launches/explosions. Optional scanline overlay (cheap alpha lines).
- HUD panels: DEFCON level + phase timer, nation population bars, stockpile counts,
  inbound-missile alert ticker, message log (`SILO FIELD ALPHA LAUNCH — 3 WARHEADS`).
- Sprites: 8x8/16x16 pixel art generated in code (surfarray) for missiles, subs, cities,
  explosions (multi-frame star/burst).
- Audio: none in v1 (keep it simple); optional later.

## 9. Controls (v1)

- Mouse: click unit to select, click target tile to launch/assign; right-click cancels.
- Keys: `1-4` nation panels, `SPACE` pause, `ESC` menu, `H` help overlay, `T` speed toggle
  (1x/2x/4x), `G` grid toggle.
- Buildup mode: click empty owned tile → deploy menu (ASCII popup panel).

## 10. File layout & test strategy

```
war-operations-plan/
  DESIGN.md            # this file
  main.py              # entry: python main.py  (opens pygame window)
  warops/
    __init__.py
    config.py          # all constants/balance knobs (tile size, costs, timers)
    world.py           # map gen (seeded), territories, cities, assets
    units.py           # unit defs, stockpile/points, tech tree
    missiles.py        # flight sim, interception, detonation, blast damage
    phases.py          # GameState machine: STANDBY/BUILDUP/ATTACK/AFTERMATH
    ai.py              # heuristic AI controller
    render.py          # pygame renderer (ASCII + sprites), pure view of sim state
    ui.py              # input handling, HUD, menus
  tests/
    test_world.py      # map determinism, territory/city integrity
    test_units.py      # stockpile math, tech costs
    test_missiles.py   # flight, interception odds, blast radius damage
    test_phases.py     # phase transitions, win conditions
    test_ai.py         # AI spends points, launches at DEFCON 1, no crashes
```

- **Sim core must import zero pygame modules** — pytest runs headless.
- Full-game smoke test: `tests/test_phases.py` runs a scripted match (AI vs AI) to completion
  in simulated time and asserts a terminal state is reached.
- `python -m pytest tests/ -q` must be green before "done".

## 11. Out of scope for v1 (future)

Multiplayer/hotseat, diplomacy layer, conventional forces (Escalation's grand-RTS side),
fog of war, audio, map editor, save/load.