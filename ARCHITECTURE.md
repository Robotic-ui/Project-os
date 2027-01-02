# Project-os — Architecture

## Purpose
Hobby Python "mock OS" (Inark os), beginner-written in a week. Long-term ambition: a real OS running in a VM that emulates a Windows PC (future work, C/C++/asm).

## Module map

| File | Role | Entry point | Dependencies | Owner (sprint) |
|---|---|---|---|---|
| Setup.py | First-run setup / login-continue flow | `python Setup.py` | colorama | core-flow |
| Home.py | Main menu / login hub | `python Home.py` (subprocess via run.py/Setup.py) | colorama, socket, time | core-flow |
| term.py | Terminal app (ping) | launched from Home | (stdlib) | core-flow |
| games.py | Games menu | launched from Home | colorama, os | games |
| Games/Pong.py | Pong game | `python Games/Pong.py` (subprocess via games.py) | turtle, tkinter, audio | games |
| Games/Snake.py | Snake game | `python Games/Snake.py` (subprocess via games.py) | turtle, tkinter, audio | games |
| Games/Tetris.py | Tetris game | `python Games/Tetris.py` (subprocess via games.py) | turtle, tkinter | games |
| Games/WOP/ | War Operations Plan — DEFCON/ICBM-style thermonuclear-war sim (ASCII map + pygame sprites); sim core is pure Python (no pygame) and doubles as the Inark-OS Phase 4 native-port spec | subprocess via games.py (sys.executable); `python -m pytest Games/WOP/tests -q` | pygame | games |
| auth.py | PBKDF2-HMAC-SHA256 credential storage, lockout, hidden password entry | imported by Setup.py/Home.py | (stdlib only) | core-flow |
| Editor.py | Text editor GUI | subprocess via Home.py (sys.executable) | tkinter | gui-apps |
| fileExpl.py | File explorer GUI | subprocess via Home.py (sys.executable) | tkinter | gui-apps |
| Browser.py | Search-engine browser GUI | subprocess via Home.py (sys.executable) | PyQt5 | gui-apps |
| run.py | Single entry point (new) | `python run.py` | — | infra |
| tests/ | Test suite (new) | `python -m pytest` / py_compile gate | — | infra |
| data/ | Username/password storage | created by Setup.py | — | core-flow |
| worklog/ | Agent reports (new) | — | — | infra |
| README.md | Setup instructions | — | — | infra |
| requirements.txt | Dependencies (new) | — | — | infra |
| .gitignore | Ignores (new) | — | — | infra |

## Boot / data flow
1. Setup.py creates `data/username.pass` + `data/password.pass` (password stored as `pbkdf2_sha256$iterations$salt$hash` — never plaintext; legacy plaintext auto-migrates on first verification).
2. Home.py reads `data/username.pass` + stored hash -> auth.login_check (constant-time compare, lockout after 5 failures / 60s in `data/auth.lockout`) -> main menu.
3. Menu launches apps via `subprocess.Popen([sys.executable, <abs path>])`: Browser, Editor, fileExpl, term, games, BIOS (Windows `.py` file associations are unreliable; cwd-independent absolute paths).

## File ownership (today)
| Owner | Files |
|---|---|
| core-flow | Setup.py, Home.py, term.py, auth.py |
| games | games.py, Games/Pong.py, Games/Snake.py, Games/Tetris.py, Games/WOP/ |
| gui-apps | Editor.py, fileExpl.py, Browser.py |
| infra | run.py, tests/, README.md, requirements.txt, .gitignore |
| arch-doc | ARCHITECTURE.md, PROGRESS.md |

## Conventions
- py_compile gate: every file must pass `python -m py_compile <file>`.
- Piped-stdin non-interactive testing (no interactive input() in CI); auth.get_password falls back to stdin when there is no tty.
- worklog/ holds per-agent reports.
- Credentials: never commit `data/` or any `*.pass` file; passwords always hashed (PBKDF2-SHA256) + salted, compared with hmac.compare_digest.
- Commit+push after each major task is pre-approved (full-autonomy standing order, 2026-12-31).
- Known issues & accepted limitations: consolidated in PROGRESS.md § "Known issues & accepted limitations".
