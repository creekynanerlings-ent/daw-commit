"""dcm: the command line. For scripts, the app and the plugin, and AI agents
(--json); the same commands, words and JSON as R3V's r3v.

Everyday (inside a project folder):

    dcm init                       start tracking this Ableton project
    dcm status                     what changed since your last version
    dcm diff [PATH...]             what changed in each file (sets: tracks, devices, clips)
    dcm commit -m "added drums"    commit a version (PATH... for only those changes)
    dcm log [-n N] [BRANCH]        versions, newest first
    dcm log --file PATH            the versions that changed one file (through moves)
    dcm show VERSION               what a version changed, file by file
    dcm check                      the project check: sets, the Live that saved
                                   them, their plugins, where their samples are

Branches and versions:

    dcm branch                     list branches
    dcm branch new NAME [--from BRANCH|VERSION]
    dcm branch archive|unarchive|delete NAME, dcm branch archived
    dcm switch NAME                follow another branch (changes are parked)
    dcm merge NAME [--preview]     merge another branch into yours
    dcm goto VERSION|latest        put the files as a version was (changes are parked)
    dcm keep -m "back to the old mix"   on an older version: make it the latest
    dcm parked [list|bring|discard] [BRANCH[@VERSION]]
    dcm discard [--preview] [PATH...]   throw changes away
    dcm backup VERSION|BRANCH      save a version's set in vc-backups (--collect: a
                                   project of its own with every sample copied in)
    dcm export VERSION [FOLDER]    the same as backup --collect
    dcm verify                     check the history on this computer
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Any

from .. import __version__ as VERSION
from ..project import NothingToSnapshot, R3VError, Repo
from ..project.repo import is_set
from ..store import manifest as mf
from ..store.manifest import short
from . import notioncmd
from . import output as o
from . import sharing as ev
from .branching import cmd_branch, cmd_discard, cmd_goto, cmd_merge, cmd_parked, cmd_switch, cmd_undo
from .labeling import cmd_blame, cmd_bring, cmd_hide, cmd_note, cmd_restore, cmd_star, cmd_tag, cmd_task, cmd_todo, cmd_tracks, task_json
from .listscmd import cmd_lists
from .reading import cmd_check, cmd_diff, cmd_log, cmd_show, cmd_status, cmd_summaries, cmd_verify, not_connected
from .session import Session
from .sharing import cmd_action, cmd_data, cmd_deliver

JSON_COMMANDS = {"tracks", "bring", "blame", "status", "log", "commit", "init", "switch", "goto", "parked", "discard", "verify", "branch",
                 "merge", "undo", "diff", "version", "export", "backup", "keep", "show",
                 "check", "tag", "note", "task", "todo", "star", "hide", "restore", "summaries", "data", "action",
                 "deliver", "notion", "milestones", "stages"}

# Commands that read: they never wait for the project's lock.
READING = {"status", "log", "diff", "verify", "version", "branch-list", "show", "check", "summaries"}


class Parser(argparse.ArgumentParser):
    """An ArgumentParser whose usage errors are CLIErrors, so ``--json`` reports them too."""
    def error(self, message):  # a usage error, as a CLIError (with --json too)
        """Reports a usage error.

        Args:
            message: What's wrong with the command line.

        Raises:
            CLIError: Always, with the usage code.
        """
        raise o.usage(f"usage: {message}")


def build_parser() -> Parser:
    """The ``dcm`` command line: every command and its options.

    ``--wait`` and ``-C`` are taken before or after a command's name.

    Returns:
        The parser.
    """
    # Options every command takes, before or after its name (--json is taken
    # out of the arguments first, as R3V does).
    common = Parser(add_help=False)
    common.add_argument("--wait", type=float, default=argparse.SUPPRESS,
                        help="seconds to wait for another command working on the project")
    common.add_argument("-C", dest="folder", default=argparse.SUPPRESS, help="the project folder (default: here)")
    p = Parser(prog="dcm", description="Version control for Ableton Live projects (R3V's format).",
               formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split("\n\n", 1)[1],
               parents=[common])
    p.add_argument("--json", action="store_true", help="one JSON object on stdout")
    sub = p.add_subparsers(dest="command", parser_class=Parser)
    _add = sub.add_parser
    sub.add_parser = lambda *a, **k: _add(*a, parents=[common], **k)  # type: ignore[method-assign]

    s = sub.add_parser("init", help="start tracking this project")
    s.add_argument("--author", default="")
    sub.add_parser("status", help="what changed since your last version")
    s = sub.add_parser("diff", help="what changed in each file")
    s.add_argument("paths", nargs="*")
    s.add_argument("--from", dest="frm", default="", help="compare two versions: from this one")
    s.add_argument("--to", default="", help="…to this one (default: the files now)")
    s = sub.add_parser("commit", aliases=["save", "snapshot"], help="commit a version")
    s.add_argument("-m", dest="message", action="append", default=[], help="title, then details (repeat)")
    s.add_argument("--local", action="store_true", help="(R3V's: on this computer only; always so here)")
    s.add_argument("--next", default="", metavar="TEXT", help="what to try next: the new version's first to-do")
    s.add_argument("paths", nargs="*")
    s = sub.add_parser("log", help="versions, newest first")
    s.add_argument("branch", nargs="?", default="")
    s.add_argument("-n", type=int, default=0)
    s.add_argument("--first-parent", action="store_true")
    s.add_argument("--all", action="store_true")
    s.add_argument("--file", default="", metavar="PATH", help="only the versions that changed this file")
    s.add_argument("--tag", default="", metavar="NAME", help="only the versions with this tag")
    s.add_argument("--search", default="", metavar="TEXT",
                   help="only versions whose name, details, note, tags, to-dos or summary have this text")
    s.add_argument("--since", default="", metavar="YYYY-MM-DD", help="only versions saved on or after this day")
    s.add_argument("--until", default="", metavar="YYYY-MM-DD", help="only versions saved on or before this day")
    s.add_argument("--starred", action="store_true", help="only starred versions")
    s.add_argument("--hide-hidden", action="store_true", help="leave out the versions hidden in the app")
    s.add_argument("--summaries", action="store_true", help="work out each listed version's summary first (slower)")
    s = sub.add_parser("tag", help="milestone tags: list them, or tag a version")
    s.add_argument("ref", nargs="?", default="", help="the version (a branch's name: its latest)")
    s.add_argument("name", nargs="*")
    s.add_argument("--remove", action="store_true", help="take the tag off")
    s.add_argument("--rename", default=None, metavar="NEW", help="rename the tag NAME on this version to NEW")
    for name, what in (("milestones", "the milestone tags offered in every song"),
                       ("stages", "the task stages offered in every song")):
        s = sub.add_parser(name, help=what)
        s.add_argument("op", nargs="?", default="list",
                       choices=["list", "add", "rename", "remove", "move", "color", "reset"]
                       + (["status"] if name == "milestones" else []))
        s.add_argument("arg", nargs="*")
        s.add_argument("--color", default="", metavar="#RRGGBB", help="for add: its colour")
        s.add_argument("--at", type=int, default=0, metavar="N", help="for add: its place, from 1")
    for name, what in (("star", "star a version"), ("hide", "hide a version from the app's history")):
        s = sub.add_parser(name, help=what)
        s.add_argument("ref")
        s.add_argument("--remove", action="store_true", help="take it off again")
    s = sub.add_parser("restore", help="put files back as they were in a version (the rest stays)")
    s.add_argument("ref")
    s.add_argument("paths", nargs="+", metavar="PATH")
    s.add_argument("--force", action="store_true", help="even if Live has the set open")
    s = sub.add_parser("tracks", help="a set's tracks in a version")
    s.add_argument("ref")
    s.add_argument("set", metavar="SET")
    s = sub.add_parser("blame", help="the version that last changed each track of a set")
    s.add_argument("ref", nargs="?", default="HEAD")
    s.add_argument("set", metavar="SET")
    s = sub.add_parser("bring", help="put one track back as it was in a version (the other tracks stay)")
    s.add_argument("ref")
    s.add_argument("set", metavar="SET")
    s.add_argument("track", help="its id, or its name")
    s.add_argument("--keep-both", action="store_true", help="add it as a copy, keeping today's track")
    s.add_argument("--force", action="store_true", help="even if Live has the set open")
    s = sub.add_parser("note", help="a version's note: show, or set it")
    s.add_argument("ref", nargs="?", default="HEAD")
    s.add_argument("text", nargs="*")
    s.add_argument("--clear", action="store_true", help="remove the note")
    s = sub.add_parser("task", help="the song's tasks: list, add, done, undo, remove, edit, move, stage")
    s.add_argument("op", nargs="?", default="list",
                   choices=["list", "add", "done", "undo", "remove", "edit", "move", "stage"])
    s.add_argument("arg", nargs="*", metavar="TEXT|N")
    s.add_argument("--stage", default=None, help="for add: the task's stage (Recording, Editing, Mixing, Mastering, Admin)")
    s = sub.add_parser("data", help="the song's versions, tags, notes, summaries and tasks, for other tools")
    s.add_argument("--format", choices=["json", "csv", "markdown"], default="json")
    s.add_argument("--table", choices=["versions", "tasks"], default="versions", help="which table, for csv")
    s.add_argument("-o", "--output", default="", metavar="FILE", help="write it to FILE")
    s.add_argument("--summaries", action="store_true", help="work out the summaries not worked out yet first")
    s = sub.add_parser("action", help="what runs when something happens: list, add, remove, test")
    s.add_argument("op", nargs="?", default="list", choices=["list", "add", "remove", "test"])
    s.add_argument("id", nargs="?", default="")
    s.add_argument("--on", action="append", default=[], metavar="EVENT",
                   help="version.saved, milestone.tagged, task.added, task.done (several: repeat or comma)")
    s.add_argument("--run", default="", metavar="SCRIPT", help="a script to run (its full path)")
    s.add_argument("--webhook", default="", metavar="URL", help="a web address to send the event to")
    s.add_argument("--name", default="", help="what to call it")
    s.add_argument("--all-projects", action="store_true", help="for every project, not only this one")
    sub.add_parser("deliver", help="(started on its own) send queued events to their actions")
    notioncmd.add_parser(sub)
    s = sub.add_parser("todo", help="(old) the song's tasks, as dcm todo VERSION add|done|undone|remove")
    s.add_argument("ref")
    s.add_argument("op", choices=["add", "done", "undone", "remove"])
    s.add_argument("arg", nargs="*", metavar="TEXT|N")
    s = sub.add_parser("show", help="what a version changed, file by file")
    s.add_argument("ref", nargs="?", default="HEAD")
    sub.add_parser("check", help="the project check: sets, plugins, samples")
    s = sub.add_parser("branch", help="list, start, archive branches")
    s.add_argument("op", nargs="?", default="list", choices=["list", "new", "archive", "unarchive", "delete", "archived"])
    s.add_argument("name", nargs="*")
    s.add_argument("--from", dest="frm", default="")
    s = sub.add_parser("switch", help="follow another branch")
    s.add_argument("name", nargs="+")
    s.add_argument("--force", action="store_true", help="discard changes instead of parking them; skip the Live check")
    s = sub.add_parser("goto", aliases=["checkout"], help="put the project as a version was")
    s.add_argument("ref")
    s.add_argument("--force", action="store_true", help="discard changes instead of parking them; skip the Live check")
    s = sub.add_parser("keep", help="on an older version: make it the latest (a new version)")
    s.add_argument("-m", dest="message", action="append", default=[], help="title, then details (repeat)")
    s = sub.add_parser("merge", help="merge another branch into yours")
    s.add_argument("name", nargs="+")
    s.add_argument("-m", dest="message", action="append", default=[])
    s.add_argument("--preview", action="store_true")
    _merge_flags(s)
    s.add_argument("--force", action="store_true", help="skip the Live check")
    s = sub.add_parser("undo", help="a new version taking back what one version changed")
    s.add_argument("ref", help="the version to undo (id, HEAD, HEAD~N)")
    s.add_argument("-m", dest="message", action="append", default=[])
    s.add_argument("--preview", action="store_true")
    _merge_flags(s)
    s.add_argument("--force", action="store_true", help="skip the Live check")
    s = sub.add_parser("parked", help="changes kept while you were elsewhere")
    s.add_argument("op", nargs="?", default="list", choices=["list", "bring", "discard", "restore"])
    s.add_argument("place", nargs="?", default="")
    _merge_flags(s)
    s.add_argument("--force", action="store_true", help="skip the Live check")
    s = sub.add_parser("discard", help="throw changes away")
    s.add_argument("paths", nargs="*")
    s.add_argument("--preview", action="store_true")
    s.add_argument("--undo", action="store_true", help="put back what the last discard threw away")
    s.add_argument("--no-keep", action="store_true", help="don't keep what's thrown away for --undo")
    s.add_argument("--force", action="store_true", help="skip the Live check")
    s = sub.add_parser("backup", help="save a version's set as an .als, or as a project with its samples")
    s.add_argument("ref", help="a version, or a branch (its latest version)")
    s.add_argument("--collect", action="store_true",
                   help="a project of its own next to this one, every sample copied in (Collect All and Save)")
    s.add_argument("--out", default="", metavar="FOLDER", help="--collect: the folder to write")
    s = sub.add_parser("export", help="the same as backup --collect")
    s.add_argument("ref")
    s.add_argument("out", nargs="?", default="", metavar="FOLDER")
    sub.add_parser("verify", help="check the history on this computer")
    sub.add_parser("summaries", help="work out every version's summary now (what a search reads)")
    sub.add_parser("version", help="this program's version")
    s = sub.add_parser("serve", help="the app: a page for the browser and the plugin")
    s.add_argument("--port", type=int, default=8765)
    s.add_argument("--open", action="store_true", help="open it in the browser")
    s.add_argument("--idle-exit", type=float, default=0, metavar="SECONDS",
                   help="stop after this long without a request (the plugin starts it so)")
    return p


def _merge_flags(s) -> None:
    """Adds ``--strategy`` and ``--resolve`` to a command that merges (merge, undo, parked).

    Args:
        s: The command's parser.
    """
    s.add_argument("--strategy", default="fail", choices=["fail", "ours", "theirs", "both"],
                   help="when both sides changed the same track or file")
    s.add_argument("--resolve", action="append", default=[], metavar="KEY=CHOICE", help="decide one conflict")


def main(argv: list[str] | None = None, stdout=None, stderr=None) -> int:
    """Runs ``dcm`` with a command line: the entry point of the CLI and the server.

    Args:
        argv: The arguments (default: ``sys.argv[1:]``). ``--json`` anywhere
            makes the output one JSON object.
        stdout: Where results go (default: sys.stdout).
        stderr: Where errors go (default: sys.stderr).

    Returns:
        The exit status: 0, the error's status on an error (2 for a usage
        error), 130 when interrupted.
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    json_mode = "--json" in argv or "-json" in argv
    argv = [a for a in argv if a not in ("--json", "-json")]
    out = o.Out(json_mode, stdout, stderr)
    command = next((a for i, a in enumerate(argv) if not a.startswith("-")
                    and (i == 0 or argv[i - 1] not in ("-C", "--wait"))), "")
    try:
        args = build_parser().parse_args(argv)
        args.json = json_mode
        args.wait = getattr(args, "wait", 10.0)
        args.folder = getattr(args, "folder", ".")
    except o.CLIError as e:
        return out.fail(command or "dcm", e)
    except SystemExit as e:  # --help
        return int(e.code or 0)
    command = {"save": "commit", "snapshot": "commit", "checkout": "goto"}.get(args.command, args.command)
    if not command:
        build_parser().print_help(file=out.stdout)
        return o.EXIT_USAGE
    if args.json and command not in JSON_COMMANDS:
        return out.fail(command, o.usage(f"usage: {command} has no --json"))
    try:
        return COMMANDS[command](args, out) or 0
    except KeyboardInterrupt:
        return 130
    except Exception as e:  # every error is reported, with its code
        return out.fail(command, e)


