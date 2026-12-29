"""The Notion connection's keys, in the system's keychain (Keychain on a
Mac, Credential Manager on Windows): never in a project, a file of ours or
a log. One connection per computer user.

The connection: ``kind`` (mcp or token), ``workspace`` (its name, to show),
and for mcp the ``client_id``, ``access_token``, ``refresh_token``,
``expires_at`` (epoch seconds), ``token_endpoint``, ``revocation_endpoint``
and ``connected_at``; for a token, ``token``.
"""

from __future__ import annotations

import json

SERVICE = "DAW Commit"
NAME = "notion"


def _kr():
    import keyring  # (loaded only when Notion is used)

    return keyring


def load() -> dict | None:
    """The connection, or None when not connected (or the keychain can't be read)."""
    try:
        raw = _kr().get_password(SERVICE, NAME)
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
    _kr().set_password(SERVICE, NAME, json.dumps(conn))


def clear() -> None:
    """Forgets the connection."""
    try:
        _kr().delete_password(SERVICE, NAME)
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
