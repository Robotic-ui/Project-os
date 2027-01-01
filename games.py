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
    os.startfile('Games/WOP/main.py')
elif select == '5':
    os.startfile('Home.py')

sys.exit(0)
