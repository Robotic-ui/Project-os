import sys
import os
import subprocess
import colorama
from colorama import Fore, Back, Style
colorama.init(autoreset=True)

HERE = os.path.dirname(os.path.abspath(__file__))


def ask(prompt):
    """input() that exits cleanly when stdin is exhausted (EOF guard)."""
    try:
        return input(prompt)
    except EOFError:
        print()
        print("No more input - exiting.")
        sys.exit(0)


def launch(*parts):
    """Launch with the same interpreter + absolute path (Windows .py associations are unreliable)."""
    subprocess.Popen([sys.executable, os.path.join(HERE, *parts)])


print(Fore.LIGHTCYAN_EX + "What game would you like to play?")
print("""
[1] Snake
[2] Pong
[3] Tetris
[4] War Operations Plan (requires pygame: pip install pygame)
[5] Go back to Home
""")

select = ask("/Games~# ")

if select == '1':
    launch('Games', 'Snake.py')
elif select == '2':
    launch('Games', 'Pong.py')
elif select == '3':
    launch('Games', 'Tetris.py')
elif select == '4':
    launch('Games', 'WOP', 'main.py')
elif select == '5':
    # Home is the parent session — exiting returns to its menu loop.
    sys.exit(0)
else:
    print(Fore.RED + "Invalid option.")
    sys.exit(1)

sys.exit(0)