# --- commands ---


def cmd_init(args, out: o.Out) -> int:
    """``dcm init``: starts tracking the project folder and adds it to the app's list.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    r = Repo.init(args.folder, args.author)
    try:  # the app lists it from now on
        from ..server import registry

        registry.add(r.root)
    except OSError:
        pass
    res = {"project": r.config.name, "folder": r.root, "author": r.config.author, "connected": False,
           "next": [{"command": 'dcm commit -m "First version"', "why": "commit the project as it is"}]}
    out.result("init", res, lambda: out.text(f"tracking {r.root} as {r.config.name!r}\n"
                                            '  next: dcm commit -m "First version"'))
    return 0


def cmd_commit(args, out: o.Out) -> int:
    """``dcm commit``: saves the changes (or only the paths named) as a new version.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).

    Raises:
        CLIError: No message was given, or a path named has no changes.
    """
    message = mf.message(*args.message)
    if not message:
        raise o.usage("usage: a message is required: dcm commit -m \"what changed\"")
    with Session(args, out, True, "commit") as r:
        frm = r.head()
        if args.paths:
            changes = r.status()
            known = {c.path for c in changes} | {c.from_ for c in changes if c.from_}
            only = []
            for p in args.paths:
                p = p.replace(os.sep, "/").strip("/")
                hits = [k for k in known if k == p or k.startswith(p + "/")]
                if not hits:
                    raise o.usage(f"usage: {p}: no changes there")
                only += hits
            r.only = sorted(set(only))
        try:
            m = r.snapshot(message)
        except NothingToSnapshot:
            res: dict[str, Any] = {"action": "nothing-changed", "saved": None, "from": frm, "to": frm, "merged": [],
                                   "relinked": [], "shared": False, "warnings": [not_connected()]}
            out.result("commit", res, lambda: out.text("nothing changed since the last version"))
            return 0
        res = {"action": "local", "saved": o.version_json(m), "from": frm, "to": m.id, "merged": [], "relinked": [],
               "shared": False, "warnings": [not_connected()]}
        if args.next.strip():
            _, t = r.task("add", args.next)
            res["task"] = task_json(t) if t else None
        out.result("commit", res, lambda: out.text(f"committed {short(m.id)}  {mf.title(m.message)}"
                                                   f"  ({m.file_count} files)"))
        ev.saved(r, "commit", m.id)
        if args.next.strip():
            ev.task_event(r, "task.added", t)
            ev.notion_task(r, "add", t, None)
    return 0


def cmd_keep(args, out: o.Out) -> int:
    """``dcm keep``: on an older version, saves it as the new latest version.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).

    Raises:
        CLIError: No message was given.
        R3VError: The project is already on its latest version.
    """
    message = mf.message(*args.message)
    if not message:
        raise o.usage("usage: a message is required: dcm keep -m \"back to the old mix\"")
    with Session(args, out, True, "keep") as r:
        if not r.on_older_version():
            raise R3VError("the project is already on its latest version")
        frm = r.head()
        try:
            m = r.keep_this_version(message)
        except NothingToSnapshot:  # (as the latest has it: now on the latest)
            res: dict[str, Any] = {"action": "nothing-changed", "saved": None, "from": frm, "to": r.head()}
            out.result("keep", res, lambda: out.text("it is the same as the latest version: now on the latest"))
            return 0
        res = {"action": "local", "saved": o.version_json(m), "from": frm, "to": m.id}
        out.result("keep", res, lambda: out.text(f"committed {short(m.id)}  {mf.title(m.message)}: "
                                                 f"version {short(frm)} is the latest again"))
        ev.saved(r, "keep", m.id)
    return 0


def cmd_export(args, out: o.Out) -> int:
    """``dcm export``: the same as ``dcm backup --collect``.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    args.collect = True  # (R3V's export: a project of its own, with its samples)
    return cmd_backup(args, out, "export")


