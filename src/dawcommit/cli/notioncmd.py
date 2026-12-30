"""``dcm notion``: connect Notion (optional), link a song to its page, and
keep the song's tasks, saved versions and milestones in step with it.
The work is in the notion package; this turns it into commands.

    dcm notion                       what's connected and linked
    dcm notion connect               Connect with Notion (opens the browser)
    dcm notion token                 Advanced: a personal access token, read from stdin
    dcm notion disconnect
    dcm notion template [--create]   find Music Projects (or your --profile), or make it
    dcm notion songs                 the song pages, this project's first
    dcm notion link PAGE | --create  link this project to its song page (or make one)
    dcm notion unlink
    dcm notion sync                  send what's waiting, read the tasks back
    dcm notion set --comments on|off --milestones on|off
    dcm notion profiles | describe DATABASE | save-profile FILE
"""

from __future__ import annotations

import json
import os
import sys

from ..project import Repo
from ..project.repo import NotRepo, R3VError
from . import output as o
from .session import Session

OPS = ["status", "connect", "token", "disconnect", "template", "songs", "link", "unlink", "sync", "set", "profiles",
       "describe", "save-profile"]


def add_parser(sub) -> None:
    """The command line for ``dcm notion``."""
    s = sub.add_parser("notion", help="Notion (optional): connect, link the song to its page, sync its tasks")
    s.add_argument("op", nargs="?", default="status", choices=OPS)
    s.add_argument("arg", nargs="?", default="")
    s.add_argument("--create", action="store_true", help="template: make it when it isn't there; link: make the page")
    s.add_argument("--profile", default="", help="a template of your own (default: Music Projects)")
    s.add_argument("--comments", choices=["on", "off"], help="a comment on the song's page for each saved version")
    s.add_argument("--milestones", choices=["on", "off"], help="milestone tags move the song's card")
    s.add_argument("--no-browser", action="store_true", help="connect: print the address instead of opening it")


def _repo(args) -> Repo | None:
    try:
        return Repo.open(args.folder)
    except NotRepo:
        return None


def _profile(args, r: Repo | None):
    from ..notion import sync, template

    if args.profile:
        return template.profile(args.profile)
    d = sync.link_of(r) if r else None
    return template.profile(d.get("profile", "") if d else "")


def _place(b, p, workspace: str, create: bool):
    from ..notion import NotionError, template

    got = template.find(b, p, workspace)
    if got and not got["problems"]:
        return got
    if got and got["problems"]:
        raise NotionError(f"{p['songs']['database']} doesn't match the template: " + "; ".join(got["problems"][:4]),
                          "refused")
    if not create:
        return None
    if p["name"] != template.MUSIC_PROJECTS["name"]:
        raise NotionError(f"{p['songs']['database']} isn't in this workspace (only Music Projects can be made)",
                          "not_found")
    return template.create(b, workspace)


def status(r: Repo | None) -> dict:
    """What's connected and linked, for the window: never a key."""
    from ..notion import keys, sync

    conn = keys.load()
    out: dict = {"connection": keys.public(conn)}
    if conn is not None and not conn.get("workspace"):
        # (just signed in: the key is kept a moment before the workspace's name; ask once more)
        out["connection"]["workspace"] = connected_workspace()
    if r is not None:
        d = sync.link_of(r)
        if d:
            out["link"] = {k: d[k] for k in ("song", "title", "workspace", "profile", "comments", "milestones",
                                             "linked_at", "synced_at", "last_error", "stages_left_out") if k in d}
            out["waiting"] = len(sync.queue_of(r))
    return out


def connected_workspace() -> str:
    """Asks Notion the workspace's name and keeps it with the connection."""
    from ..notion import keys
    from ..notion.backend import connect

    name = ""
    try:
        name = connect().workspace()
    except R3VError:
        pass
    conn = keys.load()
    if conn is not None:
        conn["workspace"] = name
        keys.save(conn)
    return name


