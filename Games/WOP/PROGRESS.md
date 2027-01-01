# PROGRESS.md

## Phase 4c — playtest fix round

| # | Defect | Fix |
|---|--------|-----|
| 1 | AI launch spam: `attack_actions()` every tick + every launcher launches every tick | `main.py` run_main/run_smoke: call `attack_actions` only in ATTACK phase; `AIController` adds per-unit launch cooldown (`8 + 7*(1-reaction)`s, scaled by `reaction` from AI_DIFFICULTIES); `tools/playtest.py` phase-gated calls + `HumanLikePolicy` cooldown |
| 2 | Defense never engaged (ranges too small, defense units placed far from cities) | `RADAR_RANGE=90`, `MIDCOURSE_RANGE=60`, `AA_RANGE=40` (config.py); `AIController._find_tile`: aa/radar/midcourse placed on closest free owned tile to nearest own city |
| 3 | AFTERMATH verdict never rendered | `render.py draw_hud`: prominent centered verdict band (e.g. MUTUAL ASSURED DESTRUCTION / TOTAL VICTORY / DEFEAT / SURVIVORS) during AFTERMATH; `phases.py` verdict now uses population-share thresholds (≤25% = total loss, ≤50% with other side ahead = DEFEAT/TOTAL VICTORY) |
| 4 | Layout dead space: 1600x900 window, map 1600x480, HUD thin | `config.py`: TILE_SIZE=12, WINDOW_W=MAP_W*TILE_SIZE=1920, HUD_H=150, WINDOW_H=MAP_H*TILE_SIZE+HUD_H=726 (map fills width, HUD directly below) |
| 5 | Map readability (no coastlines/borders/labels, all-amber) | `render.py`: per-nation territory fill (dim) + bright assets; ocean as dark fill + dim '~', land dots in nation color, mountains amber; cities as bright squares with 'XX-C#' labels; units distinct per kind (I/U/B/A/R/M glyphs in nation color); legend key line in HUD |
| 6 | Combat visibility: trails thin/faint, explosions invisible | `render.py`: 3px red/amber missile trails + white nose; multi-frame explosion burst (expanding ring fading over 4s + core); radar-warning flash text when `m.detected` flips (`phases.py` stores `radar_flash`) |

Sim core (`warops/`) remains pygame-free. `render.py`/`ui.py` use pygame.

## Phase 4b
- (placeholder)
