"""A song and its Notion page: linking, and keeping the two in step.

The link is kept in the project, in ``.r3v/notion.json`` (R3V leaves it
alone): the song's page, the template profile and its databases, and the
song's choices (comments, milestones). What's waiting to go to Notion is in
``.r3v/notion-queue.json``, so working offline loses nothing.

What goes where:
- The song's tasks follow its Studio Tasks (the tasks database's rows whose
  song relation is the song's page). Notion wins on a task's text and status
  changed there, unless a change made here hasn't gone yet; a task added
  here is made there with the song set and status "Not started".
- Ticking a task sets its status to Done; unticking puts back the status it
  had (Not started or In progress).
- A task's stage (Recording, Mixing...) is its Task Type there, both ways,
  when the database has that select.
- Saving a version adds a comment to the song's page: its name and its
  plain-English summary (off: ``comments``).
- Tagging a milestone moves the song's card (only with ``milestones`` on).

Syncing (``sync``) runs in its own process, never inside a save: it takes
the project's lock only to read and to write back, never while it waits on
Notion.
"""

from __future__ import annotations

import json
import os
import secrets
import subprocess
import sys
from typing import TYPE_CHECKING

from ..project.repo import R3VError, now_rfc3339
from ..project.tasks import clean_stage
from ..store.store import write_atomic
from . import NotionError, template
from .backend import Backend

if TYPE_CHECKING:
    from ..project import Repo

LINK_FILE = "notion.json"
QUEUE_FILE = "notion-queue.json"
TRIES = 3
LOCK_WAIT = 20


def linked(root: str) -> bool:
    """Whether the project is linked to Notion (cheap: no Notion code runs)."""
    return os.path.exists(os.path.join(root, ".r3v", LINK_FILE))


