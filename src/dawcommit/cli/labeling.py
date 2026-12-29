"""``dcm tag``, ``dcm note`` and ``dcm todo``: milestone tags, notes and
to-dos on versions (kept in .r3v/labels.json; see project/labels.py)."""

from __future__ import annotations

from ..project.labels import SUGGESTED_TAGS
from ..store.manifest import short
from . import output as o
from .session import Session, guard_live


def labels_json(lab: dict) -> dict:
    """A version's labels for JSON output: only what it has."""
    out: dict = {}
    if lab.get("tags"):
        out["tags"] = list(lab["tags"])
    if lab.get("note"):
        out["note"] = lab["note"]
    if lab.get("todos"):
        out["todos"] = [dict(t) for t in lab["todos"]]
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
    for i, t in enumerate(lab.get("todos", []), 1):
        out.text(f"  {i}. [{'x' if t.get('done') else ' '}] {t.get('text', '')}")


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
            res = {"tags": [{"name": t, "versions": ids} for t, ids in tags.items()], "suggested": SUGGESTED_TAGS}

            def text():
                if not tags:
                    out.text('no tags yet: dcm tag <version> "Mix"')
                for t, ids in tags.items():
                    out.text(f"{t}: {', '.join(short(i) for i in ids)}")

            out.result("tag", res, text)
        return 0
    if not name:
        raise o.usage('usage: dcm tag <version> <name>, e.g. dcm tag HEAD "Sent to label"')
    with Session(args, out, True, "tag") as r:
        id, lab = r.tag(args.ref, name, args.remove)
        res = {"version": id, **labels_json(lab)}
        out.result("tag", res, lambda: _text(out, id, lab))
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


def cmd_todo(args, out: o.Out) -> int:
    """``dcm todo VERSION add TEXT | done N | undone N | remove N``: a version's to-dos.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    arg = " ".join(args.arg)
    if not arg:
        raise o.usage("usage: dcm todo <version> add <text> (or done|undone|remove <number>)")
    with Session(args, out, True, "todo") as r:
        id, lab = r.todo(args.ref, args.op, arg)
        out.result("todo", {"version": id, **labels_json(lab)}, lambda: _text(out, id, lab))
    return 0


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
