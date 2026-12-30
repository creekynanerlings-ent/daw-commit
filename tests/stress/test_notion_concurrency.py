"""Many syncs at once, as the background syncs after quick task changes
start them, each its own process: every change reaches Notion once, none
waits forever, and two engines renewing the sign-in key together renew it
once (a renewal key is good for one use: using it twice signs you out)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import keyring
import pytest

from dawcommit.platform import livecheck

from ..unit.notion.conftest import allow
from ..unit.notion.fake import Fake
from .filekeyring import FileKeyring
from .notion import agree, linked, sync
from .project import must

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENGINE = "import sys; from dawcommit.cli.main import main; sys.exit(main(sys.argv[1:]))"


@pytest.fixture
def shared(tmp_path, monkeypatch):
    """The fake Notion, connected, with a keychain the engines' processes share."""
    monkeypatch.setenv("DCM_TEST_KEYRING", str(tmp_path / "keychain.json"))
    monkeypatch.setenv("R3V_AUTHOR", "sam")
    monkeypatch.setattr(livecheck, "open_set", lambda root: "")
    old = keyring.get_keyring()
    keyring.set_keyring(FileKeyring())
    f = Fake()
    monkeypatch.setenv("DCM_NOTION_MCP", f.url)
    from dawcommit.notion import oauth

    url, pending = oauth.start("http://127.0.0.1:9/notion/callback")
    oauth.finish(pending, allow(url))
    yield f
    f.close()
    keyring.set_keyring(old)


def _engines(n: int, *args: str) -> list[subprocess.Popen]:
    env = {**os.environ, "PYTHON_KEYRING_BACKEND": "tests.stress.filekeyring.FileKeyring",
           "PYTHONPATH": ROOT + os.pathsep + os.environ.get("PYTHONPATH", "")}
    return [subprocess.Popen([sys.executable, "-c", ENGINE, *args, "--json"], cwd=ROOT, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(n)]


def _finish(procs: list[subprocess.Popen], within: float = 120) -> list[dict]:
    end = time.time() + within
    out = []
    for p in procs:
        try:
            so, se = p.communicate(timeout=max(1, end - time.time()))
        except subprocess.TimeoutExpired:
            for q in procs:
                q.kill()
            raise AssertionError("a sync waited forever") from None
        assert "Traceback" not in se, se
        out.append(json.loads(so) if so.strip() else {"code": p.returncode, "stderr": se})
    return out


def test_eight_syncs_at_once_send_each_change_once(shared, new_project):
    root = new_project()
    must(root, "init")
    song = linked(shared, root)
    for i in range(8):
        must(root, "task", "add", f"Idea {i}")
    must(root, "task", "done", "1")
    must(root, "commit", "-m", "drop finally hits")
    shared.delay = 0.02  # (a real Notion is slow enough for the syncs to overlap)
    before = shared.calls.count("notion-create-pages")
    res = _finish(_engines(8, "-C", root, "notion", "sync"))
    shared.delay = 0
    for r in res:  # (each went through, or was told another sync was at it: never an error)
        assert r.get("ok") or r.get("error", {}).get("code") in ("busy",), r
    code, r = sync(root)
    assert code == 0 and not r["result"].get("error"), r
    agree(shared, root, song)
    assert shared.calls.count("notion-create-pages") - before == 8  # (each new task made once)
    assert len([c for c in shared.store.comments if "drop finally hits" in c[1]]) == 1


def test_two_engines_renewing_the_key_together_renew_it_once(shared, new_project):
    from dawcommit.notion import keys

    conn = keys.load()
    keys.save({**conn, "expires_at": 0})  # (run out)
    used = len(shared.used_refresh)
    res = _finish(_engines(2, "notion", "status"))
    assert all(r.get("ok") for r in res), res
    assert len(shared.used_refresh) == used + 1
    assert keys.load()["access_token"] in shared.access  # (still signed in)
