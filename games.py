import sys
import os
import colorama
from colorama import Fore, Back, Style
colorama.init(autoreset=True)

print(Fore.LIGHTCYAN_EX + "What game would you like to play?")
print("""
[1] Snake
[2] Pong
[3] Tetris
[4] War Operations Plan (requires pygame: pip install pygame)
[5] Go back to Home
""")

select = input("/Games~# ")

if select == '1':
    os.startfile('Games/Snake.py')
elif select == '2':
    os.startfile('Games/Pong.py')
elif select == '3':
    os.startfile('Games/Tetris.py')
elif select == '4':
    # Launch with the SAME interpreter running games.py (guaranteed to have
    # pygame) instead of os.startfile, which relies on the .py file association
    # (unreliable/broken on some Windows boxes -> window flashes and closes).
    import subprocess
    _here = os.path.dirname(os.path.abspath(__file__))
    subprocess.Popen([sys.executable, os.path.join(_here, 'Games', 'WOP', 'main.py')])
elif select == '5':
    os.startfile('Home.py')

sys.exit(0)
