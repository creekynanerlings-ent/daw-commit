"""dcm data and dcm action: the song's information for other tools, and
actions that run when something happens (cli/sharing.py, actions.py)."""

from __future__ import annotations

import csv
import http.server
import io
import json
import os
import sys
import threading

import pytest

from dawcommit import actions as acts
from dawcommit.platform import livecheck

from ...conftest import write
from .test_cli import js, run


@pytest.fixture
def proj(new_project, monkeypatch):
    monkeypatch.setenv("R3V_AUTHOR", "yi")
    monkeypatch.setenv("DCM_ACTIONS_INLINE", "1")  # (send at once, in the test's process)
    monkeypatch.setattr(livecheck, "open_set", lambda root: "")
    root = new_project()
    assert js("init", folder=root)[0] == 0
    assert js("commit", "-m", "First version\n\nthe drums", "--next", "new bridge", folder=root)[0] == 0
    write(root, "notes.txt", "more")
    assert js("commit", "-m", "Bass quieter", folder=root)[0] == 0
    js("tag", "HEAD", "Mix", folder=root)
    js("note", "HEAD", "kick too loud", folder=root)
    js("task", "done", "1", folder=root)
    return root


def test_data_json_has_the_published_fields_and_no_paths(proj):
    code, r = js("data", folder=proj)
    d = r["result"]
    assert code == 0 and d["format"] == "daw-commit/1" and d["song"]["name"] == "Song"
    assert [b["name"] for b in d["branches"]] == ["main"]
    newest, first = d["versions"]
    assert newest["title"] == "Bass quieter" and newest["tags"] == ["Mix"] and newest["note"] == "kick too loud"
    assert newest["tasks_done"] == ["new bridge"] and first["details"] == "the drums"
    assert set(newest) == set(["id", "short", "time", "author", "title", "details", "branch", "parents", "tags", "note",
                               "star", "hidden", "summary", "tasks_done"])
    assert d["tasks"][0]["text"] == "new bridge" and d["tasks"][0]["done"] is True
    assert proj not in json.dumps(d)  # (nothing about where it is on your computer)


def test_data_csv_and_markdown(proj, tmp_path):
    code, text, _ = run("data", "--format", "csv", folder=proj)
    rows = list(csv.DictReader(io.StringIO(text)))
    assert code == 0 and rows[0]["title"] == "Bass quieter" and rows[0]["tags"] == "Mix" and rows[0]["star"] == ""
    code, text, _ = run("data", "--format", "csv", "--table", "tasks", folder=proj)
    assert list(csv.DictReader(io.StringIO(text)))[0]["done"] == "yes"
    code, text, _ = run("data", "--format", "markdown", folder=proj)
    assert text.startswith("# Song\n") and "- [x] new bridge" in text and "### Bass quieter `Mix`" in text
    out = str(tmp_path / "song.md")
    code, r = js("data", "--format", "markdown", "-o", out, folder=proj)
    assert code == 0 and r["result"]["written"] == out and open(out, encoding="utf-8").read() == text


def _script(tmp_path, body: str) -> str:
    p = tmp_path / ("hook.cmd" if sys.platform == "win32" else "hook.sh")
    p.write_text(body)
    p.chmod(0o755)
    return str(p)


@pytest.mark.skipif(sys.platform == "win32", reason="a shell script")
def test_a_script_runs_on_its_events_with_the_event_on_stdin(proj, tmp_path):
    got = tmp_path / "got"
    got.mkdir()
    hook = _script(tmp_path, f'#!/bin/sh\ncat > "{got}/$DCM_EVENT.json"\npwd > "{got}/cwd"\n')
    code, r = js("action", "add", "--on", "version.saved", "--on", "task.done,milestone.tagged", "--run", hook,
                 "--name", "log it", folder=proj)
    assert code == 0 and r["result"]["action"]["on"] == ["version.saved", "milestone.tagged", "task.done"]
    write(proj, "notes.txt", "even more")
    js("commit", "-m", "Third", folder=proj)
    js("tag", "HEAD", "Master", folder=proj)
    js("task", "add", "vocals", folder=proj)  # (task.added: not asked for)
    js("task", "done", "2", folder=proj)
    js("task", "done", "2", folder=proj)  # (done already: no second event)
    assert sorted(os.listdir(got)) == ["cwd", "milestone.tagged.json", "task.done.json", "version.saved.json"]
    saved = json.loads((got / "version.saved.json").read_text())
    assert saved["event"] == "version.saved" and saved["how"] == "commit" and saved["version"]["title"] == "Third"
    assert saved["song"]["name"] == "Song" and saved["format"] == "daw-commit/1"
    assert json.loads((got / "milestone.tagged.json").read_text())["tag"] == "Master"
    assert json.loads((got / "task.done.json").read_text())["task"]["text"] == "vocals"
    assert os.path.realpath((got / "cwd").read_text().strip()) == os.path.realpath(proj)
    assert any("log it: ran" in line for line in js("action", folder=proj)[1]["result"]["log"])