def _read(path: str, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def link_of(r: Repo) -> dict | None:
    """The project's link to its song page, or None."""
    d = _read(os.path.join(r.dir, LINK_FILE), None)
    return d if isinstance(d, dict) and d.get("song") else None


def _save_link(r: Repo, d: dict) -> None:
    write_atomic(os.path.join(r.dir, LINK_FILE), (json.dumps(d, indent=1, ensure_ascii=False) + "\n").encode())


def queue_of(r: Repo) -> list[dict]:
    """What's waiting to go to Notion."""
    q = _read(os.path.join(r.dir, QUEUE_FILE), [])
    return [x for x in q if isinstance(x, dict) and x.get("op")] if isinstance(q, list) else []


def _save_queue(r: Repo, q: list[dict]) -> None:
    path = os.path.join(r.dir, QUEUE_FILE)
    if not q:
        if os.path.exists(path):
            from ..store.store import remove

            remove(path)
        return
    write_atomic(path, (json.dumps(q, indent=1, ensure_ascii=False) + "\n").encode())


# --- linking ---


def song_title(name: str, p: dict) -> str:
    """The song's page name for a project: in capitals with Music Projects."""
    return name.upper() if p["songs"].get("capitals") else name


def songs(b: Backend, place: dict, p: dict, name: str) -> list[dict]:
    """The song pages, the best match for the project first (same name, case ignored)."""
    rows = b.rows(place["songs"], limit=1000)
    title = p["songs"]["title"]
    want = name.strip().casefold()
    out = [{"id": x["id"], "title": str(x["props"].get(title, "")), "status": x["props"].get(p["songs"].get("status", ""), "")}
           for x in rows]
    for s in out:
        s["match"] = s["title"].strip().casefold() == want
    out.sort(key=lambda s: (not s["match"], s["title"].casefold()))
    return out


def link(r: Repo, place: dict, p: dict, song: str, title: str, workspace: str) -> dict:
    """Links the project to a song page (under the project's lock). Its tasks
    here that aren't in Notion yet are queued to go there; one with the same
    name as a task of that song's in Notion (linked before, then unlinked) is
    that one, not made twice."""
    d = {"song": song, "title": title, "workspace": workspace, "profile": p["name"], "songs": place["songs"],
         "tasks": place["tasks"], "comments": True, "milestones": False, "linked_at": now_rfc3339()}
    old = link_of(r)
    if old and old.get("song") == song:
        d.update({k: old[k] for k in ("comments", "milestones") if k in old})
    _save_link(r, d)
    q = [x for x in queue_of(r) if old is None or old.get("song") == song]
    have = {x.get("task") for x in q if x["op"] == "task.create"}
    for t in r.tasks():
        if not t.get("notion") and t["id"] not in have:  # (maybe there already: linked before, or by hand)
            q.append(_item("task.create", task=t["id"], maybe=True))
    _save_queue(r, q)
    return d


def create_song(b: Backend, place: dict, p: dict, name: str) -> tuple[str, str]:
    """Makes the song's page (asked for first): its name, and what a new song
    gets (Music Projects: Status Idea, Project Type Song); nothing else."""
    schema = b.schema(place["songs"])
    title = song_title(name, p)
    props = {p["songs"]["title"]: title}
    for k, v in (p["songs"].get("new") or {}).items():
        prop = schema["props"].get(k)
        if prop and (not prop.get("options") or v in prop["options"]):  # (only options that exist)
            props[k] = v
    return b.create_page(place["songs"], props, schema, p["songs"].get("icon", "")), title


def unlink(r: Repo) -> None:
    """Forgets the song's page (nothing in Notion is changed); its tasks keep their text."""
    from ..store.store import remove

    tasks = r.tasks()
    for t in tasks:
        t.pop("notion", None)
        t.pop("notion_status", None)
    r.save_tasks(tasks)
    for f in (LINK_FILE, QUEUE_FILE):
        path = os.path.join(r.dir, f)
        if os.path.exists(path):
            remove(path)


def settings(r: Repo, comments: bool | None = None, milestones: bool | None = None) -> dict:
    """Changes the song's choices: comments for saved versions, milestones moving the card."""
    d = link_of(r)
    if not d:
        raise NotionError("this song isn't linked to Notion", "not_found")
    if comments is not None:
        d["comments"] = comments
    if milestones is not None:
        d["milestones"] = milestones
    _save_link(r, d)
    return d


# --- what's waiting to go ---


def _item(op: str, **kw) -> dict:
    return {"op": op, "id": "q-" + secrets.token_hex(4), "at": now_rfc3339(), "tries": 0, **kw}


def queue(r: Repo, op: str, **kw) -> bool:
    """Queues a change for Notion (under the command's lock). False when the
    song isn't linked or the change is off for it."""
    d = link_of(r)
    if not d:
        return False
    if op == "comment" and not d.get("comments", True):
        return False
    if op == "song.status" and not d.get("milestones"):
        return False
    q = queue_of(r)
    if op == "task.status":  # (only the latest status change of a task matters)
        q = [x for x in q if not (x["op"] == "task.status" and x.get("task") == kw.get("task"))]
    q.append(_item(op, **kw))
    _save_queue(r, q)
    return True


def note_task(r: Repo, op: str, t: dict | None, before: dict | None) -> None:
    """Queues what a change to a task means for Notion (add, done, undo, edit)."""
    if not link_of(r):
        return
    if op == "add" and t:
        queue(r, "task.create", task=t["id"])
    elif op in ("done", "undo", "edit", "stage") and t and (
            before is None or before.get("done") != t.get("done") or before.get("text") != t.get("text")
            or before.get("stage") != t.get("stage")):
        if t.get("notion"):
            queue(r, "task.status", task=t["id"])
    # (removed: left in Notion, where you can delete it yourself; tasks.json keeps its page, not to bring it back)


def kick(root: str) -> None:
    """Starts a sync in the background (DCM_NOTION_SPAWN=0: not, for tests)."""
    if os.environ.get("DCM_NOTION_SPAWN") == "0":
        return
    from ..server.summaryfill import dcm_command

    kw: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if sys.platform == "win32":
        kw["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW  # type: ignore[attr-defined]
    else:
        kw["start_new_session"] = True
    try:
        subprocess.Popen([*dcm_command(), "-C", root, "notion", "sync"], **kw)  # noqa: S603
    except OSError:
        pass


# --- syncing ---


def _done_value(p: dict, schema: dict) -> tuple[str, object, object]:
    """The status property, and its done and not-started values."""
    prop = p["tasks"]["status"]
    if schema["props"].get(prop, {}).get("type") == "checkbox":
        return prop, True, False
    return prop, p["tasks"].get("done", "Done"), p["tasks"].get("new_status", "Not started")


def _stage_prop(p: dict, schema: dict) -> str:
    """The select a task's stage goes in, or "" when the database has none."""
    name = p["tasks"].get("stage", "")
    return name if name and schema["props"].get(name, {}).get("type") == "select" else ""


def _stage_value(b: Backend, ds: str, tschema: dict, stp: str, stage: str) -> str | None:
    """The Task Type value to send for a stage: the option as Notion has it
    (case ignored), added there first (with the nearest Notion colour) when
    it's new. None when Notion refused to add it: the stage isn't sent, and
    it's named in ``tschema["left_out"]`` (stage -> why)."""
    q = tschema["props"][stp]
    left = tschema.setdefault("left_out", {})
    for o in q.get("options") or []:
        if o == stage:
            return o
    for o in q.get("options") or []:
        if o.casefold() == stage.casefold():
            return o
    if q.get("refused") or stage in left:
        return None
    from ..server import settings
    from .backend import notion_color

    mine = next((x for x in settings.load()["stages"] if x["name"].casefold() == stage.casefold()), None)
    try:
        b.add_option(ds, stp, stage, notion_color(mine["color"]) if mine else "default", tschema)
    except NotImplementedError:
        q["refused"] = True
        left[stage] = "this Notion connection can't add options"
        return None
    except NotionError as e:
        if "," not in stage:  # (a comma is this name's problem only: other new stages still go)
            q["refused"] = True  # (once a sync: the rest still goes)
        left[stage] = str(e) if "," in stage else f"Notion refused it: {e}"
        return None
    return stage


def _is_done(schema: dict, prop: str, v, done) -> bool:
    s = schema["props"].get(prop, {})
    if s.get("type") == "checkbox":
        return bool(v) and v not in ("__NO__", "No", "false")
    if s.get("type") == "status":
        return v == done or v in s.get("groups", {}).get("complete", [])
    return v == done


def sync(r: Repo, b: Backend, summarize=None) -> dict:
    """Sends what's queued, then reads the song's tasks back from Notion. One
    sync at a time per project (another running: this waits for it, then
    sends what's left), so nothing is sent twice.

    Args:
        r: The project.
        b: The connection.
        summarize: Gives a version's plain-English summary, for its comment.

    Returns:
        ``{"sent": n, "pulled": n, "added": n, "left": n, "error": {...}?,
        "stages_left_out": {stage: why}?}``:
        what went, how many tasks came back (and how many were new), and how
        many changes are still waiting (offline, or Notion refused).
    """
    from ..platform import flock

    try:
        one = flock.lock(os.path.join(r.dir, "notion-sync.lock"), 120)
    except flock.BusyError:
        raise NotionError("another sync with Notion is still running", "rate_limited", 5) from None
    try:
        return _sync(r, b, summarize)
    finally:
        one()


def _sync(r: Repo, b: Backend, summarize) -> dict:
    unlock = r.lock(LOCK_WAIT, "notion sync")
    try:
        d = link_of(r)
        if not d:
            raise NotionError("this song isn't linked to Notion", "not_found")
        items = queue_of(r)
        tasks = {t["id"]: dict(t) for t in r.tasks()}
        have = {x.get("task") for x in items if x["op"] == "task.create"}
        missing = [_item("task.create", task=i) for i, t in tasks.items() if not t.get("notion") and i not in have]
        if missing:  # (a task whose change stopped before it was queued: queued now)
            items = items + missing
        # A task or comment is noted as maybe sent before it's sent (the answer, or keeping
        # what it was, can be lost); one noted so already is looked for in Notion before
        # it's sent again. If the note can't be written, nothing is sent.
        tried = {x["id"] for x in items if x.get("maybe")} | {x["id"] for x in missing}  # (linking stopped part-way)
        noting = [x for x in items if x["op"] in ("task.create", "comment") and not x.get("maybe")]
        for x in noting:
            x["maybe"] = True
        if missing or noting:
            _save_queue(r, items)
    finally:
        unlock()
    p = template.profile(d.get("profile", ""))
    out: dict = {"sent": 0, "pulled": 0, "added": 0, "left": 0}
    sent: dict[str, dict] = {}  # queue item id -> what to keep about it (notion page id, status)
    failed: dict[str, int] = {}
    error: NotionError | None = None
    try:
        tschema = b.schema(d["tasks"])
    except NotionError as e:  # (offline, signed out...: nothing goes, nothing is lost)
        tschema, error = {"props": {}}, e
        items = []
    sprop, done_v, new_v = _done_value(p, tschema)
    there: dict = {}  # (what's in Notion already, read once, for a change that may have gone)

    def already(it: dict):
        """For a change that may have gone before: the task's row or the
        comment, if Notion has it (so it isn't made twice)."""
        if it["op"] == "comment":
            if "comments" not in there:
                there["comments"] = b.comments(d["song"])
            mine = comment_text(it.get("title", ""), "").strip()
            return any(c == mine or c.startswith(mine + ": ") for c in there["comments"]) or None
        task = tasks.get(it.get("task", ""))
        if task is None:
            return None
        if "rows" not in there:
            there["rows"] = b.rows(d["tasks"], p["tasks"]["song"], d["song"])
        ours = {x.get("notion") for x in tasks.values()} | r.notion_removed()
        name = " ".join(task["text"].split())
        return next((row for row in there["rows"] if row["id"] not in ours
                     and " ".join(str(row["props"].get(p["tasks"]["title"], "")).split()) == name), None)

    for it in items:
        try:
            got = already(it) if it["id"] in tried else None
            if got is True:  # (the comment is there)
                sent[it["id"]] = {}
            elif got:  # (the task is there: it's that one)
                tasks[it["task"]]["notion"] = got["id"]
                sent[it["id"]] = {"task": it["task"], "notion": got["id"], "notion_status": got["props"].get(sprop)}
            else:
                sent[it["id"]] = _send(b, it, d, p, tasks, tschema, sprop, done_v, new_v, summarize)
            out["sent"] += 1
        except NotionError as e:
            if e.kind in ("offline", "signed_out", "rate_limited", "answer"):
                error = e
                break
            failed[it["id"]] = it.get("tries", 0) + 1  # (refused or not found: tried again, then dropped)
            error = e
    rows = None
    if error is None or error.kind not in ("offline", "signed_out", "rate_limited", "answer"):
        try:
            rows = b.rows(d["tasks"], p["tasks"]["song"], d["song"])
        except NotionError as e:
            error = e
    unlock = r.lock(LOCK_WAIT, "notion sync")
    try:
        q = queue_of(r)
        now = r.tasks()
        byid = {t["id"]: t for t in now}
        for it in items:  # (what was sent: its page ids and statuses go on the tasks)
            got = sent.get(it["id"])
            if got and got.get("task") in byid:
                byid[got["task"]].update({k: v for k, v in got.items()
                                          if k in ("notion", "notion_status", "notion_was", "notion_stage")})
        left = []
        for x in q:
            if x["id"] in sent:
                continue
            if x["id"] in failed:
                x["tries"] = failed[x["id"]]
                if x["tries"] >= TRIES:
                    continue
            left.append(x)
        pending = {x.get("task") for x in left if x["op"] in ("task.status", "task.create")}
        if rows is not None:
            out["pulled"] = len(rows)
            known = {t.get("notion"): t for t in now if t.get("notion")}
            gone = r.notion_removed()  # (removed here: left in Notion, not brought back)
            title = p["tasks"]["title"]
            stp = _stage_prop(p, tschema)
            for row in rows:
                text = " ".join(str(row["props"].get(title, "")).split())
                status = row["props"].get(sprop)
                try:
                    stage = clean_stage(str(row["props"].get(stp) or "")) if stp else None
                except R3VError:
                    stage = None
                done = _is_done(tschema, sprop, status, done_v)
                t = known.get(row["id"])
                if t is None:
                    if not text or row["id"] in gone:
                        continue
                    t = {"id": r.new_task_id(now), "text": text[:1000], "done": done, "added": now_rfc3339(),
                         "notion": row["id"], "notion_status": status}
                    if stage:
                        t["stage"] = t["notion_stage"] = stage
                    if r.head():
                        t["added_in"] = r.head()
                    if done:
                        t["done_at"] = now_rfc3339()
                    now.append(t)
                    out["added"] += 1
                    continue
                if t["id"] in pending:  # (a change made here hasn't gone yet: it wins)
                    continue
                if text and text != t["text"]:
                    t["text"] = text[:1000]
                if done != bool(t.get("done")):
                    t["done"] = done
                    if done:
                        t["done_at"] = now_rfc3339()
                        if r.head():
                            t["done_in"] = r.head()
                    else:
                        t.pop("done_at", None)
                        t.pop("done_in", None)
                t["notion_status"] = status
                if stage is not None and stage.casefold() != (t.get("notion_stage") or "").casefold():  # (changed in Notion)
                    if stage:
                        t["stage"] = t["notion_stage"] = stage
                    else:
                        t.pop("stage", None)
                        t.pop("notion_stage", None)
        r.save_tasks(now)
        _save_queue(r, left)
        out["left"] = len(left)
        d2 = link_of(r) or d
        d2["synced_at"] = now_rfc3339()
        if error:
            d2["last_error"] = {"code": error.code, "message": str(error), "at": now_rfc3339()}
        else:
            d2.pop("last_error", None)
        stp = _stage_prop(p, tschema)
        if stp and tschema["props"].get(stp):  # (what Notion left out, kept while a task has it: the window shows it)
            have = {o.casefold() for o in tschema["props"][stp].get("options") or []}
            used = {t["stage"] for t in now if t.get("stage")}
            lo = {k: v for k, v in {**d2.get("stages_left_out", {}), **tschema.get("left_out", {})}.items()
                  if k in used and k.casefold() not in have}
            if lo:
                d2["stages_left_out"] = lo
            else:
                d2.pop("stages_left_out", None)
        _save_link(r, d2)
    finally:
        unlock()
    if error:
        out["error"] = {"code": error.code, "message": str(error)}
    if tschema.get("left_out"):  # (stages Notion's Task Type didn't take: left empty there)
        out["stages_left_out"] = tschema["left_out"]
    return out


def _send(b: Backend, it: dict, d: dict, p: dict, tasks: dict, tschema: dict, sprop: str, done_v, new_v,
          summarize) -> dict:
    op = it["op"]
    if op == "comment":
        summary = ""
        if summarize and it.get("version"):
            try:
                summary = summarize(it["version"]) or ""
            except Exception:  # noqa: BLE001  (no summary: the name alone)
                summary = ""
        b.comment(d["song"], comment_text(it.get("title", ""), summary))
        return {}
    if op == "song.status":
        b.update_page(d["song"], {p["songs"]["status"]: it["status"]}, b.schema(d["songs"]))
        return {}
    t = tasks.get(it.get("task", ""))
    if t is None:
        return {}  # (removed since: nothing to do)
    if op == "task.create":
        if t.get("notion"):
            return {}
        status = done_v if t.get("done") else new_v
        props = {p["tasks"]["title"]: t["text"], sprop: status, p["tasks"]["song"]: [d["song"]]}
        stp = _stage_prop(p, tschema)
        sv = _stage_value(b, d["tasks"], tschema, stp, t["stage"]) if stp and t.get("stage") else None
        if sv:
            props[stp] = sv
        page = b.create_page(d["tasks"], props, tschema, p["tasks"].get("icon", ""))
        t["notion"] = page
        got = {"task": t["id"], "notion": page, "notion_status": status}
        return {**got, "notion_stage": t["stage"]} if sv else got
    if op == "task.status":
        if not t.get("notion"):
            return {}
        prev = t.get("notion_status")
        keep: dict = {"task": t["id"]}
        if t.get("done"):
            status = done_v
            if prev is not None and not _is_done(tschema, sprop, prev, done_v):
                keep["notion_was"] = prev  # (to put back if it's unticked)
        else:
            status = t.get("notion_was") or new_v  # (unticked: back to what it was, e.g. In progress)
        props = {sprop: status, p["tasks"]["title"]: t["text"]}
        stp = _stage_prop(p, tschema)
        if stp and (t.get("stage") or "") != (t.get("notion_stage") or ""):
            sv = _stage_value(b, d["tasks"], tschema, stp, t["stage"]) if t.get("stage") else ""
            if sv is not None:
                props[stp] = sv or None  # (none: cleared there too)
                keep["notion_stage"] = t.get("stage") or ""
        b.update_page(t["notion"], props, tschema)
        return {**keep, "notion_status": status}
    return {}


def comment_text(title: str, summary: str) -> str:
    """The session-log comment for a saved version: "drop finally hits: Bass down 6 dB"."""
    return f"{title}: {summary}" if summary else title


