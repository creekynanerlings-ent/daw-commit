"""Connect with Notion from the window: the engine starts the sign-in, and
Notion sends the browser back to the engine's /notion/callback."""

from __future__ import annotations

import urllib.parse

from dawcommit.notion import keys

from ..server.test_app import Client, server  # noqa: F401  (the fixture)
from .conftest import allow
from .fake import music_projects


def test_connect_from_the_window_then_link(fake, server, new_project, monkeypatch):  # noqa: F811
    monkeypatch.setenv("R3V_AUTHOR", "sam")
    c = Client(server)
    status, r = c.get("/api/notion")
    assert status == 200 and r["result"]["connection"] == {"connected": False}
    status, r = c.post("/api/notion/connect", {})
    assert status == 200
    url = r["result"]["url"]
    assert urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["redirect_uri"] == [
        f"http://127.0.0.1:{server}/notion/callback"]
    back = allow(url)
    status, page = c.get("/notion/callback", **back)
    assert status == 200 and b"connected to Sam&#x27;s Studio" in page
    status, page = c.get("/notion/callback", **back)  # (used once)
    assert b"ran out" in page and b"Connect with Notion again" in page
    status, r = c.get("/api/notion")
    assert r["result"]["connection"]["workspace"] == "Sam's Studio" and "token" not in str(r)
    songs, tasks = music_projects(fake.store)
    root = new_project()
    assert c.post("/api/projects", {"path": root, "init": True})[0] == 200
    status, r = c.post("/api/notion/template", {"project": root})
    assert status == 200 and r["result"]["found"] and r["result"]["songs"] == songs
    status, r = c.post("/api/notion/link", {"project": root, "create": True})
    assert status == 200, r
    assert r["result"]["link"]["title"] == "SONG"
    status, r = c.post("/api/notion/disconnect", {})
    assert status == 200 and keys.load() is None


def test_a_token_notion_refuses_is_said(fake, server):  # noqa: F811
    c = Client(server)
    status, r = c.post("/api/notion/token", {"token": "not a token"})
    assert status == 400 and r["error"]["code"] == "notion_refused"
