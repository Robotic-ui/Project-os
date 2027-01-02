"""Non-interactive smoke test for Inark OS.

Usage: python tests/smoke_test.py
Prints PASS/FAIL/SKIP per check; exits non-zero if any check fails.
"""
import os
import shutil
import subprocess
import sys
import tempfile

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTERPRETER = sys.executable

results = []


def record(check, status, detail=""):
    results.append((check, status, detail))
    line = f"[{status}] {check}"
    if detail:
        line += f" - {detail}"
    print(line)


def compile_check():
    files = []
    for root, dirs, names in os.walk(PROJECT_ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".venv", "worklog", "tests")]
        for n in names:
            if n.endswith(".py"):
                files.append(os.path.join(root, n))
    ok, failed = 0, []
    for f in files:
        r = subprocess.run([INTERPRETER, "-m", "py_compile", f], capture_output=True, text=True)
        if r.returncode == 0:
            ok += 1
        else:
            failed.append(os.path.relpath(f, PROJECT_ROOT))
    if failed:
        record("py_compile", "FAIL", f"{ok}/{len(files)} OK; failed: {', '.join(failed)}")
    else:
        record("py_compile", "PASS", f"{ok} files compiled")
    return not failed, failed


def term_check(compiled_files):
    target = os.path.join(PROJECT_ROOT, "term.py")
    r = subprocess.run([INTERPRETER, "-m", "py_compile", target], capture_output=True, text=True)
    if r.returncode != 0:
        record("term.py piped run", "SKIP", "term.py does not compile")
        return
    try:
        r = subprocess.run([INTERPRETER, target], input="date\nexit\n", capture_output=True, text=True, timeout=60, cwd=PROJECT_ROOT)
        if r.returncode == 0:
            record("term.py piped run", "PASS", "clean exit")
        else:
            record("term.py piped run", "FAIL", f"exit {r.returncode}")
    except subprocess.TimeoutExpired:
        record("term.py piped run", "FAIL", "timed out")


