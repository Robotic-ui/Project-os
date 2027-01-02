# Project-os — Progress

Quick-lookup state doc. Full audit evidence lives in `worklog/` (gitignored).

## Known issues & accepted limitations (consolidated 2027-01-01)

- **[Accepted] 2021 credential string in git history** — root `password.pass` (commit `a167155`) contained a trivial 2021 test value; removed from tracking + disk + `.gitignore`. History intentionally NOT rewritten (mock-project test password; rewriting published history is worse than the residue).
- **[Accepted] Lockout is a local JSON file** — `data/auth.lockout` tampering (garbage JSON / deletion) resets failures; future timestamps now clear instead of locking ~1h. An attacker who can write `data/` can overwrite credentials anyway — the lockout defends interactive guessing only. Insufficient for a real OS (needs OS-level account integration).
- **[Accepted] WOP verdict thresholds are population-share based** — deliberate deviation from DESIGN §2 zero-population wording (Phase 4d) so matches can be won/lost; flagged at the time, Administrator aware.
- **[Open→partial] GUI apps & individual games: compile-gated only** — smoke gate check #11 compile-verifies fileExpl/Editor/Browser/Snake/Pong/Tetris; behavioral coverage still requires real windows (manual playtest — no-windows order). WOP is the exception: fully headless (`--smoke` + 34 pytest). fileExpl is full-disk by design (no app-root restriction — that is its function as the OS file explorer).
- **[Open] PyQt5 not installed** — Browser.py is optional (commented out in requirements.txt); errors without it.
- **[Info] Legacy plaintext credentials persist until first login** — `data/` files written before the security phase upgrade on first successful verification (auto-migration, E2E-verified).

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
- `python tests/smoke_test.py`: 10/10 PASS (compile gate, term piped run, Setup option 1, Home exit, games.py invalid option, games.py EOF, term.py cd with spaces, term.py ping flag guard, Setup.py missing data, WOP headless smoke), exit 0.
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
normal); DEFCON reaches ATTACK at 2 instead of timer stops at 2 (reviewer-acceptable).
Gates: 26/26 pytest, `main.py --smoke` exit 0, repo smoke_test 4/4.

## Phase 4c — playtest fix round (commit `5c828ac`, 2026-12-31)
Headless playtest harness (`Games/WOP/tools/playtest.py`, 30 matches) exposed structural bugs;
all fixed and re-verified (26/26 tests, gates 4/4, attack-time >60s, interceptions at every
difficulty, DEFEAT verdicts appear on hard):
| # | Defect | Fix |
|---|--------|-----|
| 1 | AI launch spam: `attack_actions()` ran every tick in every phase; every launcher fired every tick — warheads drained in BUILDUP, ATTACK ended in ~0.2s | `main.py` calls `attack_actions` only in ATTACK; per-unit launch cooldown `8 + 7*(1-reaction)`s |
| 2 | Defense never engaged: ranges (40/50/25) << ~80-tile distances; AI placed defense units far from cities | `RADAR_RANGE=90`, `MIDCOURSE_RANGE=60`, `AA_RANGE=40`; AI places aa/radar/midcourse closest to own cities |
| 3 | AFTERMATH verdict never rendered | prominent centered verdict band in `draw_hud`; verdict tuned to population-share thresholds (≤25% loss = decisive) — **flagged: deviates from DESIGN §2 zero-population wording** |
| 4 | Layout: bottom ~45% of window dead black | TILE_SIZE=12, window 1920x726 = map fills width + HUD panel below |
| 5 | Map read as "dot noise": no coastlines/colors/labels | per-nation territory fills, ocean '~' vs land dots, city labels `XX-C#`, unit glyphs I/U/B/A/R/M in nation colors, HUD legend key |
| 6 | Trails faint, explosions invisible | 3px trails + white nose, expanding-ring bursts fading over 4s, radar-warning flash |

Playtest after: avg duration 260-274s, MC/AA intercepts live at all difficulties, pop lost
49-105M, hard shows DEFEAT 2/10 (easy/normal still mostly SURVIVORS — next tuning round).
Visual playtest PNGs regenerated and reviewed: verdict band, missiles + explosion confirmed.
## Phase 4d — STANDBY menu + balance tuning + legibility pass
- **STANDBY menu (DESIGN §2 gap, now closed):** `warops/menu.py` — pygame-free `MenuModel`
  (stage 0 nation 1-4, stage 1 difficulty 1-3/F1-F3, ENTER/SPACE start, Q quit, arrows nav).
  `warops/ui.py` normalizes keys and routes menu input while `game is None`; `render.py` adds
  `render_standby` (ASCII panel: title 'WAR OPERATIONS PLAN', nation + difficulty lists, blinking
  cursor/hint); `main.py run_main` opens in STANDBY, constructs GameState/AIController from the
  chosen nation (AI = next nation, round-robin) and difficulty on start. `tests/test_menu.py`:
  8 headless menu-logic tests.
