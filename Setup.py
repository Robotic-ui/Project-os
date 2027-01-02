import os
import sys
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


def launch_home():
    """Launch Home.py with the same interpreter (Windows .py associations are unreliable)."""
    subprocess.Popen([sys.executable, os.path.join(HERE, 'Home.py')])


print("""
.d8888.  .d8b.  db    db db    db  .d8b.     .d88b.  .d8888.
88'  YP d8' `8b 88    88 88    88 d8' `8b   .8P  Y8. 88'  YP
`8bo.   88ooo88 Y8    8P Y8    8P 88ooo88   88    88 `8bo.
  `Y8b. 88~~~88 `8b  d8' `8b  d8' 88~~~88   88    88   `Y8b.
db   8D 88   88  `8bd8'   `8bd8'  88   88   `8b  d8' db   8D
`8888Y' YP   YP    YP       YP    YP   YP    `Y88P'  `8888Y'
""")

print(Fore.GREEN + "Welcome new user, Please go through the Setup Page to get Started \nor if you already have an account you can Continue to Login as normal")

print("""
[1] Continue with Setup
[2] I Have already done the Setup
""")

setup = ask("/Setup#> ")

if setup == '1':
    name = ask("Please Enter your display name: ").strip()
    # Password entry is hidden (getpass); falls back to stdin when piped (tests)
    try:
        pas = auth.get_password("Please Enter your new Password to Login: ").strip()
    except EOFError:
        print()
        print("No more input - exiting.")
        sys.exit(0)
    if not name or not pas:
        print(Fore.RED + "Error: display name and password cannot be empty.")
        sys.exit(1)
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    with open(USERNAME_FILE, 'w') as f:
        f.write(name)
    # PBKDF2-HMAC-SHA256 hashed + salted storage (never plaintext)
    auth.store_password(pas, PASSWORD_FILE)
    print("Setup Complete!")
    print(Fore.GREEN + "Username and Password saved successfully!\n")
    ask(Fore.RED + "Press the Enter key to close this prompt!")
    l_n = name
    with open(PASSWORD_FILE, 'r') as f:
        stored = f.read().strip()
else:
    # Option 2 (or anything else) - read existing credentials
    try:
        with open(USERNAME_FILE, 'r') as f:
            l_n = f.read().strip()
        with open(PASSWORD_FILE, 'r') as f:
            stored = f.read().strip()
    except FileNotFoundError:
        print(Fore.RED + "Error: data files missing. Please run Setup option 1 first.")
        exit(1)
    if not l_n or not stored:
        print(Fore.RED + "Error: data files are empty. Please run Setup option 1 first.")
        exit(1)

# Login system — PBKDF2 verified, constant-time compare, lockout after 5 failures
while True:
    is_locked, remaining = auth.locked(LOCKOUT_FILE)
    if is_locked:
        print(Fore.RED + "Too many failed attempts - locked for %d more seconds." % remaining)
        sys.exit(1)
    try:
        login = auth.get_password("Please Enter the Password To " + l_n + ": ").strip()
    except EOFError:
        print()
        print("No more input - exiting.")
        sys.exit(0)
    ok, migrated = auth.login_check(login, stored, path=LOCKOUT_FILE, cred_path=PASSWORD_FILE)
    if ok:
        if migrated:
            # Legacy plaintext credential was upgraded to hashed storage in place
            with open(PASSWORD_FILE, 'w') as f:
                f.write(migrated)
            print("Credential migrated to PBKDF2 storage.")
        launch_home()
        break
    else:
        print("Wrong Password!")