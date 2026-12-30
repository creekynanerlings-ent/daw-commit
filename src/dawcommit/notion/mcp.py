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
        self.views: dict[str, str] = {}  # data source -> the view its rows are read through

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
                if "usage_limit_reached" in text or "usage limit" in text.lower():
                    m = re.search(r"retry_after_seconds\D{0,5}(\d+)", text)
                    mins = max(1, round(int(m.group(1)) / 60)) if m else 60
                    raise NotionError(f"Notion's query allowance for this workspace is used up for now (it resets in "
                                      f"about {mins} min); changes wait until then", "rate_limited",
                                      int(m.group(1)) if m else 3600)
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
                groups = p.get("groups") or {}  # (in Notion's own order: to do, in progress, complete)
                q["groups"] = {g: [o.get("name") for o in groups[g]] for g in
                               sorted(groups, key=lambda g: ["to_do", "in_progress", "complete"].index(g)
                                      if g in ("to_do", "in_progress", "complete") else 3)}
                q["options"] = [n for opts in q["groups"].values() for n in opts]
            elif t in ("select", "multi_select"):
                q["options"] = [o.get("name") if isinstance(o, dict) else str(o) for o in (p.get("options") or [])]
                q["colors"] = {o.get("name"): o.get("color") or "default" for o in (p.get("options") or [])
                               if isinstance(o, dict)}
            props[name] = q
        return {"id": ds, "title": state.get("name", ""), "props": props}

    def rows(self, ds: str, relation: str = "", page: str = "", limit: int = 2000) -> list[dict]:
        """See Backend. Read through a view with no filter (view mode): Notion's
        row and SQL queries share a small allowance across the workspace on
        its free plans, and stop at 100 rows; views don't. The song's rows are
        picked out here."""
        schema = self.schema(ds)
        data: dict = {"mode": "view", "view_url": self._view(ds), "page_size": 100}
        want = norm_id(page) if relation and page else ""
        out: list[dict] = []
        seen = 0
        while len(out) < limit and seen < 20000:
            j = _json(self.call("notion-query-data-sources", {"data": data}))
            if not isinstance(j, dict):
                raise NotionError("Notion's rows weren't readable", "answer")
            for r in j.get("results", []):
                seen += 1
                try:
                    id = norm_id(str(r.get("url") or r.get("id") or ""))
                except NotionError:
                    continue
                props = {n: value(p, r.get(n)) for n, p in schema["props"].items() if n in r}
                if want and want not in (props.get(relation) or []):
                    continue
                out.append({"id": id, "props": props})
            cursor = j.get("next_cursor")
            if not j.get("has_more") or not cursor:
                break
            data["start_cursor"] = cursor
        return out[:limit]

    def _view(self, ds: str) -> str:
        """A view of the data source that shows every row: one it has with no
        filter (Notion's own Default view), else one made for DAW Commit."""
        if ds in self.views:
            return self.views[ds]
        for attempt in range(2):
            db = self._database(ds)
            text = _inner(self.call("notion-fetch", {"id": db}))
            for m in re.finditer(r'<view url="(view://[0-9a-f-]+)">\s*(\{.*?\})\s*</view>', text, re.S):
                try:
                    v = json.loads(m.group(2))
                except ValueError:
                    continue
                if v.get("dataSourceUrl", "").endswith(ds) and not v.get("filter") and v.get("type") != "form":
                    self.views[ds] = m.group(1)
                    return m.group(1)
            if attempt == 0:
                self.create_view(ds, "table", "DAW Commit", "")
        raise NotionError("Notion didn't give a view to read the database through", "answer")

    def _database(self, ds: str) -> str:
        """The database a data source is in (a view goes on it, not on its source)."""
        text = _inner(self.call("notion-fetch", {"id": "collection://" + ds}))
        m = re.search(r'database-url="[^"]*?([0-9a-f]{32})', text)
        if not m:
            raise NotionError("Notion didn't say which database the data source is in", "answer")
        return m.group(1)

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

    def comments(self, page: str) -> list[str]:
        """See Backend. (Notion answers <comment ...>text</comment>, in discussions.)"""
        import html

        text = self.call("notion-get-comments", {"page_id": page})
        try:
            text = json.loads(text).get("text", text)
        except (ValueError, AttributeError):
            pass
        return [html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                for c in re.findall(r"<comment\b[^>]*>(.*?)</comment>", text, re.S)]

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

    def add_option(self, ds: str, prop: str, name: str, color: str, schema: dict) -> None:
        """See Backend. Notion keeps only the options listed, so every one there is listed again, with its colour."""
        if "," in name:
            raise NotionError("Notion's options can't have a comma", "refused")
        q = schema["props"][prop]
        opts = list(q.get("options") or [])
        colors = q.get("colors") or {}
        listed = ", ".join(f"'{_q(n)}':{colors.get(n) or 'default'}" for n in opts) + (", " if opts else "")
        new = f"'{_q(name)}':{color}"
        self.alter(ds, [f'ALTER COLUMN "{prop.replace(chr(34), "")}" SET SELECT({listed}{new})'])
        q["options"] = [*opts, name]
        q.setdefault("colors", {})[name] = color

    def create_view(self, ds: str, kind: str, name: str, configure: str) -> None:
        """See Backend."""
        args = {"database_id": self._database(ds), "data_source_id": "collection://" + ds, "name": name, "type": kind}
        self.call("notion-create-view", {**args, **({"configure": configure} if configure else {})})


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