def setup_home_check():
    tmp = tempfile.mkdtemp(prefix="inark_smoke_")
    try:
        # copy repo (exclude .git, __pycache__, data, worklog)
        for item in os.listdir(PROJECT_ROOT):
            src = os.path.join(PROJECT_ROOT, item)
            dst = os.path.join(tmp, item)
            if os.path.isdir(src):
                if item in (".git", "__pycache__", ".venv", "worklog", "tests"):
                    continue
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
        os.makedirs(os.path.join(tmp, "data"), exist_ok=True)

        r = subprocess.run([INTERPRETER, "Setup.py"], input="1\nTester\npw\n", capture_output=True, text=True, timeout=60, cwd=tmp)
        uname = os.path.join(tmp, "data", "username.pass")
        pword = os.path.join(tmp, "data", "password.pass")
        if os.path.isfile(uname) and os.path.isfile(pword):
            record("Setup.py option 1", "PASS", "data/username.pass + data/password.pass created")
        else:
            record("Setup.py option 1", "FAIL", f"files missing (exit {r.returncode}): {r.stdout.strip()[:200]}")

        r = subprocess.run([INTERPRETER, "Home.py"], input="7\n", capture_output=True, text=True, timeout=60, cwd=tmp)
        if r.returncode == 0:
            record("Home.py piped exit", "PASS", "clean exit")
        else:
            record("Home.py piped exit", "FAIL", f"exit {r.returncode}")
    except subprocess.TimeoutExpired as e:
        record("setup/home", "FAIL", f"timed out: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def games_invalid_option_check():
    try:
        r = subprocess.run([INTERPRETER, "games.py"], input="9\n", capture_output=True, text=True, timeout=60, cwd=PROJECT_ROOT)
        combined = (r.stdout + r.stderr).lower()
        if r.returncode != 0 and "invalid" in combined and "traceback" not in combined:
            record("games.py invalid option", "PASS", f"exit {r.returncode}, invalid-option message")
        else:
            record("games.py invalid option", "FAIL", f"exit {r.returncode}: {r.stdout.strip()[:200]}")
    except subprocess.TimeoutExpired:
        record("games.py invalid option", "FAIL", "timed out")


def games_eof_check():
    try:
        r = subprocess.run([INTERPRETER, "games.py"], input="", capture_output=True, text=True, timeout=60, cwd=PROJECT_ROOT)
        combined = (r.stdout + r.stderr).lower()
        if r.returncode == 0 and "traceback" not in combined and "eoferror" not in combined:
            record("games.py EOF", "PASS", "clean exit")
        else:
            record("games.py EOF", "FAIL", f"exit {r.returncode}: {r.stdout.strip()[:200]}")
    except subprocess.TimeoutExpired:
        record("games.py EOF", "FAIL", "timed out")


def term_cd_spaces_check():
    tmp = tempfile.mkdtemp(prefix="inark_cd_")
    try:
        sub = os.path.join(tmp, "some dir with spaces")
        os.makedirs(sub)
        r = subprocess.run([INTERPRETER, os.path.join(PROJECT_ROOT, "term.py")], input='cd "some dir with spaces"\nexit\n', capture_output=True, text=True, timeout=60, cwd=tmp)
        combined = (r.stdout + r.stderr).lower()
        if r.returncode == 0 and "traceback" not in combined and ("error" in combined or "some dir with spaces" in combined):
            record("term.py cd with spaces", "PASS", f"exit {r.returncode}")
        else:
            record("term.py cd with spaces", "FAIL", f"exit {r.returncode}: {r.stdout.strip()[:200]}")
    except subprocess.TimeoutExpired:
        record("term.py cd with spaces", "FAIL", "timed out")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def term_ping_flag_guard_check():
    try:
        r = subprocess.run([INTERPRETER, "term.py"], input="ping -n example\nexit\n", capture_output=True, text=True, timeout=60, cwd=PROJECT_ROOT)
        combined = (r.stdout + r.stderr).lower()
        if r.returncode == 0 and "invalid host" in combined and "traceback" not in combined:
            record("term.py ping flag guard", "PASS", "invalid-host rejection")
        else:
            record("term.py ping flag guard", "FAIL", f"exit {r.returncode}: {r.stdout.strip()[:200]}")
    except subprocess.TimeoutExpired:
        record("term.py ping flag guard", "FAIL", "timed out")


def setup_missing_data_check():
    tmp = tempfile.mkdtemp(prefix="inark_setup_")
    try:
        # copy repo WITHOUT data/ (no data files at all)
        for item in os.listdir(PROJECT_ROOT):
            src = os.path.join(PROJECT_ROOT, item)
            dst = os.path.join(tmp, item)
            if os.path.isdir(src):
                if item in (".git", "__pycache__", ".venv", "worklog", "tests", "data"):
                    continue
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
        r = subprocess.run([INTERPRETER, "Setup.py"], input="2\n", capture_output=True, text=True, timeout=60, cwd=tmp)
        combined = (r.stdout + r.stderr).lower()
        if "missing" in combined and "traceback" not in combined:
            record("Setup.py missing data", "PASS", f"exit {r.returncode}, missing-data message")
        else:
            record("Setup.py missing data", "FAIL", f"exit {r.returncode}: {r.stdout.strip()[:200]}")
    except subprocess.TimeoutExpired:
        record("Setup.py missing data", "FAIL", "timed out")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


GUI_FILES = ("fileExpl.py", "Editor.py", "Browser.py",
             "Games/Snake.py", "Games/Pong.py", "Games/Tetris.py")


def gui_gate_check():
    # Compile-only: these modules launch a window / run a top-level loop on import,
    # so importing them would block the gate.
    ok, failed = 0, []
    for rel in GUI_FILES:
        f = os.path.join(PROJECT_ROOT, rel)
        r = subprocess.run([INTERPRETER, "-m", "py_compile", f], capture_output=True, text=True)
        if r.returncode == 0:
            ok += 1
        else:
            failed.append(rel)
    if failed:
        record("GUI/games headless gate", "FAIL", f"{ok}/{len(GUI_FILES)} compiled; failed: {', '.join(failed)}")
    else:
        record("GUI/games headless gate", "PASS", f"{ok}/{len(GUI_FILES)} compiled (fileExpl, Editor, Browser, Snake, Pong, Tetris)")


def wop_smoke_check():
    env = dict(os.environ)
    env["SDL_VIDEODRIVER"] = "dummy"
    try:
        r = subprocess.run([INTERPRETER, "Games/WOP/main.py", "--smoke", "--frames", "5"], capture_output=True, text=True, timeout=120, cwd=PROJECT_ROOT, env=env)
        if r.returncode == 0:
            record("WOP launcher headless smoke", "PASS", "exit 0 with dummy SDL driver")
        else:
            record("WOP launcher headless smoke", "FAIL", f"exit {r.returncode}: {r.stdout.strip()[:200]}")
    except subprocess.TimeoutExpired:
        record("WOP launcher headless smoke", "FAIL", "timed out")


def main():
    compile_ok, _ = compile_check()
    term_check(compile_ok)
    setup_home_check()
    games_invalid_option_check()
    games_eof_check()
    term_cd_spaces_check()
    term_ping_flag_guard_check()
    setup_missing_data_check()
    wop_smoke_check()
    gui_gate_check()

    passed = sum(1 for _, s, _ in results if s == "PASS")
    failed = sum(1 for _, s, _ in results if s == "FAIL")
    skipped = sum(1 for _, s, _ in results if s == "SKIP")
    print(f"\nSummary: {passed} PASS, {failed} FAIL, {skipped} SKIP")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
