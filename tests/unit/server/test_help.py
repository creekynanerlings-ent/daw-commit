"""The problem report, the optional update check, and the pages the window may open."""

from __future__ import annotations

import json
import os
import urllib.error

import pytest

from dawcommit import __version__
from dawcommit.server import app as appmod
from dawcommit.server import report, settings, updates

from .test_app import Client, server  # noqa: F401 - the fixture


@pytest.fixture
def client(server):  # noqa: F811
    return Client(server)


def test_a_report_leaves_out_paths_keys_tokens_and_addresses(monkeypatch, tmp_path):
    home = os.path.expanduser("~")
    user = os.path.basename(home)
    log = tmp_path / "engine.log"
    log.write_text("\n".join([
        "DAW Commit at http://127.0.0.1:8765/#t=abcDEF123_xyz  (Ctrl+C to stop)",
        f"opened {home}/Music/My Song Project/My Song.als for {user}",
        'POST /notion/callback?code=s3cr3tcode&state=0123abcd HTTP/1.1',
        '{"access_token": "eyJhbGciOiJIUzI1NiJ9.payload", "refresh_token": "r-123"}',
        "Authorization: Bearer ntn_1234567890abcdef",
        "secret_AbCdEfGhIjKlMnOp from sam.smith@example.com",
        "x" * 10 + " " + "A1b2C3d4" * 6,
    ]) + "\n")
    monkeypatch.setattr(report, "log_file", lambda: str(log))
    monkeypatch.setattr(report, "live_versions", lambda: ["Ableton Live 12 Suite 12.3.1"])
    text = report.build(notion_connected=True)
    assert f"DAW Commit: {__version__}" in text and "Ableton Live 12 Suite 12.3.1" in text
    assert "Notion: connected" in text
    for secret in ("abcDEF123_xyz", home, "s3cr3tcode", "0123abcd", "eyJhbGci", "r-123", "ntn_1234567890abcdef",
                   "secret_AbCdEfGhIjKlMnOp", "sam.smith@example.com", "A1b2C3d4" * 6):
        assert secret not in text, secret
    assert "~/Music/My Song Project/My Song.als" in text  # (the song's own folder stays: it says what happened)
    if len(user) > 2:
        assert f"for {user}" not in text


def test_a_report_without_a_log_says_so(monkeypatch, tmp_path):
    monkeypatch.setattr(report, "log_file", lambda: str(tmp_path / "none.log"))
    monkeypatch.setattr(report, "live_versions", lambda: [])
    text = report.build()
    assert "Live: not running" in text and "empty or not found" in text and "Notion" not in text


def test_the_report_endpoint_gives_text_and_never_a_key(client, monkeypatch, tmp_path):
    monkeypatch.setattr(report, "log_file", lambda: str(tmp_path / "none.log"))
    status, r = client.get("/api/report")
    assert status == 200 and r["result"]["text"].startswith("DAW Commit problem report")
    assert "Notion: not connected" in r["result"]["text"]


def test_updates_are_off_unless_turned_on_and_never_asked_then():
    asked = []
    r = updates.check(fetch=lambda: asked.append(1) or {"latest": "9.0.0", "url": updates.RELEASES})
    assert r == {"enabled": False, "current": __version__} and asked == []
    assert settings.load()["check_updates"] is False


def test_updates_ask_github_at_most_once_a_day_and_survive_a_failure():
    settings.save(check_updates=True)
    asked = []

    def fetch():
        asked.append(1)
        return {"latest": "9.0.0", "url": updates.RELEASES + "/tag/v9.0.0"}

    r = updates.check(now=1000.0, fetch=fetch)
    assert r["newer"] and r["latest"] == "9.0.0" and r["url"].endswith("/tag/v9.0.0") and asked == [1]
    assert updates.check(now=1000.0 + 3600, fetch=fetch)["newer"] and asked == [1]  # (kept for a day)

    def down():
        raise urllib.error.URLError("offline")

    r = updates.check(now=1000.0 + 2 * updates.EVERY, fetch=down)
    assert r["latest"] == "9.0.0" and r["newer"]  # (the earlier answer, not an error)


def test_no_answer_and_an_older_or_same_release_are_not_newer(tmp_path):
    settings.save(check_updates=True)

    def down():
        raise OSError("no network")

    assert updates.check(now=1.0, fetch=down) == {"enabled": True, "current": __version__, "latest": "",
                                                  "url": updates.RELEASES, "newer": False}
    assert not updates.newer(__version__) and not updates.newer("0.0.1") and not updates.newer("not a version")
    assert updates.newer("v99.0.0")


def test_settings_turn_the_check_on_and_off(client):
    assert client.req("PUT", "/api/settings", {"check_updates": True})[1]["result"]["check_updates"] is True
    assert client.get("/api/update")[1]["result"]["enabled"] is True
    assert client.req("PUT", "/api/settings", {"check_updates": False})[1]["result"]["check_updates"] is False


def test_the_window_opens_only_its_own_pages(client, monkeypatch):
    opened = []
    monkeypatch.setattr(appmod, "_open_url", opened.append)
    for name in ("guide", "issue", "privacy"):
        assert client.post("/api/open-link", {"name": name})[0] == 200
    assert all(u.startswith(appmod.REPO + "/") for u in opened) and "bug_report.yml" in opened[1]
    assert client.post("/api/open-link", {"name": "https://example.com"})[0] == 400 and len(opened) == 3
    settings.save(check_updates=True)
    with open(os.path.join(os.environ["DCM_CONFIG_DIR"], updates.FILE), "w") as f:
        json.dump({"latest": "9.0.0", "url": "https://evil.example/x", "checked_at": 9e18}, f)
    client.post("/api/open-link", {"name": "release"})
    assert opened[-1] == updates.RELEASES  # (a stored address elsewhere is never opened)


def test_the_guide_opens_at_a_section_and_nothing_else(client, monkeypatch):
    opened = []
    monkeypatch.setattr(appmod, "_open_url", opened.append)
    assert client.post("/api/open-link", {"name": "guide", "section": "answer-live-when-it-closes-your-song"})[0] == 200
    assert opened == [appmod.LINKS["guide"] + "#answer-live-when-it-closes-your-song"]
    for bad in ("x/../../y", "https://evil.example", "a b", "#x", "A" * 3):
        assert client.post("/api/open-link", {"name": "guide", "section": bad})[0] == 400
    client.post("/api/open-link", {"name": "issue", "section": "x"})
    assert "#" not in opened[-1]  # (only the guide takes one)
    assert len(opened) == 2
