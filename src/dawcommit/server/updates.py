"""Whether a newer DAW Commit is out: only when the user turned it on.

Off unless ``check_updates`` is on in the settings. Then it asks GitHub for
the latest release at most once a day (the answer is kept in the settings
folder's ``updates.json``), sends nothing about the user or their songs,
and gives up after a few seconds: a check that fails or is slow only means
no note is shown, never a stuck window.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.request

from .. import __version__
from ..store.store import write_atomic
from . import settings
from .registry import config_dir

LATEST = "https://api.github.com/repos/creekynanerlings-ent/daw-commit/releases/latest"
RELEASES = "https://github.com/creekynanerlings-ent/daw-commit/releases"
FILE = "updates.json"
EVERY = 24 * 3600  # (seconds between checks)
TIMEOUT = 4.0


def _version(text: str) -> tuple[int, ...] | None:
    """(0, 2, 0) from "v0.2.0" or "0.2.0"; None when it isn't a version."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", str(text).strip())
    return tuple(int(x) for x in m.groups()) if m else None


def newer(latest: str, current: str = __version__) -> bool:
    """Whether latest is a later version than current."""
    a, b = _version(latest), _version(current)
    return a is not None and b is not None and a > b


def _cached() -> dict:
    try:
        with open(os.path.join(config_dir(), FILE), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _fetch() -> dict:
    """The latest release's tag and page, from GitHub."""
    req = urllib.request.Request(LATEST, headers={"Accept": "application/vnd.github+json",
                                                  "User-Agent": "DAW-Commit-update-check"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # noqa: S310 - a fixed https address
        d = json.load(r)
    tag = str(d.get("tag_name", ""))
    url = str(d.get("html_url", "")) or RELEASES
    if not url.startswith("https://github.com/"):
        url = RELEASES
    return {"latest": tag.removeprefix("v"), "url": url}


def check(now: float | None = None, fetch=None) -> dict:
    """{"enabled", "current", and when on: "latest", "url", "newer"}.

    ``latest`` is "" when GitHub couldn't be asked (and no earlier answer is kept).
    fetch asks GitHub (_fetch, looked up when called, so tests can stand in for it).
    """
    fetch = fetch or _fetch
    out: dict = {"enabled": settings.load()["check_updates"], "current": __version__}
    if not out["enabled"]:
        return out
    now = time.time() if now is None else now
    c = _cached()
    if not (isinstance(c.get("checked_at"), (int, float)) and now - c["checked_at"] < EVERY and c.get("latest")):
        try:
            c = {**fetch(), "checked_at": now}
            os.makedirs(config_dir(), exist_ok=True)
            write_atomic(os.path.join(config_dir(), FILE), (json.dumps(c) + "\n").encode())
        except (OSError, ValueError):
            c = {k: v for k, v in c.items() if k in ("latest", "url")}  # (an earlier answer, if any)
    latest = str(c.get("latest", ""))
    return {**out, "latest": latest, "url": str(c.get("url") or RELEASES), "newer": newer(latest)}
