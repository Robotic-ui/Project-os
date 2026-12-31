import os
import sys
import colorama
from colorama import Fore, Back, Style

colorama.init(autoreset=True)

USERNAME_FILE = 'data/username.pass'
PASSWORD_FILE = 'data/password.pass'


def ask(prompt):
    """input() that exits cleanly when stdin is exhausted (EOF guard)."""
    try:
        return input(prompt)
    except EOFError:
        print()
        print("No more input - exiting.")
        sys.exit(0)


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
    pas = ask("Please Enter your new Password to Login: ").strip()
    os.makedirs('data', exist_ok=True)
    with open(USERNAME_FILE, 'w') as f:
        f.write(name)
    with open(PASSWORD_FILE, 'w') as f:
        f.write(pas)
    print("Setup Complete!")
    print(Fore.GREEN + "Username and Password saved successfully!\n")
    ask(Fore.RED + "Press the Enter key to close this prompt!")
    # Proceed to login with the new values
    l_n, l_p = name, pas
else:
    # Option 2 (or anything else) - read existing credentials
    try:
        with open(USERNAME_FILE, 'r') as f:
            l_n = f.read().strip()
        with open(PASSWORD_FILE, 'r') as f:
            l_p = f.read().strip()
    except FileNotFoundError:
        print(Fore.RED + "Error: data files missing. Please run Setup option 1 first.")
        exit(1)
    if not l_n or not l_p:
        print(Fore.RED + "Error: data files are empty. Please run Setup option 1 first.")
        exit(1)

# Login system
while True:
    login = ask("Please Enter the Password To " + l_n + ": ").strip()
    if login == l_p:
        os.startfile("Home.py")
        break
    else:
        print("Wrong Password!")