import sys
import hmac
import time
import os
import socket
import subprocess
import colorama
from colorama import Fore, Back, Style

import auth

colorama.init(autoreset=True)

HERE = os.path.dirname(os.path.abspath(__file__))
USERNAME_FILE = os.path.join(HERE, 'data', 'username.pass')
PASSWORD_FILE = os.path.join(HERE, 'data', 'password.pass')
LOCKOUT_FILE = os.path.join(HERE, 'data', 'auth.lockout')


def ask(prompt):
    """input() that exits cleanly when stdin is exhausted (EOF guard)."""
    try:
        return input(prompt)
    except EOFError:
        print()
        print("No more input - exiting.")
        sys.exit(0)


def launch_gui(*parts):
    """GUI app — opens its own window; the menu stays live (don't block)."""
    subprocess.Popen([sys.executable, os.path.join(HERE, *parts)])


def launch_console(*parts):
    """Console app sharing this window — wait for it, then return to the menu."""
    subprocess.run([sys.executable, os.path.join(HERE, *parts)])


def load_credentials():
    """Return (username, stored_password_string) or (None, None)."""
    try:
        with open(USERNAME_FILE, 'r') as f:
            l_n = f.read().strip()
        with open(PASSWORD_FILE, 'r') as f:
            stored = f.read().strip()
        return l_n, stored
    except FileNotFoundError:
        return None, None


def save_username(l_n, stored):
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    with open(USERNAME_FILE, 'w') as f:
        f.write(l_n)
    with open(PASSWORD_FILE, 'w') as f:
        f.write(stored)


def bios_menu(l_n, stored):
    while True:
        is_locked, remaining = auth.locked(LOCKOUT_FILE)
        if is_locked:
            print(Fore.RED + "Too many failed attempts - locked for %d more seconds." % remaining)
            return l_n, stored
        # BIOS password: hidden entry, lockout-enforced, same credential as login
        try:
            b_login = auth.get_password("Please Enter the Password To " + l_n + " To open BIOS: ").strip()
        except EOFError:
            print()
            print("No more input - exiting.")
            return l_n, stored
        ok, migrated = auth.login_check(b_login, stored, path=LOCKOUT_FILE, cred_path=PASSWORD_FILE)
        if not ok:
            print(Fore.RED + "Wrong password to " + l_n)
            continue
        if migrated:
            with open(PASSWORD_FILE, 'w') as f:
                f.write(migrated)
            stored = migrated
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
        edit_b = ask("Enter [1] or [2] To change settings (or [q] to quit): ").strip().lower()
        if edit_b == '1':
            edit_n = ask("Please Enter a new username: ").strip()
            if edit_n:
                l_n = edit_n
                save_username(l_n, stored)
                print("Username changed to " + edit_n)
                ask(Fore.RED + "Press Enter to close this prompt\n")
        elif edit_b == '2':
            try:
                new_p = auth.get_password("Enter a new Password: ").strip()
                confirm_p = auth.get_password("Confirm new Password: ").strip()
            except EOFError:
                print()
                print("No more input - exiting BIOS.")
                return l_n, stored
            if not new_p:
                print(Fore.RED + "Password cannot be empty.")
            elif not hmac.compare_digest(new_p.encode("utf-8"), confirm_p.encode("utf-8")):
                print(Fore.RED + "Passwords do not match.")
            else:
                auth.store_password(new_p, PASSWORD_FILE)
                with open(PASSWORD_FILE, 'r') as f:
                    stored = f.read().strip()
                print(Fore.GREEN + "Password changed Successfully")
        elif edit_b in ('q', 'quit', 'exit'):
            return l_n, stored
        else:
            print("Invalid option.")


l_n, stored = load_credentials()

if not l_n or not stored:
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

def main_menu(l_n, stored):
    """Persistent menu session — loops until Exit (7)."""
    while True:
        select = ask("/~# ")
        if select == '1':
            launch_gui('Browser.py')
        elif select == '2':
            launch_gui('Editor.py')
        elif select == '3':
            launch_gui('fileExpl.py')
        elif select == '4':
            l_n, stored = bios_menu(l_n, stored)
        elif select == '5':
            print(Fore.GREEN + "Opening Terminal...")
            time.sleep(0.8)
            print(Fore.RED + "This Terminal is for Testing purposes **ONLY** and is in active development")
            launch_console('term.py')
        elif select == '6':
            print(Fore.GREEN + "[+] Opening Games...")
            time.sleep(0.6)
            launch_console('games.py')
        elif select == '7':
            print(Fore.RED + "[-] Exiting Home screen...")
            time.sleep(0.9)
            print(Fore.RED + "[-] Logging out...\n")
            print(Fore.GREEN + "Goodbye :)")
            sys.exit()
        else:
            print(Fore.RED + "Invalid option.")


try:
    main_menu(l_n, stored)
except KeyboardInterrupt:
    print()
    print(Fore.YELLOW + "Interrupted - closing session.")
    sys.exit(0)