"""A fake Notion, on 127.0.0.1: the MCP service's sign-in (registration,
PKCE, renewal keys used once) and the tools DAW Commit calls, answering in
the shapes the real service gave on 2026-12-29 (fetch: JSON whose "text" has
<data-source> and <data-source-state>; rows mode: rows with a "url";
relations as a JSON array of page URLs).

Its store is plain dicts, so tests can look at what was made.
"""

from __future__ import annotations

import base64
import hashlib
import html
import http.server
import json
import re
import secrets
import threading
import time
import urllib.parse
import uuid


def _id() -> str:
    return str(uuid.uuid4())


def _url(id: str) -> str:
    return "https://app.notion.com/p/" + id.replace("-", "")


class Store:
    def __init__(self) -> None:
        self.sources: dict[str, dict] = {}  # ds id -> {"title", "db", "props": {name: state}}
        self.pages: dict[str, dict] = {}  # page id -> {"ds", "props", "title"}
        self.comments: list[tuple[str, str]] = []
        self.workspace = "Sam's Studio"

    def add_source(self, title: str, props: dict) -> str:
        ds, db = _id(), _id()
        # (Notion makes every database with a table view, "Default view", no filter)
        self.sources[ds] = {"title": title, "db": db, "props": props,
                            "views": [{"id": _id(), "name": "Default view", "type": "table", "configure": ""}]}
        return ds

    def add_row(self, ds: str, props: dict) -> str:
        id = _id()
        self.pages[id] = {"ds": ds, "props": dict(props)}
        return id

    def rows(self, ds: str) -> list[tuple[str, dict]]:
        return [(i, p["props"]) for i, p in self.pages.items() if p.get("ds") == ds]


def status_state(name: str, opts: list[tuple[str, str]]) -> dict:
    groups: dict = {"to_do": [], "in_progress": [], "complete": []}
    for n, g in opts:
        groups[g].append({"name": n, "color": "gray"})
    return {"name": name, "type": "status", "groups": groups}


def music_projects(s: Store, renamed: bool = False) -> tuple[str, str]:
    """Music Projects already in the workspace (renamed: someone's own layout)."""
    songs = s.add_source("Songs" if renamed else "Music Projects & Releases", {
        "Title" if renamed else "Name": {"type": "title"},
        "Stage" if renamed else "Status": status_state("Stage" if renamed else "Status", [
            ("Idea", "to_do"), ("In progress", "in_progress"), ("Mixing", "in_progress"), ("Mastering", "complete"),
            ("Released", "complete")]),
        "Project Type": {"type": "select", "options": [{"name": "Song"}]},
    })
    tasks = s.add_source("To-dos" if renamed else "Studio Tasks", {
        "Task" if renamed else "Name": {"type": "title"},
        "Song" if renamed else "Music Project": {"type": "relation"},
        "State" if renamed else "Status": status_state("State" if renamed else "Status", [
            ("Not started", "to_do"), ("In progress", "in_progress"), ("Done", "complete")]),
    })
    return songs, tasks


def parse_ddl(ddl: str) -> dict:
    """notion-create-database's schema, for the fake: just enough of the syntax."""
    body = ddl[ddl.index("(") + 1: ddl.rindex(")")]
    props = {}
    for m in re.finditer(r'"([^"]+)"\s+([A-Z_]+)(\((?:[^()]|\([^()]*\))*\))?', body):
        name, kind, args = m.group(1), m.group(2), m.group(3) or ""
        t = {"TITLE": "title", "RICH_TEXT": "text", "PEOPLE": "person", "DATE": "date", "CHECKBOX": "checkbox",
             "STATUS": "status", "SELECT": "select", "MULTI_SELECT": "multi_select", "RELATION": "relation",
             "URL": "url"}[kind]
        if t == "status":
            opts = re.findall(r"'((?:[^']|'')+)':\w+:(\w+)", args)
            props[name] = status_state(name, [(n.replace("''", "'"), g) for n, g in opts])
        elif t in ("select", "multi_select"):
            props[name] = {"type": t, "options": [{"name": n.replace("''", "'"), "color": c}
                                                   for n, c in re.findall(r"'((?:[^']|'')+)':(\w+)", args)]}
        elif t == "relation":
            props[name] = {"type": "relation", "to": re.findall(r"'([0-9a-f-]+)'", args)[0],
                           "dual": (re.findall(r"DUAL '((?:[^']|'')+)'", args) or [""])[0]}
        else:
            props[name] = {"type": t}
    return props


