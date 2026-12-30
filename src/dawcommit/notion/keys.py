"""The Notion connection's keys, in one private file in the app's settings
folder (``notion-key.json``, beside projects.json): readable by this
computer user only, never in a project, a song, an export or a log.

Not the system keychain: the plug-in isn't signed, so macOS would ask for
the password after every update (it ties a keychain entry to the exact
build that made it). A file needs no such prompt; the trade-off is that a
program running as you could read it, as it could read your other settings.

The file is written whole (to a temp file, then put in place), so another
engine reading it at the same time sees the old key or the new one, never
half of one. An engine with its own settings folder (DCM_CONFIG_DIR: tests,
a second copy while developing) has its own file, so it never reads the
real one.

The connection: ``kind`` (mcp or token), ``workspace`` (its name, to show),
and for mcp the ``client_id``, ``access_token``, ``refresh_token``,
``expires_at`` (epoch seconds), ``token_endpoint``, ``revocation_endpoint``
and ``connected_at``; for a token, ``token``.
"""

from __future__ import annotations

import json
import os
import stat
import sys

FILE = "notion-key.json"


def path() -> str:
    """Where the keys are kept."""
    from ..server.registry import config_dir

    return os.path.join(config_dir(), FILE)


def _private(p: str) -> None:
    """Makes the file readable and writable by its owner only (a Mac or
    Linux; on Windows the settings folder is the user's own already)."""
    if sys.platform == "win32":
        return
    try:
        if stat.S_IMODE(os.stat(p).st_mode) & 0o077:
            os.chmod(p, 0o600)
    except OSError:
        pass


def load() -> dict | None:
    """The connection, or None when not connected (or the file can't be read)."""
    p = path()
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    _private(p)  # (if something loosened it)
    return data if isinstance(data, dict) and data.get("kind") in ("mcp", "token") else None


def save(conn: dict) -> None:
    """Keeps the connection (replacing what was there), private to this user."""
    from ..store.store import write_atomic

    p = path()
    write_atomic(p, (json.dumps(conn, indent=1) + "\n").encode())  # (its temp file is made owner-only)
    _private(p)


def clear() -> None:
    """Forgets the connection."""
    try:
        os.remove(path())
    except FileNotFoundError:
        pass


def public(conn: dict | None) -> dict:
    """What can be shown about the connection: never a key."""
    if not conn:
        return {"connected": False}
    out = {"connected": True, "kind": conn["kind"], "workspace": conn.get("workspace", "")}
    if conn.get("connected_at"):
        out["connected_at"] = conn["connected_at"]
    if conn.get("renew_by"):
        out["renew_by"] = conn["renew_by"]  # (when Notion will ask to connect again)
    return out
