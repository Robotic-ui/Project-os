"""Auth module for Inark OS — PBKDF2-HMAC-SHA256 credential storage + lockout."""
import os
import sys
import json
import getpass
import hmac
import secrets
import hashlib
import time

SCHEME = "pbkdf2_sha256"
ITERATIONS = 100_000
SALT_BYTES = 16
LOCKOUT_FILE = "data/auth.lockout"
MAX_FAILURES = 5
LOCKOUT_SECONDS = 60


def _tighten(path):
    try:
        os.chmod(path, 0o600)  # Windows: best-effort no-op
    except Exception:
        pass


def _hash_password(password, salt=None, iterations=ITERATIONS):
    salt = salt if salt is not None else os.urandom(SALT_BYTES)
    hash_hex = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations).hex()
    return hash_hex, salt


def store_password(password, path):
    """Hash password and write storage format atomically. Returns the stored string."""
    hash_hex, salt = _hash_password(password)
    stored = "%s$%d$%s$%s" % (SCHEME, ITERATIONS, salt.hex(), hash_hex)
    _tighten(path) if os.path.exists(path) else None
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(stored)
    os.replace(tmp, path)
    _tighten(path)
    return stored


def verify_password(password, stored, path=None):
    """Verify password against stored string. Returns (ok, migrated_stored_or_None).
    On legacy plaintext match, migrates atomically if path is given."""
    stored = stored.lstrip("\ufeff").strip()  # strip BOM (Notepad-saved files) + whitespace
    if stored.startswith(SCHEME + "$"):
        try:
            _, iters, salt_hex, hash_hex = stored.split("$", 3)
            salt = bytes.fromhex(salt_hex)
            iterations = int(iters)
            # Reject downgraded iteration counts stored in the credential file
            if iterations < ITERATIONS:
                return False, None
            check = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations).hex()
            return hmac.compare_digest(check, hash_hex), None
        except (ValueError, AttributeError):
            return False, None
    # Legacy plaintext — BYTES compare: constant-time AND unicode-safe
    # (compare_digest raises TypeError on non-ASCII str inputs)
    if hmac.compare_digest(stored.encode("utf-8"), password.encode("utf-8")):
        if path:
            try:
                new_stored = store_password(password, path)
            except OSError:
                new_stored = None  # migration write failed (read-only dir etc.) — login still succeeds
        else:
            new_stored = None
        return True, new_stored
    return False, None


def get_password(prompt):
    if not sys.stdin.isatty():
        # Non-interactive (piped stdin / CI / tests): read directly, no echo concerns
        return input(prompt)
    try:
        return getpass.getpass(prompt)
    except Exception:
        # No tty / getpass unavailable — fall back to stdin
        return input(prompt)


def _acquire_lock(lock_path, timeout=5.0):
    """Sibling .lock file via O_CREAT|O_EXCL with retry/timeout. Returns fd or None."""
    start = time.time()
    while True:
        try:
            return os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except OSError:
            if time.time() - start >= timeout:
                return None  # fail open after timeout
            time.sleep(0.005)


def _release_lock(fd, lock_path):
    if fd is None:
        return
    try:
        os.close(fd)
        os.remove(lock_path)
    except OSError:
        pass  # Windows: delete may fail on an open file — stale lock is fine


def load_lockout(path=LOCKOUT_FILE):
    try:
        with open(path, "r") as f:
            data = json.load(f)
        return data.get("failures", 0), data.get("timestamp", 0)
    except Exception:
        return 0, 0


def save_lockout(failures, timestamp, path=LOCKOUT_FILE):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"failures": failures, "timestamp": timestamp}, f)
    os.replace(tmp, path)
    _tighten(path)


def locked(path=LOCKOUT_FILE):
    """Return (is_locked, remaining_seconds)."""
    lock_path = path + ".lock"
    fd = _acquire_lock(lock_path)
    try:
        failures, timestamp = load_lockout(path)
        elapsed = time.time() - timestamp
        # Future timestamps (tampered lockout file) fall through to the clear branch
        if failures >= MAX_FAILURES and timestamp and 0 <= elapsed < LOCKOUT_SECONDS:
            remaining = int(LOCKOUT_SECONDS - elapsed)
            return True, max(0, remaining)
        # Expired — clear
        if failures >= MAX_FAILURES:
            save_lockout(0, 0, path)
        return False, 0
    finally:
        _release_lock(fd, lock_path)


def record_failure(path=LOCKOUT_FILE):
    lock_path = path + ".lock"
    fd = _acquire_lock(lock_path)
    try:
        failures, _ = load_lockout(path)
        count = failures + 1
        save_lockout(count, time.time(), path)
        return count
    finally:
        _release_lock(fd, lock_path)


def reset_failures(path=LOCKOUT_FILE):
    save_lockout(0, 0, path)


def login_check(password, stored, path=LOCKOUT_FILE, cred_path="data/password.pass"):
    """Lockout + verify. Returns (ok, migrated_stored)."""
    is_locked, remaining = locked(path)
    if is_locked:
        return False, None
    ok, migrated = verify_password(password, stored, cred_path)
    if ok:
        reset_failures(path)
    else:
        record_failure(path)
    return ok, migrated