class Fake:
    """The server. ``url`` is its base; ``fail`` makes the next calls of a
    tool fail, ``calls`` counts tool calls, ``delay`` slows every tool call
    (seconds). A failure is one of: a status (500, 502...), "rate" (429),
    "usage" (the query allowance used up), "lost" (the tool runs, then the
    answer is lost: a 502), "garbled" (200, but not an answer), or "drop"
    (the connection closes with no answer at all), "expire" (the key runs
    out) or "signout" (it runs out and can't be renewed). ``fail["*"]`` fails the
    next call of any tool."""

    def __init__(self) -> None:
        self.store = Store()
        self.clients: dict[str, list[str]] = {}
        self.codes: dict[str, dict] = {}
        self.access: dict[str, str] = {}  # token -> client
        self.refresh: dict[str, str] = {}
        self.used_refresh: set[str] = set()
        self.revoked: list[str] = []
        self.calls: list[str] = []
        self.requests = 0
        self.fail: dict[str, list] = {}
        self.delay = 0.0
        self.lock = threading.Lock()  # (one tool call at a time, as the store is plain dicts)
        self.expire_next = False
        self.ddl: dict[str, str] = {}  # (each database's schema, as sent)
        self.altered: list[str] = []  # (ALTER COLUMN statements, as sent)
        fake = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, status, body, ctype="application/json", headers=None):
                data = body if isinstance(body, bytes) else json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                for k, v in (headers or {}).items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):  # noqa: N802
                fake.requests += 1
                u = urllib.parse.urlparse(self.path)
                if u.path == "/.well-known/oauth-authorization-server":
                    b = f"http://127.0.0.1:{fake.port}"
                    return self._send(200, {"issuer": b, "authorization_endpoint": b + "/authorize",
                                            "token_endpoint": b + "/token", "registration_endpoint": b + "/register",
                                            "revocation_endpoint": b + "/token"})
                if u.path == "/authorize":  # (as if you clicked Allow)
                    q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
                    if q.get("redirect_uri") not in fake.clients.get(q.get("client_id", ""), []):
                        return self._send(400, {"error": "invalid_request"})
                    code = secrets.token_urlsafe(12)
                    fake.codes[code] = q
                    loc = q["redirect_uri"] + "?" + urllib.parse.urlencode({"code": code, "state": q["state"]})
                    return self._send(302, b"", "text/plain", {"Location": loc})
                self._send(404, {"error": "not_found"})

            def do_POST(self):  # noqa: N802
                fake.requests += 1
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n).decode()
                path = urllib.parse.urlparse(self.path).path
                if path == "/register":
                    j = json.loads(raw)
                    if j.get("token_endpoint_auth_method") != "none":
                        return self._send(400, {"error": "invalid_client_metadata"})
                    cid = "c-" + secrets.token_hex(4)
                    fake.clients[cid] = j["redirect_uris"]
                    return self._send(201, {"client_id": cid})  # (no client_secret)
                if path == "/token":
                    f = {k: v[0] for k, v in urllib.parse.parse_qs(raw).items()}
                    if "token" in f:  # revocation
                        fake.revoked.append(f["token"])
                        fake.access.pop(f["token"], None)
                        fake.refresh.pop(f["token"], None)
                        return self._send(200, {})
                    if f.get("grant_type") == "authorization_code":
                        c = fake.codes.pop(f.get("code", ""), None)
                        ch = base64.urlsafe_b64encode(hashlib.sha256(f.get("code_verifier", "").encode()).digest()
                                                      ).rstrip(b"=").decode()
                        if not c or c["code_challenge"] != ch or c["client_id"] != f.get("client_id"):
                            return self._send(400, {"error": "invalid_grant"})
                        return self._send(200, fake._issue(f["client_id"]))
                    if f.get("grant_type") == "refresh_token":
                        rt = f.get("refresh_token", "")
                        if rt in fake.used_refresh:  # (a reused renewal key: the whole connection goes)
                            fake.access.clear()
                            fake.refresh.clear()
                            return self._send(400, {"error": "invalid_grant"})
                        if rt not in fake.refresh:
                            return self._send(400, {"error": "invalid_grant"})
                        fake.used_refresh.add(rt)
                        cid = fake.refresh.pop(rt)
                        return self._send(200, fake._issue(cid))
                    return self._send(400, {"error": "unsupported_grant_type"})
                if path == "/mcp":
                    auth = self.headers.get("Authorization", "")[7:]
                    if auth not in fake.access or fake.expire_next:
                        fake.expire_next = False
                        fake.access.pop(auth, None)
                        return self._send(401, {"error": "invalid_token"})
                    msg = json.loads(raw)
                    if "id" not in msg:
                        return self._send(202, b"", "text/plain")
                    if msg["method"] == "initialize":
                        return self._send(200, {"jsonrpc": "2.0", "id": msg["id"], "result": {
                            "protocolVersion": "2025-06-18", "serverInfo": {"name": "fake-notion"}}},
                            headers={"Mcp-Session-Id": "s-" + secrets.token_hex(4)})
                    name, args = msg["params"]["name"], msg["params"].get("arguments", {})
                    if fake.delay:
                        time.sleep(fake.delay)
                    with fake.lock:
                        fake.calls.append(name)
                        fails = fake.fail.get(name) or fake.fail.get("*")
                        how = fails.pop(0) if fails else None
                    if how in ("expire", "signout"):  # (the key runs out here; signout: renewing it is refused too)
                        fake.access.pop(auth, None)
                        if how == "signout":
                            fake.refresh.clear()
                        return self._send(401, {"error": "invalid_token"})
                    if how == "drop":
                        self.close_connection = True
                        self.wfile.flush()
                        self.connection.shutdown(2)
                        return None
                    if how == "garbled":
                        return self._send(200, b"<html>Bad gateway</html>", "text/html")
                    if how == "lost":
                        with fake.lock:
                            try:
                                fake._tool(name, args)
                            except ValueError:
                                pass
                        return self._send(502, {"error": "bad gateway"})
                    if how is not None:
                        if how == "usage":  # (Notion's answer once a workspace's query allowance is used up)
                            body = json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": {"isError": True, "content": [
                                {"type": "text", "text": '{"error":{"code":"usage_limit_reached"},'
                                                         '"retry_after_seconds":3289}'}]}})
                            return self._send(200, body.encode())
                        if how == "rate":
                            return self._send(429, {"error": "rate_limited"}, headers={"Retry-After": "0"})
                        return self._send(int(how), {"error": "boom"})
                    try:
                        with fake.lock:
                            text = fake._tool(name, args)
                        res = {"content": [{"type": "text", "text": text}]}
                    except ValueError as e:
                        res = {"content": [{"type": "text", "text": str(e)}], "isError": True}
                    body = "event: message\ndata: " + json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": res})
                    return self._send(200, body.encode(), "text/event-stream")
                self._send(404, {"error": "not_found"})

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.srv.server_port
        self.url = f"http://127.0.0.1:{self.port}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.srv.shutdown()

    def _issue(self, cid: str) -> dict:
        a, r = "at-" + secrets.token_hex(8), "rt-" + secrets.token_hex(8)
        self.access[a] = cid
        self.refresh[r] = cid
        return {"access_token": a, "refresh_token": r, "token_type": "bearer", "expires_in": 28800}

    # --- the tools ---

    def _check_selects(self, ds, props: dict) -> None:
        """As we take the real one to be: a select value that isn't one of its options is refused."""
        if not ds:
            return
        for k, v in props.items():
            prop = self.store.sources[ds]["props"].get(k) or {}
            if prop.get("type") == "select" and v is not None and v not in [o["name"] for o in prop.get("options", [])]:
                raise ValueError(f'"{v}" isn\'t an option of {k}')

    def _tool(self, name: str, a: dict) -> str:
        s = self.store
        if name == "notion-get-self":
            return json.dumps({"workspace": {"id": "w-1", "name": s.workspace}, "user": {"name": "Sam"}})
        if name == "notion-search":
            q = a["query"].casefold()
            res = [{"id": d["db"], "title": d["title"], "type": "database", "url": _url(d["db"])}
                   for d in s.sources.values() if q in d["title"].casefold()]
            return json.dumps({"results": res, "type": "workspace_search"})
        if name == "notion-fetch":
            id = a["id"]
            if id.startswith("collection://"):
                ds = id[len("collection://"):]
                d = s.sources.get(ds)
                if not d:
                    raise ValueError("not found")
                state = {"name": d["title"], "schema": {n: {**p, "name": n} for n, p in d["props"].items()},
                         "url": id}
                text = (f'<data-source url="{id}" database-url="{_url(d["db"])}">\nThe title of this Data Source is: {d["title"]}\n'
                        f"<data-source-state>\n{json.dumps(state)}\n</data-source-state>\n</data-source>")
                return json.dumps({"metadata": {"type": "data_source"}, "title": d["title"], "text": text})
            for ds, d in s.sources.items():
                if d["db"] == id or d["db"].replace("-", "") == id:
                    views = "".join(
                        f'<view url="view://{v["id"]}">\n' + json.dumps(
                            {"dataSourceUrl": f"collection://{ds}", "name": v["name"], "type": v["type"],
                             **({"filter": {"x": 1}} if "FILTER" in v["configure"] else {})}) + "\n</view>\n"
                        for v in d["views"])
                    return json.dumps({"metadata": {"type": "database"}, "title": d["title"],
                                       "text": f'<database><data-source url="collection://{ds}"></data-source>'
                                               f'<views>\n{views}</views></database>'})
            raise ValueError("not found")
        if name == "notion-query-data-sources" and a["data"].get("mode") != "view":
            # (as the real one on a free plan, once a few have been made: rows and SQL share a small allowance)
            raise ValueError('{"error":{"code":"usage_limit_reached","message":"This workspace reached its Query '
                             'Data Source usage limit"},"retry_after_seconds":3289}')
        if name == "notion-query-data-sources":
            d = a["data"]
            vid = d["view_url"][len("view://"):]
            ds = next(k for k, v in s.sources.items() if any(x["id"] == vid for x in v["views"]))
            rows = s.rows(ds)
            start = int(d.get("start_cursor") or 0)
            lim = min(100, d.get("page_size", 100))
            out = []
            for i, p in rows[start:start + lim]:
                r = {k: json.dumps([_url(x) for x in v]) if isinstance(v, list) else v for k, v in p.items()}
                r["url"] = _url(i)
                out.append(r)
            more = start + lim < len(rows)
            return json.dumps({"results": out, "has_more": more, **({"next_cursor": str(start + lim)} if more else {})})
        if name == "notion-create-pages":
            parent = a.get("parent")
            made = []
            for pg in a["pages"]:
                if parent is None:
                    id = _id()
                    s.pages[id] = {"ds": None, "props": pg["properties"], "icon": pg.get("icon")}
                else:
                    ds = parent["data_source_id"]
                    self._check_selects(ds, pg["properties"])
                    props = {}
                    for k, v in pg["properties"].items():
                        prop = s.sources[ds]["props"].get(k)
                        if prop is None:
                            raise ValueError(f"no property {k}")
                        if prop["type"] == "relation":
                            v = [str(uuid.UUID(re.findall(r"[0-9a-f]{32}|[0-9a-f-]{36}", x)[0].replace("-", "")))
                                 for x in v]
                        props[k] = v
                    id = s.add_row(ds, props)
                    if pg.get("icon"):
                        s.pages[id]["icon"] = pg["icon"]
                made.append({"id": id, "url": _url(id)})
            return json.dumps({"pages": made})
        if name == "notion-update-page":
            p = s.pages.get(a["page_id"])
            if p is None:
                raise ValueError("page not found")
            self._check_selects(p.get("ds"), a["properties"])
            p["props"].update(a["properties"])
            return json.dumps({"page_id": a["page_id"]})
        if name == "notion-get-comments":  # (as the real one: comments in <discussion> text)
            cs = "".join(f'<comment id="{_id()}" by-you="true">{html.escape(t)}</comment>\n'
                         for pg, t in s.comments if pg == a["page_id"])
            return json.dumps({"text": f'<discussions>\n<discussion id="d">\n{cs}</discussion>\n</discussions>'})
        if name == "notion-create-comment":
            s.comments.append((a["page_id"], a["markdown"]))
            return json.dumps({"result": "ok"})
        if name == "notion-update-data-source":
            d = s.sources[a["data_source_id"]]
            for st in a["statements"].split(";"):
                alter = re.fullmatch(r'\s*ALTER COLUMN "([^"]+)" SET (SELECT\(.*\))\s*', st)
                if alter:  # (as the real one: the options listed are all it keeps)
                    name = alter.group(1)
                    assert d["props"][name]["type"] == "select", name
                    self.altered.append(st.strip())
                    d["props"][name] = {**parse_ddl(f'("{name}" {alter.group(2)})')[name]}
                    continue
                m = re.fullmatch(r'\s*ADD COLUMN (.+)', st)
                assert m, st
                d["props"].update(parse_ddl("(" + m.group(1) + ")"))
            return "Updated data source"
        if name == "notion-create-view":
            ds = a["data_source_id"][len("collection://"):]
            d = s.sources[ds]
            if a["database_id"] != d["db"].replace("-", ""):  # (as the real one: the database's id, not its source's)
                raise ValueError("Could not find database with ID: " + a["database_id"])
            d.setdefault("views", []).append({"id": _id(), "name": a["name"], "type": a["type"],
                                              "configure": a.get("configure", "")})
            return f'Created view "{a["name"]}" ({a["type"]})'
        if name == "notion-create-database":
            self.ddl[a["title"]] = a["schema"]
            props = parse_ddl(a["schema"])
            ds = s.add_source(a["title"], props)
            s.sources[ds]["parent"] = a["parent"]["page_id"]
            return f'Created.\n<database><data-source url="collection://{ds}"></data-source></database>'
        raise ValueError(f"unknown tool {name}")
