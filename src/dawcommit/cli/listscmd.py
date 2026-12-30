"""``dcm milestones`` and ``dcm stages``: the milestone tags and task stages
offered in every song on this computer (kept in the settings folder).

Renaming one renames it in every song on the app's list too: the versions
tagged with a milestone, and the tasks with a stage. A song that can't be
changed (its drive isn't there, it's busy, its file can't be read) is left
as it was and named in the result.
"""

from __future__ import annotations

from ..project import R3VError, Repo
from ..server import registry, settings
from . import output as o

USAGE = ("usage: dcm {kind} [list] | add NAME [--color #rrggbb] [--at N] | rename OLD NEW | remove NAME"
         " | move NAME N | color NAME #rrggbb{status} | reset")


def cmd_lists(args, out: o.Out) -> int:
    """``dcm milestones`` / ``dcm stages``: lists or changes the list (see the module).

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    kind = args.command
    op = args.op
    a = args.arg
    usage = USAGE.format(kind=kind, status=" | status NAME STATUS|none|auto" if kind == "milestones" else "")
    if op == "list":
        items = settings.load()[kind]
        out.result(kind, {kind: items}, lambda: _text(out, items))
        return 0
    need = {"add": 1, "rename": 2, "remove": 1, "move": 2, "color": 2, "status": 2, "reset": 0}
    if op not in need or len(a) < need[op] or (op == "status" and kind != "milestones"):
        raise o.usage(usage)
    if op == "add":
        items, done = settings.change_list(kind, "add", " ".join(a), color=args.color or "", pos=args.at or 0)
    elif op == "rename":
        # The songs first, then the list: stopped part-way, the list still has
        # the old name, and renaming again finishes it.
        old, new = settings.check_rename(kind, a[0], " ".join(a[1:]))
        songs, skipped = rename_everywhere(kind, old, new, args.wait) if old != new else ([], [])
        items, done = settings.change_list(kind, "rename", old, to=new)
    elif op == "move":
        try:
            pos = int(a[-1])
        except ValueError:
            raise o.usage(usage) from None
        items, done = settings.change_list(kind, "move", " ".join(a[:-1]), pos=pos)
    elif op == "color":
        items, done = settings.change_list(kind, "color", " ".join(a[:-1]), color=a[-1])
    elif op == "status":
        st = a[-1]
        items, done = settings.change_list(kind, "status", " ".join(a[:-1]),
                                           status=None if st == "auto" else "" if st == "none" else st)
    else:
        items, done = settings.change_list(kind, op, " ".join(a))
    res: dict = {kind: items}
    if op == "rename":
        res["songs"], res["skipped"] = songs, skipped
    elif op == "remove":
        res["removed"] = done
    out.result(kind, res, lambda: _text(out, items, res))
    return 0


def rename_everywhere(kind: str, old: str, new: str, wait: float = 10.0) -> tuple[list[dict], list[dict]]:
    """Renames a milestone (on versions) or a stage (on tasks) in every song on the app's list.

    Returns:
        The songs changed ({"name", "path", "count"}) and those left as they were
        ({"name", "path", "why"}).
    """
    changed: list[dict] = []
    skipped: list[dict] = []
    for p in registry.listed():
        if p.get("missing"):
            continue  # (its drive isn't here: it keeps the old name; renaming again later fixes it)
        name = p.get("name", "")
        try:
            r = Repo.open(p["path"])
            release = r.lock(wait, kind)
        except (R3VError, OSError) as e:
            skipped.append({"name": name, "path": p["path"], "why": str(e)})
            continue
        try:
            if kind == "milestones":
                count = r.rename_tag_everywhere(old, new)
            else:
                moved = r.rename_stage(old, new)
                count = len(moved)
                if moved:
                    from . import notioncmd

                    for t, before in moved:
                        notioncmd.on_task(r, "stage", t, before)
        except (R3VError, OSError) as e:
            skipped.append({"name": name, "path": p["path"], "why": str(e)})
            continue
        finally:
            release()
        if count:
            changed.append({"name": name, "path": p["path"], "count": count})
    return changed, skipped


def _text(out: o.Out, items: list[dict], res: dict | None = None) -> None:
    for i, x in enumerate(items, 1):
        extra = ""
        if "status" in x:
            extra = f"  (Notion: {x['status'] or 'doesn’t move the card'})"
        out.text(f"{i}. {x['name']}  {x['color']}{extra}")
    for s in (res or {}).get("songs", []):
        out.text(f"  renamed in {s['name']} ({s['count']})")
    for s in (res or {}).get("skipped", []):
        out.text(f"  not changed in {s['name']}: {s['why']}")