class _Hook(http.server.BaseHTTPRequestHandler):
    got: list = []
    status = 200

    def do_POST(self):
        n = int(self.headers["Content-Length"])
        _Hook.got.append((self.headers["Content-Type"], json.loads(self.rfile.read(n))))
        self.send_response(_Hook.status)
        self.end_headers()

    def log_message(self, *a):
        pass


@pytest.fixture
def hook_server():
    _Hook.got, _Hook.status = [], 200
    srv = http.server.HTTPServer(("127.0.0.1", 0), _Hook)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}/hook"
    srv.shutdown()


def test_a_webhook_gets_the_event_and_is_tried_again(proj, hook_server):
    code, r = js("action", "add", "--on", "task.added", "--webhook", hook_server, folder=proj)
    assert code == 0
    js("task", "add", "vocals", folder=proj)
    kind, body = _Hook.got[-1]
    assert kind == "application/json" and body["event"] == "task.added" and body["task"]["text"] == "vocals"
    _Hook.status = 500
    js("task", "add", "drums", folder=proj)
    assert len(os.listdir(os.path.join(os.environ["DCM_CONFIG_DIR"], "outbox"))) == 1  # (kept, to try again)
    _Hook.status = 200
    acts.deliver()
    assert _Hook.got[-1][1]["task"]["text"] == "drums"
    assert os.listdir(os.path.join(os.environ["DCM_CONFIG_DIR"], "outbox")) == []
    code, r = js("action", "test", r["result"]["action"]["id"], folder=proj)
    assert code == 0 and r["result"]["ok"] is True and _Hook.got[-1][1]["test"] is True


def test_actions_are_per_project_kept_in_settings_and_removed(proj, new_project, hook_server):
    other = new_project("Other Project")
    js("init", folder=other)
    a = js("action", "add", "--on", "task.added", "--webhook", hook_server, folder=proj)[1]["result"]["action"]
    every = js("action", "add", "--on", "task.added", "--webhook", hook_server, "--all-projects",
               folder=proj)[1]["result"]["action"]
    assert [x["id"] for x in js("action", folder=other)[1]["result"]["actions"]] == [every["id"]]
    assert not os.path.exists(os.path.join(proj, ".r3v", "actions.json"))  # (never in the project)
    js("action", "remove", a["id"], folder=proj)
    js("action", "remove", every["id"], folder=proj)
    js("task", "add", "vocals", folder=proj)
    assert _Hook.got == []
    code, r = js("action", "remove", "a-nope", folder=proj)
    assert code != 0 and "no action" in r["error"]["message"]


def test_bad_actions_are_refused(proj, tmp_path):
    for args in (["--on", "explode", "--webhook", "https://x"], ["--on", "task.added"],
                 ["--on", "task.added", "--webhook", "ftp://x"], ["--on", "task.added", "--run", "hook.sh"],
                 ["--on", "task.added", "--run", "/x", "--webhook", "https://x"]):
        code, r = js("action", "add", *args, folder=proj)
        assert code != 0, args
    assert js("action", folder=proj)[1]["result"]["actions"] == []


def test_a_broken_action_never_stops_a_save(proj, tmp_path):
    hook = _script(tmp_path, "#!/bin/sh\nexit 3\n") if sys.platform != "win32" else None
    if hook:
        js("action", "add", "--on", "version.saved", "--run", hook, folder=proj)
    write(proj, "notes.txt", "again")
    code, r = js("commit", "-m", "Fourth", folder=proj)
    assert code == 0 and r["result"]["saved"]
    if hook:
        assert any("exit 3" in line for line in js("action", folder=proj)[1]["result"]["log"])