- **Balance tuning (verdict diversity at every difficulty):** before: easy 10 SURVIVORS /
  normal 10 SURVIVORS / hard 8 SURVIVORS + 2 DEFEAT. After: easy 9 SURVIVORS + 1 TOTAL VICTORY /
  normal 7 SURVIVORS + 1 DEFEAT + 2 TOTAL VICTORY / hard 8 SURVIVORS + 2 DEFEAT. Knobs changed:
  | Knob | Before | After |
  |---|---|---|
  | YIELDS pop_loss (tactical/strategic/mega) | 0.15/0.35/0.60 | 0.40/0.60/0.85 |
  | MIDCOURSE_INTERCEPT | 0.35 | 0.45 |
  | AA_HIT | 0.55 | 0.60 |
  | Warheads: silo / sub / bomber | 6 / 4 / 1 | 8 / 5 / 1 |
  | AI balanced doctrine | silo,aa,radar,sub,bomber | silo,aa,radar,sub,midcourse,bomber |
  | AI aggressive doctrine | silo,bomber,midcourse,radar | silo,bomber,midcourse,aa,radar |
  | Verdict thresholds (strict/loose, pop share) | 0.25/0.50 | 0.35/0.70 |
  | AI easy launch cooldown | 8+7*(1-reaction) (~11.5s) | 16.0s |
  | HumanLikePolicy outcome | alive-based | W=TOTAL VICTORY, L=DEFEAT, else D |
- **Legibility pass:** font 16/13 → 20/16 (main.py), 12/11 → 18/15 (visual_playtest.py); legend
  color (140,170,150) → (190,230,200); verdict band kept amber-on-black, now larger.
- **Playtest after (AI-vs-AI, seeds 1-10):** attack-phase avg: easy 64.3s, normal 68.7s, hard 61.3s
  (>60s); intercept rate total (vs unopposed launches, defenses present): easy 0.41, normal 0.37,
  hard 0.41 (30-60% band); zero crashes. Human-like policy: easy 1 W + 9 D; normal 2 W + 2 L + 6 D;
  hard 0 W + 1 L + 9 D.
- **Gates:** 34/34 pytest (8 new menu tests), `main.py --smoke --frames 5` exit 0, smoke_test.py 4/4,
  PNGs regenerated to scratch wop_shots (wop_standby.png new; buildup/attack/aftermath/hud overwritten;
  attack frame forced via deterministic step-to-missiles+explosion).

## Phase 4e — visual polish round (2026-12-31)
- **STANDBY menu layout (worst offender):** rebuilt `render_standby` — whole menu now centered in a
  bordered ASCII panel (green outline + corner '+' ticks), both NATION and DIFFICULTY columns shown
  simultaneously with per-stage '>' cursor + amber highlight box on the selected item of each list;
  bigger fonts (main.py 24/20, visual_playtest 22/18). MenuModel stays pygame-free, 34/34 tests green.
- **In-map labels:** city label + KEY legend bumped (labels 18px, legend 22px font), territory fill
  kept dim so labels pop.
- **Destroyed city marker:** destroyed cities now render a dim red 'x' glyph (no label) so the board
  stays legible during attacks (AM-C2-style cases).
- **Visual tool frame stacking:** `tools/visual_playtest.py` now forces >=3 missiles + >=2 active
  explosions (age < 3.5) at capture by launching extra rounds via `game.launch` across ticks and
  spreading targets; explosions deep-copied so ages don't drift after capture. Regenerated all PNGs
  to scratch wop_shots (wop_standby.png, wop_buildup.png, wop_attack.png, wop_aftermath.png, wop_hud.png).
- **Gates:** 34/34 pytest (WOP + repo root), `main.py --smoke --frames 5` exit 0, smoke_test.py 4/4.

## Security phase — auth + hardening (2027-01-01)

Security squad (1 builder + 3 stress-testers + 1 reviewer). Tester agents were stopped
mid-run by the Administrator; their partial findings are folded in where verified. Builder
wrote `auth.py` then hit an approval wall; remaining wiring completed by the orchestrator.

### auth.py (new, stdlib only — no new deps)
- PBKDF2-HMAC-SHA256, 100,000 iterations, 16-byte `os.urandom` salt per credential set.
- Storage format (`data/password.pass`): `pbkdf2_sha256$iterations$hex_salt$hex_hash`;
  atomic writes (temp file + os.replace); best-effort chmod 0o600.
- Constant-time comparison via `hmac.compare_digest`.
- **Legacy auto-migration:** content not starting with `pbkdf2_sha256$` is treated as
  plaintext and upgraded in place on first successful verification (E2E-verified: plaintext
  gone, old password still valid, no plaintext survives).
- **Lockout:** 5 consecutive failures → 60s lock (`data/auth.lockout` JSON), auto-clears on
  expiry; enforced in Setup.py login loop and Home.py BIOS.
