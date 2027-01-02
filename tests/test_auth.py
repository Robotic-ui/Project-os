"""Tests for auth.py — PBKDF2 credential storage, legacy migration, lockout."""
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import auth


def test_hash_roundtrip(tmp_path):
    cred = str(tmp_path / 'password.pass')
    auth.store_password('hunter2', cred)
    stored = open(cred).read().strip()
    assert stored.startswith('pbkdf2_sha256$')
    parts = stored.split('$')
    assert len(parts) == 4 and int(parts[1]) >= auth.ITERATIONS
    assert auth.verify_password('hunter2', stored)[0]
    assert not auth.verify_password('wrong', stored)[0]
    assert not auth.verify_password('', stored)[0]


def test_legacy_migration(tmp_path):
    cred = str(tmp_path / 'password.pass')
    with open(cred, 'w') as f:
        f.write('plaintext123')
    plaintext = open(cred).read().strip()
    ok, migrated = auth.verify_password('plaintext123', plaintext, cred)
    assert ok and migrated and migrated.startswith('pbkdf2_sha256$')
    # migration persisted to disk
    with open(cred, 'w') as f:
        f.write(migrated)
    stored = open(cred).read().strip()
    assert 'plaintext123' not in stored
    assert auth.verify_password('plaintext123', stored)[0]  # old password still valid
    assert not auth.verify_password('wrong', stored)[0]


def test_login_check_resets_on_success(tmp_path):
    cred = str(tmp_path / 'password.pass')
    lock = str(tmp_path / 'auth.lockout')
    auth.store_password('s3cret', cred)
    stored = open(cred).read().strip()
    auth.login_check('nope', stored, path=lock, cred_path=None)
    assert auth.load_lockout(lock)[0] == 1
    ok, _ = auth.login_check('s3cret', stored, path=lock, cred_path=None)
    assert ok  # success resets the failure counter
    assert auth.load_lockout(lock)[0] == 0
    auth.login_check('nope', stored, path=lock, cred_path=None)
    assert auth.load_lockout(lock)[0] == 1


def test_lockout_trigger_and_expiry(tmp_path, monkeypatch):
    lock = str(tmp_path / 'auth.lockout')
    base = 1000.0
    fake = types.SimpleNamespace(time=lambda: base)
    monkeypatch.setattr(auth, 'time', fake)
    for _ in range(auth.MAX_FAILURES):
        auth.record_failure(path=lock)
    is_locked, remaining = auth.locked(path=lock)
    assert is_locked and remaining > 0
    # while locked, login_check refuses without even verifying
    ok, _ = auth.login_check('anything', 'x', path=lock, cred_path=None)
    assert not ok
    # after the window passes, the lock clears itself
    fake.time = lambda: base + auth.LOCKOUT_SECONDS + 1
    is_locked, remaining = auth.locked(path=lock)
    assert not is_locked and remaining == 0


def test_get_password_piped_fallback(monkeypatch):
    monkeypatch.setattr(sys.stdin, 'isatty', lambda: False, raising=False)
    monkeypatch.setattr('builtins.input', lambda prompt='': 'piped-pass')
    assert auth.get_password('pw: ') == 'piped-pass'


def test_bom_stored_verifies_gracefully(tmp_path):
    # BOM-prefixed stored content (Notepad-saved files) must not crash login
    cred = str(tmp_path / 'password.pass')
    auth.store_password('pw123', cred)
    bommed = '\ufeff' + open(cred).read().strip()
    assert auth.verify_password('pw123', bommed)[0]
    assert not auth.verify_password('wrong', bommed)[0]


def test_bom_unicode_legacy_migration(tmp_path):
    # BOM + non-ASCII legacy password: bytes compare must not raise TypeError
    cred = str(tmp_path / 'password.pass')
    with open(cred, 'w', encoding='utf-8-sig') as f:
        f.write('pässwörd🔥')
    stored = open(cred, encoding='utf-8-sig').read().strip()
    ok, migrated = auth.verify_password('pässwörd🔥', stored, cred)
    assert ok and migrated and migrated.startswith('pbkdf2_sha256$')


def test_iteration_downgrade_rejected():
    # A stored string with iterations below the floor must be rejected (downgrade attack)
    import hashlib
    salt = bytes(16)
    weak = hashlib.pbkdf2_hmac('sha256', b'pw', salt, 1).hex()
    forged = '%s$1$%s$%s' % (auth.SCHEME, salt.hex(), weak)
    assert not auth.verify_password('pw', forged)[0]


def test_future_timestamp_lockout_clears(tmp_path, monkeypatch):
    lock = str(tmp_path / 'auth.lockout')
    fake = types.SimpleNamespace(time=lambda: 1000.0)
    monkeypatch.setattr(auth, 'time', fake)
    auth.save_lockout(auth.MAX_FAILURES, 5000.0, lock)  # future ts = tampered file
    is_locked, remaining = auth.locked(path=lock)
    assert not is_locked and remaining == 0

def test_record_failure_atomic_under_threads(tmp_path):
    # Threads racing record_failure must not lose counts (atomic lockout)
    import threading
    lock = str(tmp_path / 'auth.lockout')
    n = 25
    errors = []

    def worker():
        try:
            auth.record_failure(path=lock)
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=worker) for _ in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    assert auth.load_lockout(lock)[0] == n
