# The engine's card (engine.json): where it listens and its secret, for this
# user only; one engine per user.
import hashlib
import hmac
import os
import stat
import sys

import pytest

from dawcommit.server import enginefile


@pytest.fixture(autouse=True)
def own_config(tmp_path, monkeypatch):
    monkeypatch.setenv("DCM_CONFIG_DIR", str(tmp_path / "config"))


def test_card_written_read_and_removed():
    token = enginefile.new_token()
    assert len(token) >= 40 and token != enginefile.new_token()
    assert enginefile.read() is None
    enginefile.write(51234, token)
    card = enginefile.read()
    assert card["port"] == 51234 and card["token"] == token and card["pid"] == os.getpid()
    if sys.platform != "win32":
        assert stat.S_IMODE(os.stat(enginefile.path()).st_mode) == 0o600  # this user alone
    enginefile.remove("another engine's token")  # not ours: stays
    assert enginefile.read() is not None
    enginefile.remove(token)
    assert enginefile.read() is None


def test_a_broken_card_is_none():
    os.makedirs(os.path.dirname(enginefile.path()), exist_ok=True)
    for text in ("{", "[]", '{"port": "x", "token": "t"}', '{"port": 1}'):
        with open(enginefile.path(), "w") as f:
            f.write(text)
        assert enginefile.read() is None


def test_proof_is_hmac_sha256():
    want = hmac.new(b"key", b"nonce", hashlib.sha256).hexdigest()
    assert enginefile.proof("key", "nonce") == want
    # RFC 4231 test case 2 (the C++ side checks the same vector).
    assert enginefile.proof("Jefe", "what do ya want for nothing?") == (
        "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843")


def test_one_engine_per_user():
    release = enginefile.hold()
    assert release is not None
    if sys.platform != "win32":  # (flock is per open file on macOS: a second open in this process is refused too)
        assert enginefile.hold() is None
    release()
    again = enginefile.hold()
    assert again is not None
    again()


def test_page_url_keeps_the_token_after_the_hash():
    assert enginefile.page_url(5, "tok") == "http://127.0.0.1:5/#t=tok"
    assert enginefile.page_url(5, "tok", "view=plugin&project=a") == "http://127.0.0.1:5/?view=plugin&project=a#t=tok"


def test_an_engine_that_answers_is_left_alone(monkeypatch):
    import threading

    from dawcommit.server import app as appmod
    from dawcommit.server import runner

    srv = appmod.make_server(0, token="engine-token-0123456789")
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        enginefile.write(srv.server_address[1], srv.token)
        card = enginefile.read()
        assert enginefile.answers(card)
        assert not enginefile.answers({**card, "token": "someone else's"})
        stopped = []
        monkeypatch.setattr(enginefile, "stop_stuck", lambda pid, wait=5.0: stopped.append(pid) or True)
        assert runner._take_over() is None and stopped == []
    finally:
        srv.shutdown()
        srv.server_close()


def test_an_engine_that_stopped_answering_is_replaced(monkeypatch):
    """The lock's engine is there but doesn't answer: the new one stops it
    and takes the lock."""
    from dawcommit.server import runner

    enginefile.write(1, "the stuck engine's token")  # (port 1: nothing answers)
    card = enginefile.read()
    assert not enginefile.answers(card, tries=1, timeout=0.5)
    monkeypatch.setattr(enginefile, "answers", lambda card, tries=3, timeout=5.0: False)
    monkeypatch.setattr(enginefile, "stuck_engine", lambda card: 4242)
    stopped = []
    monkeypatch.setattr(enginefile, "stop_stuck", lambda pid, wait=5.0: stopped.append(pid) or True)
    release = runner._take_over()
    assert stopped == [4242] and release is not None
    assert enginefile.hold() is None  # (this one holds it now)
    release()


def test_only_an_engine_process_is_ever_stopped():
    """A card's process id that's gone, that's this process, or that belongs
    to a program started after the card was written, is never stopped."""
    import subprocess
    import time

    enginefile.write(1, "t")
    card = enginefile.read()
    assert enginefile.stuck_engine({**card, "pid": os.getpid()}) is None
    assert enginefile.stuck_engine({**card, "pid": 0}) is None
    time.sleep(1.2)
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])  # (newer than the card)
    try:
        assert enginefile.stuck_engine({**card, "pid": p.pid}) is None
    finally:
        p.kill()
        p.wait()
    old = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "serve"])
    try:
        time.sleep(0.2)
        enginefile.write(1, "t")  # (the card is newer than this "engine")
        assert enginefile.stuck_engine({**enginefile.read(), "pid": old.pid}) == old.pid
        assert enginefile.stop_stuck(old.pid, wait=5)
        assert old.poll() is not None
    finally:
        if old.poll() is None:
            old.kill()
        old.wait()
