"""``dcm tag``, ``dcm note`` and ``dcm task``: milestone tags and notes on
versions (kept in .r3v/labels.json; see project/labels.py), and the song's
tasks (.r3v/tasks.json; see project/tasks.py)."""

from __future__ import annotations

from ..project import blame as blaming
from ..project import bring as bringing
from ..project.labels import clean_tag
from ..server import settings
from ..store.manifest import short
from . import output as o
from . import sharing as ev
from .session import Session, guard_live


def labels_json(lab: dict) -> dict:
    """A version's labels for JSON output: only what it has."""
    out: dict = {}
    if lab.get("tags"):
        out["tags"] = list(lab["tags"])
    if lab.get("note"):
        out["note"] = lab["note"]
    if lab.get("star"):
        out["star"] = True
    if lab.get("hidden"):
        out["hidden"] = True
    return out


def _text(out: o.Out, id: str, lab: dict) -> None:
    marks = " ".join(m for m, k in (("★ starred", "star"), ("(hidden)", "hidden")) if lab.get(k))
    out.text(f"{short(id)}" + (f"  {marks}" if marks else ""))
    if lab.get("tags"):
        out.text("  tags: " + ", ".join(lab["tags"]))
    if lab.get("note"):
        for line in lab["note"].split("\n"):
            out.text("  " + line)


def cmd_tag(args, out: o.Out) -> int:
    """``dcm tag``: lists the tags; ``dcm tag VERSION NAME`` adds one (``--remove``: takes it off).

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    name = " ".join(args.name)
    if not args.ref:
        with Session(args, out, False, "tag") as r:
            tags = r.tags()
            res: dict = {"tags": [{"name": t, "versions": ids} for t, ids in tags.items()],
                   "suggested": [m["name"] for m in settings.load()["milestones"]]}

            def text():
                if not tags:
                    out.text('no tags yet: dcm tag <version> "Mix"')
                for t, ids in tags.items():
                    out.text(f"{t}: {', '.join(short(i) for i in ids)}")

            out.result("tag", res, text)
        return 0
    if not name:
        raise o.usage('usage: dcm tag <version> <name>, e.g. dcm tag HEAD "Sent to label"')
    if args.rename is not None:
        with Session(args, out, True, "tag") as r:
            id, lab = r.rename_tag(args.ref, name, args.rename)
            out.result("tag", {"version": id, **labels_json(lab)}, lambda: _text(out, id, lab))
        return 0
    with Session(args, out, True, "tag") as r:
        id, lab = r.tag(args.ref, name, args.remove)
        res = {"version": id, **labels_json(lab)}
        out.result("tag", res, lambda: _text(out, id, lab))
        if not args.remove:
            ev.tagged(r, id, clean_tag(name))
    return 0


def cmd_note(args, out: o.Out) -> int:
    """``dcm note VERSION``: shows a version's note and to-dos; with text, sets the note (``--clear``: removes it).

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    text = " ".join(args.text)
    if not text and not args.clear:
        with Session(args, out, False, "note") as r:
            id = r.resolve(args.ref)
            lab = r.labels_of(id)
            out.result("note", {"version": id, **labels_json(lab)}, lambda: _text(out, id, lab))
        return 0
    with Session(args, out, True, "note") as r:
        id, lab = r.set_note(args.ref, "" if args.clear else text)
        out.result("note", {"version": id, **labels_json(lab)}, lambda: _text(out, id, lab))
    return 0


def task_json(t: dict) -> dict:
    """A task for JSON output."""
    return {k: t[k] for k in ("id", "text", "done", "added", "added_in", "done_at", "done_in", "stage") if t.get(k) is not None}


def _tasks_text(out: o.Out, tasks: list[dict]) -> None:
    if not tasks:
        out.text('no tasks yet: dcm task add "new bridge"')
    for i, t in enumerate(tasks, 1):
        done = f"  (done in {short(t['done_in'])})" if t.get("done") and t.get("done_in") else ""
        stage = f"  [{t['stage']}]" if t.get("stage") else ""
        out.text(f"{i}. [{'x' if t.get('done') else ' '}] {t.get('text', '')}{stage}{done}")


