"""``dcm data``, ``dcm action`` and ``dcm deliver``: the song's information
for any other tool (project/songdata.py), and actions that run when
something happens (actions.py)."""

from __future__ import annotations

import os

from .. import actions as acts
from ..project.songdata import as_csv, as_markdown, song_data
from . import output as o
from .session import Session

EXT = {"json": "json", "csv": "csv", "markdown": "md"}


def render(data: dict, fmt: str, table: str) -> str:
    """The song's information as JSON, CSV (one table) or Markdown text."""
    import json

    if fmt == "csv":
        return as_csv(data, table)
    if fmt == "markdown":
        return as_markdown(data)
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def file_name(song: str, fmt: str, table: str) -> str:
    """A file name for it, e.g. "Midnight Drive - versions.csv"."""
    what = table if fmt == "csv" else "DAW Commit"
    safe = "".join(c for c in song if c not in '\\/:*?"<>|').strip() or "Song"
    return f"{safe} - {what}.{EXT[fmt]}"


def cmd_data(args, out: o.Out) -> int:
    """``dcm data [--format json|csv|markdown] [--table versions|tasks] [-o FILE]``: the song's
    versions, branches, tags, notes, summaries and tasks in the published format
    (docs/data-format.md), printed or written to FILE.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    with Session(args, out, False, "data") as r:
        data = song_data(r, summaries=args.summaries)
    text = render(data, args.format, args.table)
    if args.output:
        path = os.path.abspath(args.output)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        out.result("data", {"written": path, "format": args.format}, lambda: out.text(f"wrote {path}"))
    elif out.json:
        out.result("data", data if args.format == "json" else {"format": args.format, "text": text}, lambda: None)
    else:
        out.stdout.write(text)
    return 0


def cmd_action(args, out: o.Out) -> int:
    """``dcm action [list]``, ``add --on EVENT... (--run SCRIPT | --webhook URL)``, ``remove ID``
    or ``test ID``: what runs when something happens in this project (``--all-projects``:
    in every project). Actions are kept in your settings, never in the project.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0, or 1 when a test failed).
    """
    with Session(args, out, False, "action") as r:
        project = "*" if args.all_projects else r.root
        if args.op == "add":
            a = acts.add(project, [e for x in args.on for e in x.split(",") if e], args.run, args.webhook, args.name)
            out.result("action", {"action": a}, lambda: out.text(f"added {a['id']}: on {', '.join(a['on'])}"))
            return 0
        if args.op == "remove":
            if not args.id:
                raise o.usage("usage: dcm action remove <id>")
            acts.remove(args.id)
            out.result("action", {"removed": args.id}, lambda: out.text(f"removed {args.id}"))
            return 0
        if args.op == "test":
            if not args.id:
                raise o.usage("usage: dcm action test <id>")
            ok, said = acts.test(args.id, r.root, r)
            out.result("action", {"tested": args.id, "ok": ok, "said": said}, lambda: out.text(said))
            return 0 if ok else 1
        listed = acts.for_project(r.root)
        log = acts.recent_log(20)

        def text():
            if not listed:
                out.text("no actions: dcm action add --on version.saved --run /path/to/script")
            for a in listed:
                where = "every project" if a["project"] == "*" else "this project"
                out.text(f"{a['id']}  on {', '.join(a['on'])}: {a.get('run') or a.get('webhook')}  ({where})")

        out.result("action", {"actions": listed, "events": acts.EVENTS, "log": log}, text)
    return 0


def cmd_deliver(args, out: o.Out) -> int:
    """``dcm deliver``: sends the queued events to their actions (started on its own after an event)."""
    n = acts.deliver()
    out.result("deliver", {"sent": n}, lambda: out.text(f"sent {n}"))
    return 0


# --- events from commands (each does nothing when no action is set up) ---


def saved(r, how: str, id: str) -> None:
    """version.saved: a version was saved (how: commit, merge, undo or keep)."""
    from ..project.songdata import version_record

    if acts.for_project(r.root, "version.saved"):
        acts.emit(r, "version.saved", {"how": how, "version": version_record(r.header(id), {})})
    from . import notioncmd

    if notioncmd.linked(r):
        notioncmd.on_saved(r, id, version_record(r.header(id), {})["title"])


def tagged(r, id: str, tag: str) -> None:
    """milestone.tagged: a tag was put on a version."""
    from ..project.songdata import version_record

    if acts.for_project(r.root, "milestone.tagged"):
        acts.emit(r, "milestone.tagged", {"tag": tag, "version": version_record(r.header(id), r.labels_of(id))})
    from . import notioncmd

    notioncmd.on_tagged(r, tag)


def task_event(r, event: str, t: dict | None) -> None:
    """task.added or task.done."""
    from ..project.songdata import task_record

    if t and acts.for_project(r.root, event):
        acts.emit(r, event, {"task": task_record(t)})


def notion_task(r, op: str, t: dict | None, before: dict | None) -> None:
    """A task changed: to Notion, when the song is linked."""
    from . import notioncmd

    notioncmd.on_task(r, op, t, before)