def cmd_backup(args, out: o.Out, name: str = "backup") -> int:
    """``dcm backup``: saves a version's sets as ``.als`` files in vc-backups, or with
    ``--collect`` as a project of its own with every sample copied in.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).
        name: The command's name in the result (``backup`` or ``export``).

    Returns:
        The exit status (0).
    """
    with Session(args, out, False, name) as r:
        id, _ = r.resolve_version_or_branch(args.ref)
        if args.collect:
            m = r.load(id)
            folder = os.path.abspath(args.out or r.export_folder(m))
            r.export(m.id, folder)
            sets = [os.path.join(folder, *f.path.split("/")) for f in m.files or [] if is_set(f.path)]
            out.result(name, {"kind": "collect", "version": m.id, "folder": folder, "files": sets},
                       lambda: out.text(f"wrote version {short(m.id)} with its samples to {folder}"))
        else:
            m, files = r.backup_sets(args.ref)
            out.result("backup", {"kind": "save", "version": m.id, "files": files},
                       lambda: out.lines([f"saved {f}" for f in files]))
    return 0


def cmd_version(args, out: o.Out) -> int:
    """``dcm version``: this program's version, R3V format and platform.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    from ..buildinfo import test_build

    build = test_build()
    out.result("version", {"version": VERSION, "format": mf.FORMAT, "platform": sys.platform, "build": build},
               lambda: out.text(f"dcm {VERSION}{f' ({build})' if build else ''} (R3V format {mf.FORMAT}, {sys.platform})"))
    return 0


def cmd_serve(args, out: o.Out) -> int:
    """``dcm serve``: runs the app's server until stopped.

    Args:
        args: The parsed command line.
        out: Where the result goes (text, or one JSON object with --json).

    Returns:
        The exit status (0).
    """
    from ..server.app import serve

    serve(args.port, open_browser=args.open, idle_exit=args.idle_exit)
    return 0


COMMANDS = {
    "init": cmd_init, "status": cmd_status, "diff": cmd_diff, "commit": cmd_commit,
    "log": cmd_log, "show": cmd_show, "summaries": cmd_summaries, "check": cmd_check, "keep": cmd_keep, "branch": cmd_branch,
    "switch": cmd_switch, "goto": cmd_goto, "merge": cmd_merge, "undo": cmd_undo, "parked": cmd_parked,
    "discard": cmd_discard, "export": cmd_export, "backup": cmd_backup, "verify": cmd_verify,
    "version": cmd_version, "serve": cmd_serve, "tag": cmd_tag, "note": cmd_note, "task": cmd_task, "todo": cmd_todo,
    "data": cmd_data, "action": cmd_action, "deliver": cmd_deliver,
    "notion": notioncmd.cmd_notion,
    "star": cmd_star, "hide": cmd_hide, "restore": cmd_restore, "tracks": cmd_tracks, "bring": cmd_bring, "blame": cmd_blame,
    "milestones": cmd_lists, "stages": cmd_lists,
}


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