def cmd_task(args, out: o.Out) -> int:
    """``dcm task [list]`` or ``dcm task add TEXT [--stage S] | done N | undo N | remove N | edit N TEXT
    | move N TO | stage N STAGE``:
    the song's tasks, the same on every branch and version (N: as listed, from 1, or a task's id).

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    return _task(args, out, args.op, " ".join(args.arg), "task", getattr(args, "stage", None))


def _task(args, out: o.Out, op: str, arg: str, command: str, stage: str | None = None) -> int:
    if op == "list":
        with Session(args, out, False, command) as r:
            tasks = r.tasks()
            out.result(command, {"tasks": [task_json(t) for t in tasks]}, lambda: _tasks_text(out, tasks))
        return 0
    if not arg.strip():
        raise o.usage("usage: dcm task add <text> (or done|undo|remove <number>, edit <number> <text>, "
                      "move <number> <place>, stage <number> <stage|none>)")
    with Session(args, out, True, command) as r:
        before = None if op == "add" else _which(r, arg.partition(" ")[0] if op in ("edit", "move", "stage") else arg)
        before = dict(before) if before else None
        was_done = op == "done" and bool(before and before.get("done"))
        tasks, t = r.task(op, arg, {"stage": stage} if op == "add" and stage else None)
        res = {"tasks": [task_json(x) for x in tasks], "task": task_json(t) if t else None}
        out.result(command, res, lambda: _tasks_text(out, tasks))
        if op == "add" or (op == "done" and not was_done):
            ev.task_event(r, "task.added" if op == "add" else "task.done", t)
        ev.notion_task(r, op, t, before)
    return 0


def _which(r, arg: str) -> dict | None:
    """The task a done/undo/remove names, as it is now (None when there's none)."""
    try:
        tasks = r.tasks()
        return tasks[r._find_task(tasks, arg)]
    except Exception:  # noqa: BLE001  (r.task says what's wrong)
        return None


def cmd_todo(args, out: o.Out) -> int:
    """``dcm todo VERSION add TEXT | done N | undone N | remove N``: the old way to change
    to-dos, kept for scripts. To-dos are now the song's tasks (``dcm task``), so VERSION
    no longer matters.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    op = {"undone": "undo"}.get(args.op, args.op)
    return _task(args, out, op, " ".join(args.arg), "todo")


def cmd_star(args, out: o.Out) -> int:
    """``dcm star VERSION``: stars a version (``--remove``: takes the star off)."""
    return _mark(args, out, "star", "star")


def cmd_hide(args, out: o.Out) -> int:
    """``dcm hide VERSION``: hides a version from the app's history (``--remove``: shows it again). Nothing is deleted."""
    return _mark(args, out, "hide", "hidden")


def _mark(args, out: o.Out, command: str, what: str) -> int:
    with Session(args, out, True, command) as r:
        id, lab = r.mark(args.ref, what, not args.remove)
        out.result(command, {"version": id, **labels_json(lab)}, lambda: _text(out, id, lab))
    return 0


def cmd_restore(args, out: o.Out) -> int:
    """``dcm restore VERSION PATH...``: puts files back as they were in a version; the rest stays.
    What they are now is kept: ``dcm discard --undo`` brings it back.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    with Session(args, out, True, "restore") as r:
        guard_live(r, args.force, "restoring rewrites the project's files")
        id, paths = r.restore_from(args.ref, args.paths)
        out.result("restore", {"version": id, "restored": paths, "can_undo": True},
                   lambda: out.lines([f"restored {p} from {short(id)}" for p in paths], "nothing restored"))
    return 0


def cmd_tracks(args, out: o.Out) -> int:
    """``dcm tracks VERSION SET``: a set's tracks in a version, and whether today's set has each.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    with Session(args, out, False, "tracks", lock=False) as r:
        res = bringing.tracks(r, args.ref, args.set)
        out.result("tracks", res, lambda: out.lines(
            [f"{t['id']:>4}  {t['name']}{'' if t['here'] else '  (not in the set now)'}" for t in res["tracks"]],
            "no tracks"))
    return 0


def cmd_bring(args, out: o.Out) -> int:
    """``dcm bring VERSION SET TRACK``: puts one track (a group with its tracks) back as it was in a version.
    The other tracks stay as they are; ``dcm discard --undo`` takes it back.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    with Session(args, out, True, "bring") as r:
        guard_live(r, args.force, "bringing a track back rewrites the set")
        res = bringing.bring(r, args.ref, args.set, args.track, args.keep_both)
        out.result("bring", res, lambda: out.lines(
            [f"brought back {n} from {short(res['version'])}" for n in res["tracks"]]
            + [f"put back {p}" for p in res["samples"]], "nothing brought back"))
    return 0


def cmd_blame(args, out: o.Out) -> int:
    """``dcm blame VERSION SET``: the version that last changed each track, on the way to a version.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    with Session(args, out, False, "blame", lock=False) as r:
        res = blaming.blame(r, args.ref, args.set)
        out.result("blame", res, lambda: out.lines(
            [f"{short(t['changed']['version'])}  {t['changed']['time'][:10]}  {t['changed']['author']:<10}  {t['name']}"
             for t in res["tracks"]], "no tracks"))
    return 0
