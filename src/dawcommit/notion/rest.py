"""Notion through its regular API, with a personal access token (Advanced:
for anyone who'd rather not use Connect with Notion). The token acts as
you, so no pages need sharing. Same operations as mcp.py.

Creating the Music Projects template isn't offered this way: Notion's API
can't make status columns of your own, so DAW Commit asks you to Connect
with Notion, or duplicate the template yourself.
"""

from __future__ import annotations

import json
import time

from . import NotionError, web
from .backend import Backend, norm_id

VERSION = "2025-09-03"
TRIES = 4
MAX_WAIT = 30
GROUPS = {"to-do": "to_do", "to_do": "to_do", "in progress": "in_progress", "in_progress": "in_progress",
          "complete": "complete"}


def _text(rt) -> str:
    return "".join(x.get("plain_text") or (x.get("text") or {}).get("content", "") for x in (rt or []))


class Rest(Backend):
    """Notion through its regular API, with a personal access token."""
    kind = "token"

    def __init__(self, conn: dict) -> None:
        self.token = conn["token"]

    def _call(self, method: str, path: str, body=None) -> dict:
        for attempt in range(TRIES):
            status, headers, text = web.request(method, web.base_api() + path, body, {
                "Authorization": "Bearer " + self.token, "Notion-Version": VERSION})
            if status == 429 and attempt < TRIES - 1:
                time.sleep(min(MAX_WAIT, float(headers.get("retry-after") or 1)))
                continue
            if status >= 300:
                raise web.fail(status, headers, text, path.split("?")[0])
            try:
                return json.loads(text)
            except ValueError:
                raise NotionError(f"{path}: Notion's answer wasn't readable", "answer") from None
        raise NotionError("Notion is busy: try again in a minute", "rate_limited", MAX_WAIT)

    def workspace(self) -> str:
        """See Backend."""
        me = self._call("GET", "/v1/users/me")
        return str((me.get("bot") or {}).get("workspace_name") or me.get("name") or "")

    def find_sources(self, title: str) -> list[str]:
        """See Backend."""
        j = self._call("POST", "/v1/search", {"query": title, "filter": {"property": "object", "value": "data_source"},
                                              "page_size": 20})
        out = []
        for r in j.get("results", []):
            name = _text(r.get("title")) or _text((r.get("database_parent") or {}).get("title"))
            if name.strip().casefold() == title.strip().casefold():
                out.append(norm_id(r["id"]))
        return out

    def schema(self, ds: str) -> dict:
        """See Backend."""
        j = self._call("GET", f"/v1/data_sources/{ds}")
        props = {}
        for name, p in (j.get("properties") or {}).items():
            t = p.get("type", "")
            q: dict = {"type": {"rich_text": "text"}.get(t, t)}
            if t == "status":
                opts = {o["id"]: o["name"] for o in (p.get("status") or {}).get("options", [])}
                q["groups"] = {GROUPS.get(g.get("name", "").casefold(), g.get("name", "")):
                               [opts[i] for i in g.get("option_ids", []) if i in opts]
                               for g in (p.get("status") or {}).get("groups", [])}
                q["options"] = list(opts.values())
            elif t in ("select", "multi_select"):
                q["options"] = [o["name"] for o in (p.get(t) or {}).get("options", [])]
                q["colors"] = {o["name"]: o.get("color") or "default" for o in (p.get(t) or {}).get("options", [])}
            props[name] = q
        return {"id": ds, "title": _text(j.get("title")), "props": props}

    def rows(self, ds: str, relation: str = "", page: str = "", limit: int = 2000) -> list[dict]:
        """See Backend."""
        body: dict = {"page_size": 100}
        if relation and page:
            body["filter"] = {"property": relation, "relation": {"contains": page}}
        out: list[dict] = []
        while len(out) < limit:
            j = self._call("POST", f"/v1/data_sources/{ds}/query", body)
            for r in j.get("results", []):
                out.append({"id": norm_id(r["id"]), "props": {n: _read(p) for n, p in (r.get("properties") or {}).items()}})
            if not j.get("has_more") or not j.get("next_cursor"):
                break
            body["start_cursor"] = j["next_cursor"]
        return out[:limit]

    def create_page(self, ds: str, props: dict, schema: dict, icon: str = "") -> str:
        """See Backend."""
        body: dict = {"parent": {"type": "data_source_id", "data_source_id": ds}, "properties": _write(props, schema)}
        if icon and not icon.startswith("icons/"):  # (an emoji; Notion's own icons are only named through MCP)
            body["icon"] = {"type": "emoji", "emoji": icon}
        j = self._call("POST", "/v1/pages", body)
        return norm_id(j["id"])

    def update_page(self, page: str, props: dict, schema: dict) -> None:
        """See Backend."""
        self._call("PATCH", f"/v1/pages/{page}", {"properties": _write(props, schema)})

    def add_option(self, ds: str, prop: str, name: str, color: str, schema: dict) -> None:
        """See Backend (the options there are listed again, so none is lost)."""
        if "," in name:
            raise NotionError("Notion's option names can't have a comma", "refused")
        q = schema["props"][prop]
        opts = list(q.get("options") or [])
        colors = q.get("colors") or {}
        listed = [{"name": n, "color": colors.get(n) or "default"} for n in opts] + [{"name": name, "color": color}]
        self._call("PATCH", f"/v1/data_sources/{ds}", {"properties": {prop: {"select": {"options": listed}}}})
        q["options"] = [*opts, name]
        q.setdefault("colors", {})[name] = color

    def comment(self, page: str, text: str) -> None:
        """See Backend."""
        self._call("POST", "/v1/comments", {"parent": {"page_id": page},
                                            "rich_text": [{"type": "text", "text": {"content": text[:2000]}}]})

    def comments(self, page: str) -> list[str]:
        """See Backend."""
        j = self._call("GET", f"/v1/comments?block_id={page}&page_size=100")
        return ["".join(x.get("plain_text", "") for x in c.get("rich_text", [])) for c in j.get("results", [])]

    def create_root(self, title: str, icon: str) -> str:
        """See Backend."""
        raise NotionError("with a token, DAW Commit can't make the Music Projects template: use Connect with Notion, "
                          "or duplicate the template into your workspace", "refused")

    def create_database(self, parent: str, title: str, columns: list[dict], sources: dict[str, str]) -> str:
        """See Backend."""
        return self.create_root(title, "")


