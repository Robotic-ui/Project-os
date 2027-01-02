# Inark OS (Project-os)

A hobby Python "mock OS": a text-based shell with setup, terminal, browser, editor, file explorer and games — including **War Operations Plan (WOP)**, a DEFCON/ICBM-style thermonuclear-war sim. It runs from the command line and simulates a small operating system rather than emulating one.

## Layout

- `run.py` — single entry point (runs Setup.py on first run, then Home.py)
- `Setup.py` — first-run setup (creates `data/username.pass` + `data/password.pass`; password stored **PBKDF2-hashed**, never plaintext)
- `auth.py` — credential storage module: PBKDF2-HMAC-SHA256 (100k iterations, salted, atomic writes), constant-time compare, legacy-plaintext auto-migration, 5-failure/60s lockout, hidden password entry
- `Home.py` — main menu (browser, editor, explorer, BIOS, terminal, games, exit)
- `term.py` — mini-shell (date, ping, cd, echo, ...)
- `games.py` — games launcher (Snake, Pong, Tetris, **WOP**)
- `Games/` — Snake.py, Pong.py, Tetris.py (turtle/tkinter) and `Games/WOP/` (pygame thermonuclear-war sim; sim core is pure Python with zero pygame imports — doubles as the Inark-OS Phase 4 native-port spec)
- `Browser.py` — search engine (PyQt5, optional)
- `Editor.py` — text editor (tkinter)
- `fileExpl.py` — file explorer (tkinter, full-disk by design)
- `data/` — runtime user files (created on first run; gitignored)
- `tests/` — smoke gate (`tests/smoke_test.py`, 10 windowless checks) + `tests/test_auth.py` (9 tests)
- `worklog/` — agent reports (gitignored)

## How to run

```
python run.py
```

On first run (empty/missing `data/`), Setup.py runs; otherwise Home.py launches. All app launches go through `sys.executable` subprocess with absolute paths (Windows `.py` file associations are unreliable).

## Security model

- Passwords: PBKDF2-HMAC-SHA256, 100,000 iterations, per-credential salt, stored as `pbkdf2_sha256$iterations$hex_salt$hex_hash` — atomic writes, `hmac.compare_digest` comparisons, iteration counts below the floor rejected.
- Legacy plaintext credentials auto-migrate to hashed storage on first successful login.
- Lockout: 5 consecutive failures → 60-second lock (`data/auth.lockout`), auto-clears on expiry; enforced at every credential-checking entry point (login + BIOS).
- Password entry is hidden (`getpass`); piped/CI stdin falls back to plain input so the smoke gate stays headless.
- No `os.startfile`, `os.system`, `eval`/`exec`, or `shell=True` reachable with user input.

Details: PROGRESS.md § "Security phase" + § "Pen-test + review fix round".

## Tests

```
python tests/smoke_test.py            # 10 windowless checks (compile, term, Setup, Home, launchers, WOP headless)
python -m pytest tests/test_auth.py   # 9 auth tests (hash, migration, lockout, BOM/unicode, downgrade)
python -m pytest Games/WOP/tests -q   # 34 sim-core tests
```

## Requirements

- Python 3.10+ (tested on 3.10 and 3.14)
- `colorama` (see `requirements.txt`)
- `pygame>=2.6` — optional, only for the WOP game
- Standard library: `tkinter`, `turtle`, `subprocess`, `socket`, `time`, `os`
- Optional: PyQt5 / PyQtWebEngine (Browser app)

## Per-app controls

- **Snake**: WASD
- **Tetris**: arrow keys
- **Pong**: arrow keys
- **WOP**: STANDBY menu — pick nation (1-4) and difficulty (1-3 / F1-F3), ENTER or SPACE to start, Q to quit; then direct launches/defenses in real time
- **Terminal**: `date`, `ping <host> [count]`, `cd`, `echo`, `0`/exit

## Known issues

See PROGRESS.md § "Known issues & accepted limitations" for the full consolidated list. Highlights:

- Lockout is a local JSON file — interactive-guessing defense only; tampering resets it (accepted for a mock OS).
- A 2021-era test password string remains in old git history (file removed from tracking; history intentionally not rewritten).
- GUI apps (Browser/Editor/fileExpl) and individual GUI games are outside the windowless smoke gate — py_compile + manual playtest only.
- PyQt5 is optional and not installed here — Browser.py errors without it.
- WOP verdict thresholds use population-share bands (documented deviation from DESIGN §2).