def _connect_here(args, out: o.Out) -> dict:
    """Connect with Notion from the command line: a one-time address on
    127.0.0.1 for Notion to come back to."""
    import http.server
    import threading
    import time
    import urllib.parse
    import webbrowser

    from ..notion import NotionError, oauth

    got: dict = {}

    class Back(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            got.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<h2>DAW Commit: you can close this tab.</h2>")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Back)
    url, pending = oauth.start(f"http://127.0.0.1:{srv.server_port}/notion/callback")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        if args.no_browser or not webbrowser.open(url):
            print("Open this to connect Notion:\n" + url, file=out.stderr, flush=True)
        t = time.monotonic()
        while not got and time.monotonic() - t < oauth.PENDING_SECONDS:
            time.sleep(0.3)
    finally:
        srv.shutdown()
    if not got:
        raise NotionError("Notion wasn't connected in time", "refused")
    oauth.finish(pending, got)
    return {"workspace": connected_workspace()}


def cmd_notion(args, out: o.Out) -> int:
    """``dcm notion``: see the module's docstring.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    from ..notion import NotionError, keys, sync, template
    from ..notion.backend import connect

    op = args.op
    r = _repo(args)

    def done(res: dict, text: str) -> int:
        out.result("notion", res, lambda: out.text(text))
        return 0

    if op == "status":
        res = status(r)
        c = res["connection"]
        lines = [f"Notion: connected to {c['workspace'] or 'your workspace'}" if c["connected"] else
                 "Notion: not connected (dcm notion connect)"]
        if res.get("link"):
            lines.append(f"this song: {res['link']['title']} ({res.get('waiting', 0)} change(s) waiting)")
            for st, why in (res["link"].get("stages_left_out") or {}).items():
                lines.append(f"the stage “{st}” isn't in Notion's Task Type ({why})")
        return done(res, "\n".join(lines))
    if op == "connect":
        res = _connect_here(args, out)
        return done(res, f"connected to {res['workspace'] or 'Notion'}")
    if op == "token":
        token = sys.stdin.readline().strip()
        return done(set_token(token), "connected with your token")
    if op == "disconnect":
        disconnect()
        return done({"connection": {"connected": False}}, "Notion disconnected")
    if op == "profiles":
        ps = template.profiles()
        return done({"profiles": ps}, "\n".join(p["name"] for p in ps))
    if op == "save-profile":
        if not args.arg:
            raise o.usage("usage: dcm notion save-profile FILE (- for stdin)")
        raw = sys.stdin.read() if args.arg == "-" else open(args.arg, encoding="utf-8").read()
        try:
            p = template.save_profile(json.loads(raw))
        except ValueError:
            raise NotionError("that isn't JSON", "refused") from None
        return done({"profile": p}, f"saved {p['name']}")

    conn = keys.load()
    if not conn:
        raise NotionError("Notion isn't connected: dcm notion connect", "signed_out")
    b = connect()
    ws = conn.get("workspace", "")
    if op == "describe":
        if not args.arg:
            raise o.usage("usage: dcm notion describe DATABASE")
        found = b.find_sources(args.arg)
        if not found:
            raise NotionError(f"no database called {args.arg!r} in {ws or 'your workspace'}", "not_found")
        schemas = [b.schema(ds) for ds in found]
        return done({"databases": schemas}, "\n".join(f"{n}: {p['type']}" for n, p in schemas[0]["props"].items()))
    if op == "template":
        p = _profile(args, r)
        place = _place(b, p, ws, args.create)
        if place is None:
            return done({"found": False, "profile": p["name"]}, f"{p['name']} isn't in {ws or 'this workspace'}")
        return done({"found": True, "made": bool(place.get("made")), "profile": p["name"], **place},
                    f"{p['name']}: {'made' if place.get('made') else 'found'}")

    if r is None:
        raise NotRepo()
    if op == "songs":
        p = _profile(args, r)
        place = _place(b, p, ws, False)
        if place is None:
            raise NotionError(f"{p['name']} isn't in {ws or 'this workspace'}", "not_found")
        pages = sync.songs(b, place, p, r.config.name)
        return done({"songs": pages, "suggested": sync.song_title(r.config.name, p)},
                    "\n".join(f"{'* ' if s['match'] else '  '}{s['title']}  {s['id']}" for s in pages))
    if op == "link":
        p = _profile(args, r)
        place = _place(b, p, ws, False)
        if place is None:
            raise NotionError(f"{p['name']} isn't in {ws or 'this workspace'}", "not_found")
        if args.create:
            page, title = sync.create_song(b, place, p, r.config.name)
        else:
            if not args.arg:
                raise o.usage("usage: dcm notion link PAGE (or --create)")
            from ..notion.backend import norm_id

            page = norm_id(args.arg)
            match = [s for s in sync.songs(b, place, p, r.config.name) if s["id"] == page]
            if not match:
                raise NotionError(f"that page isn't in {p['songs']['database']}", "not_found")
            title = match[0]["title"]
        with Session(args, out, True, "notion") as rr:
            d = sync.link(rr, place, p, page, title, ws)
        res = sync.sync(r, b, _summarizer(r))
        return done({"link": d, "sync": res}, f"linked to {title}; {res['pulled']} task(s) in Notion")
    if op == "unlink":
        with Session(args, out, True, "notion") as rr:
            sync.unlink(rr)
        return done({"link": None}, "unlinked (nothing in Notion was changed)")
    if op == "set":
        with Session(args, out, True, "notion") as rr:
            d = sync.settings(rr, None if args.comments is None else args.comments == "on",
                              None if args.milestones is None else args.milestones == "on")
        return done({"link": d}, f"comments {'on' if d['comments'] else 'off'}, "
                                 f"milestones {'on' if d['milestones'] else 'off'}")
    res = sync.sync(r, b, _summarizer(r))
    text = f"sent {res['sent']}, {res['pulled']} task(s) in Notion ({res['added']} new)"
    if res.get("error"):
        text += f"; {res['error']['message']}"
    for st, why in (res.get("stages_left_out") or {}).items():
        text += f"; the stage “{st}” is left empty in Notion ({why})"
    return done(res, text)


def _summarizer(r: Repo):
    def summarize(id: str) -> str:
        c = r.summary_cache()
        if id not in c.summaries:
            r.summarize_versions([id], cache=c)
        return c.summaries.get(id, "")

    return summarize


def set_token(token: str) -> dict:
    """Advanced: connects with a personal access token (checked with Notion first)."""
    from ..notion import NotionError, keys, template
    from ..notion.rest import Rest

    if not token or len(token) > 400 or any(c.isspace() for c in token):
        raise NotionError("paste the whole token (it starts with ntn_)", "refused")
    ws = Rest({"token": token}).workspace()  # (refused here if Notion doesn't take it)
    old = keys.load()
    if old:
        from ..notion import oauth

        oauth.revoke(old)
    template.forget()
    keys.save({"kind": "token", "token": token, "workspace": ws})
    return {"connection": keys.public(keys.load())}


def disconnect() -> None:
    """Revokes the keys with Notion (when it can be reached) and forgets them."""
    from ..notion import keys, oauth, template

    conn = keys.load()
    if conn:
        oauth.revoke(conn)
    keys.clear()
    template.forget()


# --- from other commands (each does nothing unless the song is linked) ---


def _queue(r: Repo, op: str, **kw) -> None:
    from ..notion import sync

    try:
        if sync.queue(r, op, **kw):
            sync.kick(r.root)
    except Exception as e:  # noqa: BLE001  (Notion never stops a save)
        print(f"dcm: Notion: {e}", file=sys.stderr)


def linked(r: Repo) -> bool:
    """Whether the song is linked (no Notion code is loaded otherwise)."""
    return os.path.exists(os.path.join(r.dir, "notion.json"))


def on_saved(r: Repo, id: str, title: str) -> None:
    """A version was saved: its comment on the song's page."""
    if linked(r):
        _queue(r, "comment", version=id, title=title)


def on_tagged(r: Repo, tag: str) -> None:
    """A milestone was tagged: the song's card moves, when that's on and the tag has a column."""
    if not linked(r):
        return
    from ..notion import sync, template

    d = sync.link_of(r)
    if not d or not d.get("milestones"):
        return
    try:
        p = template.profile(d.get("profile", ""))
    except R3VError:
        return
    col = next((v for k, v in p.get("milestones", {}).items() if k.casefold() == tag.casefold()), None)
    from ..server import settings

    mine = next((m for m in settings.load()["milestones"] if m["name"].casefold() == tag.casefold()), None)
    if mine is not None and "status" in mine:  # (chosen in the Milestones list: it wins, "" for none)
        col = mine["status"] or None
    if col:
        _queue(r, "song.status", status=col)


def on_task(r: Repo, op: str, t: dict | None, before: dict | None) -> None:
    """A task was added, ticked, unticked or renamed."""
    if not linked(r):
        return
    from ..notion import sync

    try:
        sync.note_task(r, op, t, before)
        if op in ("add", "done", "undo", "edit", "stage"):
            sync.kick(r.root)
    except Exception as e:  # noqa: BLE001  (Notion never stops a change)
        print(f"dcm: Notion: {e}", file=sys.stderr)
