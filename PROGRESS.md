# Project-os — Progress

## Phase 0 — Baseline
- Fresh clone, commit `f853959`, zero fixes applied.

## Known-bug catalog (all open)

| File | Bug | Status |
|---|---|---|
| Setup.py | stray `open(...)()` call (L12) | open |
| Setup.py | writes dedented outside if-block (run for any input; NameError on option 2) | open |
| Setup.py | fall-through to login loop with undefined vars after option 1 | open |
| Setup.py | swapped/unclear cred variable naming; no close; no strip() | open |
| Setup.py | missing `data/` dir -> FileNotFoundError | open |
| Setup.py | no handling of missing data files on option 2 | open |
| Home.py | opens data files but never reads them -> l_n/l_p NameError everywhere | open |
| Home.py | BIOS: socket.gethostbyname() with no arg | open |
| Home.py | menu options never displayed | open |
| Home.py | wrong-password else misattached to edit_b check | open |
| Home.py | credential writes go to root `username.pass`/`Password.pass` (wrong folder+case) instead of `data/` | open |
| Home.py | BIOS loop never re-prompts | open |
| Home.py | creds not re-read after change | open |
| term.py | L27-28 broken indentation -> SyntaxError | open |
| term.py | ping prompt asked every iteration regardless of command | open |
| term.py | exit check compares str to int (never exits) | open |
| term.py | unused turtle/tkinter imports | open |
| term.py | prints ping return code instead of output | open |
| games.py | references `Games/Snake.py`, `Games/Pong.py`, `Games/Tetris.py` but no `Games/` dir; no `Tetris.py`; files at root | open |
| games.py | sleep-then-quit hack on option 4 | open |
| Pong.py | pervasive identifier typos vs turtle API | open |
| Pong.py | right-paddle collision uses `paddle_left.ycor()` | open |
| Pong.py | macOS-only afplay + missing bounce.wav | open |
| Pong.py | no frame sleep (CPU spin) | open |
| Pong.py | ball speed 0.1 unusable | open |
| Pong.py | no quit key | open |
| Snake.py | same typo class (food/new_segment/score/high_score/segments, 'whitecls' color) | open |
| Snake.py | unreachable `window.mainloop()` after `while True` | open |
| Snake.py | 'ds-digital' font missing on Windows | open |
| Snake.py | no quit key or game-over message | open |
| Editor.py | stray module-level input() at L6 and L295 block startup | open |
| Editor.py | Ctrl+A bound to save-as hijacks select-all | open |
| Editor.py | 'undo' is really revert-to-saved | open |
| Editor.py | messy try indentation | open |
| fileExpl.py | initaldir/filetype typos | open |
| fileExpl.py | no cancel handling | open |
| fileExpl.py | window is bare | open |
| Browser.py | L169 missing closing paren -> SyntaxError | open |
| Browser.py | images/ folder missing for icons | open |
| Browser.py | toHtml() callback API on Qt>=5.15 | open |
| Browser.py | http://google.com | open |

## Phase 1 — Today (parallel fixes)

| Agent | Owns |
|---|---|
| core-flow | Setup.py, Home.py, term.py |
| games | games.py, Pong.py, Snake.py, Games/Tetris.py |
| gui-apps | Editor.py, fileExpl.py, Browser.py |
| infra | run.py, tests/, README.md, requirements.txt, .gitignore |
| arch-doc | ARCHITECTURE.md, PROGRESS.md |

## Phase 2 — Review
(TBD — reviewer fills in)

## Phase 3 — Integration / test results
(TBD — orchestrator fills in)
