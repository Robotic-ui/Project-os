import subprocess
import platform
import os
import time

print("Welcome to Terminal [Version: 1.0, Development Branch]")
print("use CTRL+C at anytime to escape this terminal")
print("""
[0] Exit Terminal
""")

def ping(host, count):
    system = platform.system().lower()
    flag = '-n' if system == 'windows' else '-c'
    try:
        result = subprocess.run(['ping', flag, str(count), host], capture_output=True, text=True)
        print(result.stdout if result.stdout else result.stderr)
    except Exception as e:
        print("Ping failed: " + str(e))

def list_dir():
    try:
        for entry in sorted(os.listdir('.')):
            print(entry)
    except Exception as e:
        print("Error: " + str(e))

while True:
    try:
        usr_input = input("/Terminal~# ").strip()
    except EOFError:
        print()
        break
    if not usr_input:
        continue
    parts = usr_input.split()
    cmd = parts[0].lower()

    if cmd in ('exit', '0', 'quit'):
        print("Goodbye")
        break
    elif cmd == 'help':
        print("Available commands:")
        print("  help                  - show this help")
        print("  date                  - show current date")
        print("  ping <host> [count]   - ping a host (default 4)")
        print("  echo <text>           - print text")
        print("  dir / list            - list files")
        print("  cd <path> / pwd       - change directory / print current")
        print("  clear                 - clear screen")
        print("  exit / 0              - exit terminal")
    elif cmd == 'date':
        print("The Local Date Is: " + time.strftime("%m/%d/%Y"))
    elif cmd == 'ping':
        if len(parts) < 2:
            print("Usage: ping <host> [count]")
            continue
        host = parts[1]
        if host.startswith('-'):
            print("Invalid host: must not start with '-'")
            continue
        try:
            count = int(parts[2]) if len(parts) >= 3 else 4
        except ValueError:
            print("Invalid count: " + parts[2])
            continue
        ping(host, count)
    elif cmd == 'echo':
        print(' '.join(parts[1:]))
    elif cmd in ('dir', 'list'):
        list_dir()
    elif cmd == 'cd':
        if len(parts) < 2:
            print("Usage: cd <path>")
            continue
        path = ' '.join(parts[1:]).strip('"')  # support spaces + quoted paths
        try:
            os.chdir(path)
            print(os.getcwd())
        except Exception as e:
            print("Error: " + str(e))
    elif cmd == 'pwd':
        print(os.getcwd())
    elif cmd == 'clear':
        os.system('cls' if platform.system().lower() == 'windows' else 'clear')
    else:
        print("Unknown command: " + cmd + " (type 'help')")
