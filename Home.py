import sys
import time
import os
import socket
import colorama
from colorama import Fore, Back, Style

colorama.init(autoreset=True)

USERNAME_FILE = 'data/username.pass'
PASSWORD_FILE = 'data/password.pass'

def load_credentials():
    try:
        with open(USERNAME_FILE, 'r') as f:
            l_n = f.read().strip()
        with open(PASSWORD_FILE, 'r') as f:
            l_p = f.read().strip()
        return l_n, l_p
    except FileNotFoundError:
        return None, None

def save_credentials(l_n, l_p):
    os.makedirs('data', exist_ok=True)
    with open(USERNAME_FILE, 'w') as f:
        f.write(l_n)
    with open(PASSWORD_FILE, 'w') as f:
        f.write(l_p)

def bios_menu(l_n, l_p):
    while True:
        b_login = input(str("Please Enter the Password To " + l_n + " To open BIOS: ")).strip()
        if b_login != l_p:
            print(Fore.RED + "Wrong password to " + l_n)
            continue
        print(Fore.CYAN + "Opening BIOS...")
        try:
            host_name = socket.gethostname()
            host_ip = socket.gethostbyname(host_name)
        except socket.error:
            host_name = "unknown"
            host_ip = "unknown"
        print("USER NAME: " + l_n)
        print("HOST NAME: ", host_name)
        print("LOCAL IPS: " + host_ip)
        print("[1] Change username")
        print("[2] Change password")
        edit_b = input("Enter [1] or [2] To change settings (or [q] to quit): ").strip().lower()
        if edit_b == '1':
            edit_n = input("Please Enter a new username: ").strip()
            if edit_n:
                l_n = edit_n
                save_credentials(l_n, l_p)
                print("Username changed to " + edit_n)
                input(Fore.RED + "Press Enter to close this prompt\n")
        elif edit_b == '2':
            edit_p = input("Enter a new Password: ").strip()
            if edit_p:
                l_p = edit_p
                save_credentials(l_n, l_p)
                print(Fore.GREEN + "Password changed Successfully")
        elif edit_b in ('q', 'quit', 'exit'):
            return l_n, l_p
        else:
            print("Invalid option.")

l_n, l_p = load_credentials()

if not l_n or not l_p:
    print(Fore.RED + "Error: credentials not found. Please run Setup.py first.")
    exit(1)

print("""
.d8888.  .d8b.  db    db db    db  .d8b.     .d88b.  .d8888.
88'  YP d8' `8b 88    88 88    88 d8' `8b   .8P  Y8. 88'  YP
`8bo.   88ooo88 Y8    8P Y8    8P 88ooo88   88    88 `8bo.
  `Y8b. 88~~~88 `8b  d8' `8b  d8' 88~~~88   88    88   `Y8b.
db   8D 88   88  `8bd8'   `8bd8'  88   88   `8b  d8' db   8D
`8888Y' YP   YP    YP       YP    YP   YP    `Y88P'  `8888Y'
""")

print("Welcome back " + l_n)
print(Fore.YELLOW + "The Current Date is: " + time.strftime("%m/%d/%y"))

time.sleep(0.7)
print("""
[1] To open search engine
[2] To open Text Editor
[3] To open File Explorer
[4] To Configure or open BIOS
[5] Terminal
[6] Games
[7] Exit \n
""")

select = input("/~# ")

if select == '1':
    os.startfile('Browser.py')

elif select == '2':
    os.startfile('Editor.py')

elif select == '3':
    os.startfile('fileExpl.py')

elif select == '4':
    l_n, l_p = bios_menu(l_n, l_p)

elif select == '5':
    print(Fore.GREEN + "Opening Terminal...")
    time.sleep(0.8)
    print(Fore.RED + "This Terminal is for Testing purposes **ONLY** and is in active development")
    os.startfile('term.py')

elif select == '6':
    print(Fore.GREEN + "[+] Opening Games...")
    time.sleep(0.6)
    os.startfile('games.py')
    input()

elif select == '7':
    print(Fore.RED + "[-] Exiting Home screen...")
    time.sleep(0.9)
    print(Fore.RED + "[-] Logging out...\n")
    print(Fore.GREEN + "Goodbye :)")
    sys.exit()

else:
    print(Fore.RED + "Invalid option.")
