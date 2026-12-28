"""``dcm tag``, ``dcm note`` and ``dcm todo``: milestone tags, notes and
to-dos on versions (kept in .r3v/labels.json; see project/labels.py)."""

from __future__ import annotations

from ..project.labels import SUGGESTED_TAGS
from ..store.manifest import short
from . import output as o
from .session import Session


def labels_json(lab: dict) -> dict:
    """A version's labels for JSON output: only what it has."""
    out = {}
    if lab.get("tags"):
        out["tags"] = list(lab["tags"])
    if lab.get("note"):
        out["note"] = lab["note"]
    if lab.get("todos"):
        out["todos"] = [dict(t) for t in lab["todos"]]
    return out


def _text(out: o.Out, id: str, lab: dict) -> None:
    out.text(f"{short(id)}")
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
