"""Calls to Notion over HTTPS, with Notion's errors turned into NotionError.
Nothing here ever logs or repeats a key."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

from .. import __version__
from . import NotionError

TIMEOUT = 30
AGENT = f"DAW-Commit/{__version__}"


def base_mcp() -> str:
    """Notion's MCP service (DCM_NOTION_MCP: a test's fake one)."""
    return os.environ.get("DCM_NOTION_MCP", "https://mcp.notion.com").rstrip("/")


def base_api() -> str:
    """Notion's regular API (DCM_NOTION_API: a test's fake one)."""
    return os.environ.get("DCM_NOTION_API", "https://api.notion.com").rstrip("/")


def request(method: str, url: str, body=None, headers: dict | None = None, form: bool = False) -> tuple[int, dict, str]:
    """One request. Answers (status, headers, text); 4xx and 5xx are answers
    too, for the caller to read. Raises NotionError(offline) when Notion
    can't be reached at all."""
    data = None
    h = {"User-Agent": AGENT, **(headers or {})}
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode()
            h.setdefault("Content-Type", "application/x-www-form-urlencoded")
        else:
            data = json.dumps(body).encode()
            h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data, h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # noqa: S310
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, ValueError):
        raise NotionError("can't reach Notion: are you online? Changes wait and go when it can be reached", "offline") from None


def fail(status: int, headers: dict, text: str, what: str) -> NotionError:
    """The NotionError for an answer that wasn't a success."""
    msg = ""
    try:
        j = json.loads(text)
        msg = j.get("message") or j.get("error_description") or j.get("error") or ""
    except (ValueError, AttributeError):
        pass
    msg = str(msg)[:300]
    if status == 401:
        return NotionError("Notion signed DAW Commit out: connect again", "signed_out")
    if status == 429:
        try:
            wait = float(headers.get("retry-after") or 1)
        except ValueError:
            wait = 1.0
        return NotionError("Notion asked to slow down", "rate_limited", wait)
    if status == 404:
        return NotionError(f"{what}: not found in Notion" + (f" ({msg})" if msg else ""), "not_found")
    if status in (400, 403, 409):
        return NotionError(f"{what}: Notion refused" + (f" ({msg})" if msg else ""), "refused")
    return NotionError(f"{what}: Notion answered {status}" + (f" ({msg})" if msg else ""), "offline")
