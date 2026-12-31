# Inark OS

A hobby Python "mock OS": a text-based shell with setup, terminal, browser, editor, file explorer and games. It runs from the command line and simulates a small operating system rather than emulating one.

## Layout

- `Setup.py` — first-run setup (creates `data/username.pass` and `data/password.pass`)
- `Home.py` — main menu (search, editor, explorer, BIOS, terminal, games, exit)
- `term.py` — terminal (date, ping)
- `games.py` — games launcher (Snake, Pong, Tetris)
- `Games/` — game files (Snake.py, Pong.py, Tetris.py — being moved in by other agents)
- `Browser.py` — search engine (PyQt5 optional)
- `Editor.py` — text editor
- `fileExpl.py` — file explorer (tkinter)
- `run.py` — single entry point
- `data/` — runtime user files (created on first run; gitignored)
- `tests/` — non-interactive smoke test
- `worklog/` — progress/infrastructure logs

## How to run

```
python run.py
```

On first run (empty/missing `data/`), Setup.py runs; otherwise Home.py launches.

## Requirements

- Python 3.10+
- `colorama` (see `requirements.txt`)
- Standard library: `tkinter`, `turtle` (no install)
- Optional: PyQt5 / PyQtWebEngine (Browser app)

## Per-app controls

- **Snake**: WASD
- **Tetris**: arrow keys
- **Pong**: arrow keys
- **Terminal**: type `date` (ping: enter host and count), `0`/exit

## Known issues

- Browser.py currently fails to compile (mid-fix by other agents).
- Tetris.py not yet present in `Games/`.
- Setup.py option 1 has known minor quirks (e.g. undefined `l_p`/`l_n` on option 2).
- TODO: orchestrator to fill in known issues after review.
