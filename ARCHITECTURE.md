# Project-os — Architecture

## Purpose
Hobby Python "mock OS" (Inark os), beginner-written in a week. Long-term ambition: a real OS running in a VM that emulates a Windows PC (future work, C/C++/asm).

## Module map

| File | Role | Entry point | Dependencies | Owner (sprint) |
|---|---|---|---|---|
| Setup.py | First-run setup / login-continue flow | `python Setup.py` | colorama | core-flow |
| Home.py | Main menu / login hub | `python Home.py` (or via os.startfile) | colorama, socket, time | core-flow |
| term.py | Terminal app (ping) | launched from Home | (stdlib) | core-flow |
| games.py | Games menu | launched from Home | colorama, os | games |
| Pong.py | Pong game | os.startfile('Games/Pong.py') | turtle, tkinter, audio | games |
| Snake.py | Snake game | os.startfile('Games/Snake.py') | turtle, tkinter, audio | games |
| Games/Tetris.py | Tetris game (missing) | os.startfile('Games/Tetris.py') | turtle, tkinter | games |
| Games/WOP/ | War Operations Plan — DEFCON/ICBM-style thermonuclear-war sim (ASCII map + pygame sprites); sim core is pure Python (no pygame) and doubles as the Inark-OS Phase 4 native-port spec | os.startfile('Games/WOP/main.py'); `python -m pytest Games/WOP/tests -q` | pygame | games |
| Editor.py | Text editor GUI | os.startfile('Editor.py') | tkinter | gui-apps |
| fileExpl.py | File explorer GUI | os.startfile('fileExpl.py') | tkinter | gui-apps |
| Browser.py | Search-engine browser GUI | os.startfile('Browser.py') | PyQt5 | gui-apps |
| run.py | Single entry point (new) | `python run.py` | — | infra |
| tests/ | Test suite (new) | `python -m pytest` / py_compile gate | — | infra |
| data/ | Username/password storage | created by Setup.py | — | core-flow |
| worklog/ | Agent reports (new) | — | — | infra |
| README.md | Setup instructions | — | — | infra |
| requirements.txt | Dependencies (new) | — | — | infra |
| .gitignore | Ignores (new) | — | — | infra |

## Boot / data flow
1. Setup.py creates `data/username.pass` + `data/password.pass` (fresh installs; or option 2 = already set up).
2. Home.py reads `data/password.pass`/`data/username.pass` -> login check -> main menu.
3. Menu launches apps via `os.startfile(...)`: Browser, Editor, fileExpl, term, games, BIOS.

## File ownership (today)
| Owner | Files |
|---|---|
| core-flow | Setup.py, Home.py, term.py |
| games | games.py, Pong.py, Snake.py, Games/Tetris.py, Games/WOP/ |
| gui-apps | Editor.py, fileExpl.py, Browser.py |
| infra | run.py, tests/, README.md, requirements.txt, .gitignore |
| arch-doc | ARCHITECTURE.md, PROGRESS.md |

## Conventions
- py_compile gate: every file must pass `python -m py_compile <file>`.
- Piped-stdin non-interactive testing (no interactive input() in CI).
- worklog/ holds per-agent reports.
- No git commits without asking the user for the branch.
