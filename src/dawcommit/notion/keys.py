"""The Notion connection's keys, in the system's keychain (Keychain on a
Mac, Credential Manager on Windows): never in a project, a file of ours or
a log. One connection per computer user, kept under "DAW Commit" /
"notion". An engine run with its own settings folder (DCM_CONFIG_DIR: tests,
a second copy while developing) keeps its own entry instead, so it never
reads the real one (which would make the system ask for the password).

The connection: ``kind`` (mcp or token), ``workspace`` (its name, to show),
and for mcp the ``client_id``, ``access_token``, ``refresh_token``,
``expires_at`` (epoch seconds), ``token_endpoint``, ``revocation_endpoint``
and ``connected_at``; for a token, ``token``.
"""

from __future__ import annotations

import hashlib
import json
import os

SERVICE = "DAW Commit"


def _name() -> str:
    """The keychain entry's name: "notion", or one of its own for an engine
    with its own settings folder."""
    own = os.environ.get("DCM_CONFIG_DIR", "")
    if not own:
        return "notion"
    return "notion-" + hashlib.sha256(os.path.realpath(own).encode()).hexdigest()[:12]


def _kr():
    import keyring  # (loaded only when Notion is used)

    return keyring


def load() -> dict | None:
    """The connection, or None when not connected (or the keychain can't be read)."""
    try:
        raw = _kr().get_password(SERVICE, _name())
    except Exception:  # noqa: BLE001  (no keychain: not connected)
        return None
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    return data if isinstance(data, dict) and data.get("kind") in ("mcp", "token") else None


def save(conn: dict) -> None:
    """Keeps the connection in the keychain (replacing what was there)."""
    _kr().set_password(SERVICE, _name(), json.dumps(conn))


def clear() -> None:
    """Forgets the connection."""
    try:
        _kr().delete_password(SERVICE, _name())
    except Exception:  # noqa: BLE001  (nothing there)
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