- Hidden entry: `getpass.getpass()`; non-tty (piped/CI/tests) falls back to stdin — smoke
  gate stays 4/4.

### Rewiring
- **Setup.py:** stores hashed credentials (never plaintext), login via `auth.login_check`
  with lockout + EOF guards, launches Home.py via `sys.executable` (absolute path).
- **Home.py:** BIOS login through auth (hidden entry, lockout), change-password validates
  double entry, all launches via `subprocess` + `sys.executable` + absolute path
  (Windows `.py` associations are broken on this machine).

### Launcher / term hardening
- **games.py:** EOF guard, invalid-option feedback, all games launch via
  `subprocess` + `sys.executable` (absolute paths).
- **term.py:** `cd` accepts paths containing spaces; `ping` rejects hosts starting with `-`
  (flag-injection guard). No other shell-execution surface (ping uses list-form subprocess).

### Reviewer findings addressed
- **Critical:** root `password.pass` was git-tracked (committed 2021 as `a167155`, a trivial
  2021 test value) — removed from tracking + disk, added to `.gitignore`. (String remains in
  old history; it is a 2021 mock-OS test password.)
- **High:** password echo via `input()` — resolved (getpass everywhere).
- **High:** cwd-dependent relative launches — resolved (absolute-path subprocess launches).
- **Medium:** WOP `main.py` dead code (`clock.tick(60) * 0 +`) — fixed.
- **No action needed:** fileExpl/Browser/Editor take paths only from user-driven dialogs
  (no free-text path input → no traversal/injection surface); documented as such.

### Tests
- `tests/test_auth.py` (new, 5 tests): hash round-trip, legacy migration, failure-reset on
  success, lockout trigger + expiry (frozen clock), piped getpass fallback.
- E2E probe (temp repo copy): legacy plaintext migration + wrong-password rejection, clean
  exit, no traceback.
- Gates: test_auth 5/5, WOP pytest 34/34, smoke_test.py 4/4, py_compile all OK.

### Known gaps (documented, not blockers)
- smoke_test still doesn't exercise games.py / GUI apps / WOP launcher path (tester noted
  it; left as follow-up — no test agents running by Administrator request).
- Lockout is a local JSON file — fine for a mock OS, insufficient for a real OS.
- Lockout tampering (garbage JSON / deleted file resets failures) is inherent to a local
  lockout file — an attacker who can write `data/` can overwrite credentials anyway.

### Pen-test + review fix round (same day, post-71af956)
- **auth.py:** BOM strip on stored content (Notepad-saved files crashed login with
  TypeError); legacy compare switched to utf-8 BYTES (constant-time AND unicode-safe —
  compare_digest raises TypeError on non-ASCII str); stored iteration counts below the
  100k floor rejected (downgrade attack); future lockout timestamps (tampered file) clear
  instead of locking ~1h; migration write failure no longer crashes login.
- **Setup.py / Home.py:** EOF guards added at the two remaining unguarded get_password
  sites (reviewer must-fix).
- **term.py:** `cd` strips surrounding quotes.
- **smoke gate extended 4 → 10 checks** (windowless launcher/term/EOF/WOP-headless),
  worker commit `9533853`.
- Regression tests added: BOM-stored verify, unicode legacy migration, iteration-downgrade
  rejection, future-timestamp lockout clear (test_auth now 9 tests).

### Known-issues reduction round (2027-01-01, post-docs)
Worker squad (2 agents) closed four items from the consolidated list above:
- **Atomic lockout counter** — `auth.py` serializes load-modify-save with a sibling
  `<path>.lock` file (`O_CREAT|O_EXCL`, 5ms retry / 5s timeout, fail-open so login
  never blocks permanently). `locked()` + `record_failure()` wrapped; JSON schema and
  public API unchanged. Regression test: 25 threads racing `record_failure` → exact
  final count (test_auth now 10 tests).
- **Confirm-password compare** — `Home.py` BIOS change-password now uses
  `hmac.compare_digest` on utf-8 bytes (unicode-safe).
- **Long-path handling VERIFIED** — probes (scratch, 304/267-char paths) confirmed
  graceful behavior: `fileExpl._refresh` catches `OSError` → empty list; `Editor`
  open/save catch `Exception` → messagebox. Windows raises `FileNotFoundError`
  (WinError 3) on deep paths — no silent truncation. No bugs found. Path logic lives
  inside GUI callbacks (not headless-separable) — verified by code review + compile.
- **GUI/games compile gate** — smoke gate 10 → 11 checks: compile-only verification of
  fileExpl/Editor/Browser/Snake/Pong/Tetris (each opens a window on import, so
  import-based checks are unsafe; py_compile is the honest headless check).
Gates after the round: test_auth 10/10, WOP 34/34, smoke 11/11, py_compile clean.
Structure cleanup: regenerable caches purged, `.pytest_cache/` added to `.gitignore`.
