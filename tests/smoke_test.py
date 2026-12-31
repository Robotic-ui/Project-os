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


def main():
    compile_ok, _ = compile_check()
    term_check(compile_ok)
    setup_home_check()

    passed = sum(1 for _, s, _ in results if s == "PASS")
    failed = sum(1 for _, s, _ in results if s == "FAIL")
    skipped = sum(1 for _, s, _ in results if s == "SKIP")
    print(f"\nSummary: {passed} PASS, {failed} FAIL, {skipped} SKIP")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
