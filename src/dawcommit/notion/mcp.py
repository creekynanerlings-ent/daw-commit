"""Notion through its MCP service (Streamable HTTP, JSON-RPC): the tools
DAW Commit uses are notion-get-self, notion-search, notion-fetch,
notion-query-data-sources (rows mode: no SQL quota), notion-create-pages,
notion-update-page, notion-create-comment and notion-create-database.

Everything that reads Notion's answers is here, so a change on Notion's side
is fixed in one place; tests/unit/notion checks it against recorded answers.
"""

from __future__ import annotations

import json
import re
import time

from .. import __version__
from . import NotionError, oauth, web
from .backend import Backend, ids_in, norm_id, value

PROTOCOL = "2025-06-18"
TRIES = 4
MAX_WAIT = 30


class Mcp(Backend):
    """Notion through its MCP service."""
    kind = "mcp"

    def __init__(self) -> None:
        self.session = ""
        self.n = 0

    # --- the wire ---

    def _rpc(self, method: str, params: dict | None = None, notify: bool = False):
        url = web.base_mcp() + "/mcp"
        renewed = False
        for attempt in range(TRIES):
            conn = oauth.fresh()
            h = {"Authorization": "Bearer " + conn["access_token"], "Accept": "application/json, text/event-stream",
                 "MCP-Protocol-Version": PROTOCOL}
            if self.session:
                h["Mcp-Session-Id"] = self.session
            msg: dict = {"jsonrpc": "2.0", "method": method, "params": params or {}}
            if not notify:
                self.n += 1
                msg["id"] = self.n
            status, headers, text = web.request("POST", url, msg, h)
            if status == 401 and not renewed:
                oauth.fresh(force=True)
                renewed = True
                continue
            if status == 404 and self.session and method != "initialize":  # (the session ended: start another)
                self.session = ""
                self._start()
                continue
            if status == 429 and attempt < TRIES - 1:
                time.sleep(min(MAX_WAIT, float(headers.get("retry-after") or 1)))
                continue
            if status >= 300:
                raise web.fail(status, headers, text, method)
            self.session = self.session or headers.get("mcp-session-id", "")
            if notify:
                return None
            return _reply(text, headers, msg["id"], method)
        raise NotionError("Notion is busy: try again in a minute", "rate_limited", MAX_WAIT)

    def _start(self) -> None:
        self._rpc("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                                 "clientInfo": {"name": "daw-commit", "version": __version__}})
        self._rpc("notifications/initialized", notify=True)

    def call(self, tool: str, args: dict) -> str:
        """Calls a tool; its text. NotionError when it says it failed."""
        if not self.session:
            self._start()
        for attempt in range(TRIES):
            r = self._rpc("tools/call", {"name": tool, "arguments": args})
            if "error" in r:
                raise NotionError(f"{tool}: {str(r['error'].get('message', r['error']))[:300]}", "refused")
            res = r.get("result") or {}
            text = "\n".join(c.get("text", "") for c in res.get("content", []) if isinstance(c, dict))
            if not text and res.get("structuredContent") is not None:
                text = json.dumps(res["structuredContent"])
            if res.get("isError"):
                wait = _rate_limited(text)
                if wait is not None and attempt < TRIES - 1:
                    time.sleep(min(MAX_WAIT, wait))
                    continue
                raise NotionError(f"{tool}: {text[:300]}", "rate_limited" if wait is not None else "refused",
                                  wait or 0)
            return text
        raise NotionError("Notion is busy: try again in a minute", "rate_limited", MAX_WAIT)

    # --- what DAW Commit asks ---

    def workspace(self) -> str:
        """See Backend."""
        j = _json(self.call("notion-get-self", {}))
        if isinstance(j, dict):
            w = j.get("workspace")
            if isinstance(w, dict) and w.get("name"):
                return str(w["name"])
            for k in ("workspace_name", "workspaceName"):
                if j.get(k):
                    return str(j[k])
        return ""

    def find_sources(self, title: str) -> list[str]:
        """See Backend."""
        j = _json(self.call("notion-search", {"query": title, "page_size": 10, "max_highlight_length": 0}))
        found: list[str] = []
        for r in (j.get("results", []) if isinstance(j, dict) else []):
            if r.get("type") != "database" or str(r.get("title", "")).strip().casefold() != title.strip().casefold():
                continue
            text = _inner(self.call("notion-fetch", {"id": r["id"]}))
            for ds in re.findall(r"collection://([0-9a-fA-F-]{32,36})", text):
                i = norm_id(ds)
                if i not in found:
                    found.append(i)
        return found

    def schema(self, ds: str) -> dict:
        """See Backend."""
        text = _inner(self.call("notion-fetch", {"id": "collection://" + ds}))
        m = re.search(r"<data-source-state>\s*(.*?)\s*</data-source-state>", text, re.S)
        if not m:
            raise NotionError("Notion's description of the database wasn't readable", "answer")
        try:
            state = json.loads(m.group(1))
        except ValueError:
            raise NotionError("Notion's description of the database wasn't readable", "answer") from None
        props = {}
        for name, p in (state.get("schema") or {}).items():
            t = p.get("type", "")
            q: dict = {"type": t}
            if t == "status":
                q["groups"] = {g: [o.get("name") for o in opts] for g, opts in (p.get("groups") or {}).items()}
                q["options"] = [n for opts in q["groups"].values() for n in opts]
            elif t in ("select", "multi_select"):
                q["options"] = [o.get("name") if isinstance(o, dict) else str(o) for o in (p.get("options") or [])]
            props[name] = q
        return {"id": ds, "title": state.get("name", ""), "props": props}

    def rows(self, ds: str, relation: str = "", page: str = "", limit: int = 2000) -> list[dict]:
        """See Backend."""
        data: dict = {"mode": "rows", "data_source_url": "collection://" + ds, "limit": 100}
        if relation and page:
            data["filter"] = {"type": "group", "operator": "and", "filters": [
                {"type": "property", "property": relation, "propertyType": "relation", "operator": "relation_contains",
                 # (the page's address: Notion refuses its bare id here, "Cannot apply the filter")
                 "value": {"type": "exact", "value": "https://app.notion.com/p/" + norm_id(page).replace("-", "")}}]}
        schema = self.schema(ds)
        out: list[dict] = []
        while len(out) < limit:
            j = _json(self.call("notion-query-data-sources", {"data": data}))
            if not isinstance(j, dict):
                raise NotionError("Notion's rows weren't readable", "answer")
            for r in j.get("results", []):
                try:
                    id = norm_id(str(r.get("url") or r.get("id") or ""))
                except NotionError:
                    continue
                out.append({"id": id, "props": {n: value(p, r.get(n)) for n, p in schema["props"].items() if n in r}})
            cursor = j.get("next_cursor")
            if not j.get("has_more") or not cursor:
                break
            data["start_cursor"] = cursor
        return out[:limit]

    def create_page(self, ds: str, props: dict, schema: dict, icon: str = "") -> str:
        """See Backend."""
        page: dict = {"properties": _props(props), **({"icon": icon} if icon else {})}
        text = self.call("notion-create-pages", {"parent": {"type": "data_source_id", "data_source_id": ds},
                                                 "pages": [page], "allow_async": False})
        return _new_id(text, exclude=ds)

    def update_page(self, page: str, props: dict, schema: dict) -> None:
        """See Backend."""
        self.call("notion-update-page", {"page_id": page, "command": "update_properties", "properties": _props(props),
                                         "allow_async": False})

    def comment(self, page: str, text: str) -> None:
        """See Backend."""
        self.call("notion-create-comment", {"page_id": page, "markdown": text})

    def create_root(self, title: str, icon: str) -> str:
        """See Backend."""
        text = self.call("notion-create-pages", {"pages": [{"properties": {"title": title}, "icon": icon}],
                                                 "allow_async": False})
        return _new_id(text)

    def create_database(self, parent: str, title: str, columns: list[dict], sources: dict[str, str]) -> str:
        """See Backend."""
        text = self.call("notion-create-database", {"parent": {"type": "page_id", "page_id": parent}, "title": title,
                                                    "is_inline": True, "schema": ddl(title, columns, sources)})
        m = re.findall(r"collection://([0-9a-fA-F-]{32,36})", text)
        if not m:
            raise NotionError("Notion made the database but didn't say its id", "answer")
        return norm_id(m[0])


    def alter(self, ds: str, statements: list[str]) -> None:
        """See Backend."""
        if statements:
            self.call("notion-update-data-source", {"data_source_id": ds, "statements": "; ".join(statements)})

    def create_view(self, ds: str, kind: str, name: str, configure: str) -> None:
        """See Backend."""
        text = _inner(self.call("notion-fetch", {"id": "collection://" + ds}))
        m = re.search(r'database-url="[^"]*?([0-9a-f]{32})', text)  # (a view goes on the database, not its source)
        if not m:
            raise NotionError("Notion didn't say which database the data source is in", "answer")
        self.call("notion-create-view", {"database_id": m.group(1), "data_source_id": "collection://" + ds,
                                         "name": name, "type": kind, "configure": configure})


def _q(s: str) -> str:
    return s.replace("'", "''")


def ddl(title: str, columns: list[dict], sources: dict[str, str]) -> str:
    """A CREATE TABLE for notion-create-database, from template.COLUMNS."""
    cols = []
    for c in columns:
        t = c["type"]
        if t == "title":
            s = "TITLE"
        elif t == "status":
            s = "STATUS(" + ", ".join(f"'{_q(n)}':{color}:{group}" for n, color, group in c["options"]) + ")"
        elif t in ("select", "multi_select"):
            s = t.upper() + "(" + ", ".join(f"'{_q(n)}':{color}" for n, color in c["options"]) + ")"
        elif t == "relation":
            s = f"RELATION('{sources[c['to']]}', DUAL '{_q(c['dual'])}')" if c.get("dual") else \
                f"RELATION('{sources[c['to']]}')"
        else:
            s = {"text": "RICH_TEXT", "people": "PEOPLE", "date": "DATE", "checkbox": "CHECKBOX", "url": "URL"}[t]
        cols.append(f'"{c["name"]}" {s}')
    return f'CREATE TABLE "{title}" (' + ", ".join(cols) + ")"


def _props(props: dict) -> dict:
    out: dict = {}
    for k, v in props.items():
        out[k] = list(v) if isinstance(v, (list, tuple)) else v
    return out


def _json(text: str):
    try:
        return json.loads(text)
    except ValueError:
        return None


def _inner(text: str) -> str:
    """A fetch's Markdown: the answer's "text" when it's JSON, else all of it."""
    j = _json(text)
    return str(j.get("text", "")) if isinstance(j, dict) and "text" in j else text


def _new_id(text: str, exclude: str = "") -> str:
    j = _json(text)
    if isinstance(j, dict):
        pages = j.get("pages") or j.get("results") or []
        for p in pages if isinstance(pages, list) else []:
            if isinstance(p, dict) and (p.get("id") or p.get("url")):
                return norm_id(str(p.get("id") or p.get("url")))
        if j.get("id"):
            return norm_id(str(j["id"]))
    for i in ids_in(text):
        if not exclude or i != norm_id(exclude):
            return i
    raise NotionError("Notion made the page but didn't say its id", "answer")


def _rate_limited(text: str) -> float | None:
    if "rate_limited" not in text and "rate limit" not in text.lower():
        return None
    m = re.search(r"retry_after_seconds\D{0,5}(\d+(?:\.\d+)?)", text)
    return float(m.group(1)) if m else 2.0


def _reply(text: str, headers: dict, id: int, method: str) -> dict:
    if "event-stream" in headers.get("content-type", ""):
        for line in text.splitlines():
            if line.startswith("data:"):
                try:
                    m = json.loads(line[5:].strip())
                except ValueError:
                    continue
                if isinstance(m, dict) and m.get("id") == id:
                    return m
        raise NotionError(f"{method}: Notion's answer had no reply", "answer")
    j = _json(text)
    if not isinstance(j, dict):
        raise NotionError(f"{method}: Notion's answer wasn't readable", "answer")
    return j
