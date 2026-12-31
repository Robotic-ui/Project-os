"""Inark OS - single entry point.

Run `python run.py` from the project root.
If data/ is missing or empty, Setup.py runs first; otherwise Home.py launches.
"""
import os
import subprocess
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))


def data_is_ready():
    data_dir = os.path.join(PROJECT_ROOT, "data")
    if not os.path.isdir(data_dir):
        return False
    return any(os.path.isfile(os.path.join(data_dir, f)) for f in os.listdir(data_dir))


def main():
    os.chdir(PROJECT_ROOT)
    if not data_is_ready():
        os.makedirs(os.path.join(PROJECT_ROOT, "data"), exist_ok=True)
        print("No data/ found - running Setup.py first...")
        result = subprocess.run([sys.executable, "Setup.py"], cwd=PROJECT_ROOT)
        if result.returncode != 0:
            print(f"Setup.py exited with code {result.returncode}.", file=sys.stderr)
            sys.exit(result.returncode)
    else:
        subprocess.run([sys.executable, "Home.py"], cwd=PROJECT_ROOT)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