def _read(p: dict):
    t = p.get("type")
    v = p.get(t)
    if t in ("title", "rich_text"):
        return _text(v)
    if t in ("status", "select"):
        return (v or {}).get("name", "")
    if t == "multi_select":
        return [o.get("name", "") for o in v or []]
    if t == "relation":
        return [norm_id(r["id"]) for r in v or []]
    if t == "checkbox":
        return bool(v)
    if t == "date":
        return (v or {}).get("start", "")
    return v if isinstance(v, (str, int, float)) else ""


def _write(props: dict, schema: dict) -> dict:
    out: dict = {}
    for k, v in props.items():
        t = schema["props"].get(k, {}).get("type", "text")
        if t == "title":
            out[k] = {"title": [{"type": "text", "text": {"content": str(v)}}]}
        elif t == "text":
            out[k] = {"rich_text": [{"type": "text", "text": {"content": str(v)}}]}
        elif t in ("status", "select"):
            out[k] = {t: {"name": v} if v else None}
        elif t == "multi_select":
            out[k] = {"multi_select": [{"name": x} for x in v]}
        elif t == "relation":
            out[k] = {"relation": [{"id": x} for x in v]}
        elif t == "date":
            out[k] = {"date": {"start": v} if v else None}
        elif t == "checkbox":
            out[k] = {"checkbox": bool(v)}
    return out
