"""Connect with Notion, through Notion's MCP service: no secret and no
server of ours. DAW Commit registers itself with Notion on the spot
(dynamic client registration, ``token_endpoint_auth_method: none``), the
browser signs in on Notion's own page, and Notion sends it back to the
engine on 127.0.0.1 with a one-time code, swapped for a key with PKCE.

Keys last about 8 hours; ``fresh`` renews one before it runs out. Renewal
keys are used only once (Notion revokes the whole connection if an old one
is reused), so renewal is done by one process at a time, under a lock, and
the connection is read again after taking it.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import urllib.parse

from . import NotionError, keys, web

CLIENT_NAME = "DAW Commit"
EARLY = 120  # seconds: renew a key this long before it runs out
RENEW_DAYS = 180  # Notion asks to connect again after at most this long
PENDING_SECONDS = 15 * 60


def _meta() -> dict:
    status, headers, text = web.request("GET", web.base_mcp() + "/.well-known/oauth-authorization-server")
    if status != 200:
        raise web.fail(status, headers, text, "Notion's sign-in")
    try:
        m = json.loads(text)
        for k in ("authorization_endpoint", "token_endpoint", "registration_endpoint"):
            if not isinstance(m.get(k), str):
                raise ValueError(k)
        return m
    except ValueError as e:
        raise NotionError(f"Notion's sign-in answered something unexpected ({e})", "answer") from None


def _challenge(verifier: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()


def start(redirect_uri: str) -> tuple[str, dict]:
    """Starts connecting: registers with Notion for this redirect address.

    Args:
        redirect_uri: Where Notion sends the browser back (the engine's
            ``/notion/callback`` on 127.0.0.1).

    Returns:
        The address of Notion's sign-in page, for the browser, and what
        ``finish`` needs (kept only in the engine's memory: it holds the PKCE
        verifier).
    """
    meta = _meta()
    status, headers, text = web.request("POST", meta["registration_endpoint"], {
        "client_name": CLIENT_NAME, "redirect_uris": [redirect_uri],
        "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
        "token_endpoint_auth_method": "none"})
    if status >= 300:
        raise web.fail(status, headers, text, "registering with Notion")
    try:
        client_id = json.loads(text)["client_id"]
    except (ValueError, KeyError, TypeError):
        raise NotionError("Notion's registration answered something unexpected", "answer") from None
    verifier = secrets.token_urlsafe(64)
    state = secrets.token_urlsafe(24)
    url = meta["authorization_endpoint"] + "?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri,
        "code_challenge": _challenge(verifier), "code_challenge_method": "S256", "state": state,
        "resource": web.base_mcp() + "/mcp"})
    pending = {"client_id": client_id, "verifier": verifier, "state": state, "redirect_uri": redirect_uri,
               "token_endpoint": meta["token_endpoint"], "revocation_endpoint": meta.get("revocation_endpoint", ""),
               "started": time.time()}
    return url, pending


def finish(pending: dict | None, query: dict) -> dict:
    """Finishes connecting, from what Notion sent the browser back with.

    Args:
        pending: What ``start`` gave (None: no sign-in was started, or it was
            used already).
        query: The callback's query: ``code`` and ``state``, or ``error``.

    Returns:
        The connection (saved in the private key file).

    Raises:
        NotionError: refused (cancelled, a wrong or reused one-time value,
            too late), or Notion didn't give a key.
    """
    if not pending or time.time() - pending["started"] > PENDING_SECONDS:
        raise NotionError("this sign-in isn't current: click Connect with Notion again", "refused")
    if query.get("error"):
        raise NotionError("Notion wasn't connected (you clicked Cancel, or Notion said no)", "refused")
    if not hmac.compare_digest(str(query.get("state", "")), pending["state"]) or not query.get("code"):
        raise NotionError("this sign-in didn't come from DAW Commit's: click Connect with Notion again", "refused")
    status, headers, text = web.request("POST", pending["token_endpoint"], {
        "grant_type": "authorization_code", "code": query["code"], "redirect_uri": pending["redirect_uri"],
        "client_id": pending["client_id"], "code_verifier": pending["verifier"], "resource": web.base_mcp() + "/mcp"},
        form=True)
    if status >= 300:
        raise web.fail(status, headers, text, "signing in to Notion")
    now = time.time()
    conn = {"kind": "mcp", "workspace": "", "client_id": pending["client_id"],
            "token_endpoint": pending["token_endpoint"], "revocation_endpoint": pending["revocation_endpoint"],
            "connected_at": int(now), "renew_by": int(now + RENEW_DAYS * 86400), **_tokens(text, now)}
    keys.save(conn)
    return conn


def _tokens(text: str, now: float) -> dict:
    try:
        t = json.loads(text)
        out = {"access_token": t["access_token"], "expires_at": int(now + float(t.get("expires_in") or 3600))}
    except (ValueError, KeyError, TypeError):
        raise NotionError("Notion didn't give a key", "answer") from None
    if t.get("refresh_token"):
        out["refresh_token"] = t["refresh_token"]
    return out


def _lock_path() -> str:
    from ..server.registry import config_dir

    os.makedirs(config_dir(), exist_ok=True)
    return os.path.join(config_dir(), "notion.lock")


def fresh(force: bool = False) -> dict:
    """The connection with a key that's good for a while yet, renewed when
    it's about to run out (or ``force``: Notion said it isn't good).

    Raises:
        NotionError: signed_out when not connected, or when Notion won't
            renew it (connect again).
    """
    conn = keys.load()
    if not conn:
        raise NotionError("Notion isn't connected", "signed_out")
    if conn["kind"] != "mcp" or (not force and conn.get("expires_at", 0) - EARLY > time.time()):
        return conn
    from ..platform import flock

    seen = conn.get("access_token")
    unlock = flock.lock(_lock_path(), 60)
    try:
        conn = keys.load()  # (another process may have renewed it meanwhile)
        if not conn:
            raise NotionError("Notion isn't connected", "signed_out")
        if conn.get("access_token") != seen or (not force and conn.get("expires_at", 0) - EARLY > time.time()):
            return conn
        if not conn.get("refresh_token"):
            raise NotionError("Notion needs you to connect again", "signed_out")
        status, headers, text = web.request("POST", conn["token_endpoint"], {
            "grant_type": "refresh_token", "refresh_token": conn["refresh_token"], "client_id": conn["client_id"],
            "resource": web.base_mcp() + "/mcp"}, form=True)
        if status in (400, 401):  # (renewal refused: the connection is over)
            raise NotionError("Notion needs you to connect again", "signed_out")
        if status >= 300:
            raise web.fail(status, headers, text, "renewing the Notion key")
        conn.update(_tokens(text, time.time()))
        keys.save(conn)
        return conn
    finally:
        unlock()


def revoke(conn: dict) -> None:
    """Tells Notion to forget the connection's keys (best effort: offline is fine)."""
    url = conn.get("revocation_endpoint") or (conn.get("token_endpoint", "").rsplit("/", 1)[0] + "/revoke"
                                              if conn.get("token_endpoint") else "")
    if conn.get("kind") != "mcp" or not url:
        return
    for kind in ("refresh_token", "access_token"):
        if conn.get(kind):
            try:
                web.request("POST", url, {"token": conn[kind], "token_type_hint": kind,
                                          "client_id": conn.get("client_id", "")}, form=True)
            except NotionError:
                pass
