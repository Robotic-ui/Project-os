# Project-os — Progress

Quick-lookup state doc. Full audit evidence lives in `worklog/` (gitignored).

## Phase 0 — Baseline
- Fresh clone, commit `f853959`, zero fixes applied. 41-item bug catalog existed (all files broken to varying degrees).

## Phase 1 — Parallel bug-fix sweep (2026-12-31) — commit `d544b89` (pushed)
| Agent | Owns | Result |
|---|---|---|
| core-flow | Setup.py, Home.py, term.py | all catalog bugs fixed; term.py rebuilt as mini-shell |
| games | games.py, Games/{Pong,Snake,Tetris}.py | fixed + new turtle Tetris; games moved to Games/ |
| gui-apps | Editor.py, fileExpl.py, Browser.py | fixed; editor rebuilt undo, explorer rebuilt |
| infra | run.py, tests/, README.md, requirements.txt, .gitignore | launcher + smoke suite (4/4 PASS) |
| arch-doc | ARCHITECTURE.md, PROGRESS.md | created |

Entire 41-item catalog: **fixed** (per-file detail in worklog/core-flow.md, games.md, gui-apps.md, infra.md).

## Phase 2 — Independent review (2026-12-31) — verdict: SHIP
Reviewer verified every worklog claim against actual code; smoke re-run 4/4 PASS. Full per-item evidence: `worklog/review.md`.
Verdict: SHIP with minor non-blocking fix list.

## Phase 2b — Reviewer fix-list applied (same day)
| Bug (from review) | Fix |
|---|---|
| Setup.py no EOF guard (piped stdin → EOFError traceback) | `ask()` helper; clean exit 0 on EOF (verified) |
| Home.py BIOS duplicate `[1]` labels | info line unnumbered |
| Snake.py Enter/Space resets round mid-game | restart only when `game_over` |
| Tetris.py dead code (`draw_grid`, `clear_grid_turtles`) | removed; scoring expression parenthesized |
| Snake.py food spawns off-grid | snapped to 20px grid |
| Home.py `quit()` site-builtin dependency | `sys.exit()` |

Left as-is (harmless, noted in review): Editor save trailing newline; fileExpl back-button focus; games.py option-4 headless verification.

## Phase 3 — Integration / test results (post-Phase 2b)
- `python -m py_compile`: 12/12 files OK.
- `python tests/smoke_test.py`: 4/4 PASS (compile gate, term piped run, Setup option 1, Home exit), exit 0.
- EOF guard verified: truncated piped stdin → "No more input - exiting.", exit 0.
- Browser.py: degrades gracefully without QtWebEngine (friendly message, exit 0).
- Phase 2b commit: see `git log` (this commit); pushed on next user-initiated turn.

## Current architecture (one line per entry point)
- `run.py` → boot: creates data/, runs Setup.py if fresh, else Home.py.
- `Setup.py` → first-run account (data/username.pass, data/password.pass) → login → Home.py.
- `Home.py` → 7-option menu; BIOS writes creds back to data/.
- `term.py` → mini-shell (help/date/ping/echo/dir/cd/pwd/clear/exit).
- `games.py` → Games/{Snake,Pong,Tetris,WOP}.py (WOP = pygame thermonuclear-war sim, menu slot 4).
- `Editor.py` / `fileExpl.py` → tkinter apps; `Browser.py` → PyQt5 (optional dep).

## Phase 4 — WOP integration (2026-12-31)
- War Operations Plan v1 built per `Games/WOP/DESIGN.md` (DEFCON/ICBM-inspired; ASCII map +
  code-generated sprites; pure-Python sim core, pytest-tested, AI opponents, phase machine).
- Integrated: copied from dev sandbox into `Games/WOP/`, menu slot `[4]` in games.py,
  pygame added to requirements.txt (optional).
- main.py fix: dummy SDL driver now set only under `--smoke` (was defaulting to headless
  for real launches); sys.path insert makes launches cwd-independent.
- Gates: WOP pytest green, py_compile OK, smoke_test.py re-run, `main.py --smoke` clean.
- Native C/C++ port spec for Inark-OS Phase 4: the pygame-free sim core.

## Phase 4b — Reviewer fix-list applied (same day)
| Defect (review) | Fix |
|---|---|
| ai.py: doctrine never wired to difficulty; `choose_doctrine()` dead code | `DIFF_TO_DOCTRINE` mapping in `AIController.__init__` (easy=turtle/normal=balanced/hard=aggressive); dead method removed |
| ai.py: maxed tech track (`cost` None) passed the points check | explicit `cost is not None` guard |
| phases.py: AA layer never invoked; radar unimplemented; `intercept_missiles` had no caller | full layered defense in `intercept_missiles` (radar detect → midcourse vs ICBM/SLBM → AA vs bomber/reentry), unit-gated by range, one roll per layer per missile; wired into `update()` during ATTACK |
| missiles: no platform kind | `Missile.kind` (icbm/slbm/bomber) set from launch platform in `launch()` |
| Tests: interception untested | +8 tests (doctrine mapping, radar detection, midcourse/AA gating, no-units no-intercept, single-roll-per-layer); 26/26 pass |

Left as-is (noted, non-blocking): STANDBY nation/difficulty menu not implemented (auto-starts
normal); DEFCON reaches ATTACK at 2 instead of timer stopping at 2 (reviewer-acceptable).
Gates: 26/26 pytest, `main.py --smoke` exit 0, repo smoke_test 4/4.