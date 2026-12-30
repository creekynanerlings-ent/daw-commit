"""The song's tasks: one list for the whole project, the same on every
branch and version.

Kept beside the history in ``.r3v/tasks.json`` (R3V leaves it alone, and it
changes no version)::

    {"format": 1, "tasks": [{"id": "t-3f9a1c2e", "text": "new bridge",
     "done": true, "added": "2026-12-29T20:00:00Z", "done_at": "...",
     "done_in": "<version id>", "stage": "Mixing"}], "moved_todos": true}

The list's order is the song's order (you can move a task). A task's stage
says which part of the work it is (Recording, Editing, Mixing, Mastering,
Admin, or another name, as Notion's Task Type may have); it's optional.

Before this, a to-do belonged to one version (in labels.json), and vanished
when you switched branch or went back. The first time tasks are read, those
to-dos move into the song's list once (``moved_todos``): open ones stay
open, done ones stay done, and the same text twice is one task (done if it
was done anywhere). labels.json is left as it was.

``notion_removed``: the Notion pages of tasks removed here (they stay in
Notion), so a sync doesn't bring them back. Written with the removal itself.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from typing import TYPE_CHECKING

from ..store.store import write_atomic
from .labels import MAX_TEXT, LabelsError
from .repo import R3VError, now_rfc3339

if TYPE_CHECKING:
    from . import Repo

TASKS_FILE = "tasks.json"
FORMAT = 1
REMOVED_KEPT = 5000  # (the Notion pages of removed tasks kept, newest)
MAX_TASKS = 2000
STAGES = ("Recording", "Editing", "Mixing", "Mastering", "Admin")
MAX_STAGE = 40


class TasksError(R3VError):
    """tasks.json can't be read: what's in it is kept, and nothing is written over it."""


def _clean(text: str) -> str:
    t = " ".join(text.split())
    if not t:
        raise R3VError("a task needs some text")
    if len(t) > MAX_TEXT:
        raise R3VError(f"a task is at most {MAX_TEXT} characters")
    return t


def clean_stage(stage: str) -> str:
    """A stage, as kept: one of STAGES in its own case when it's one of them;
    "" for none ("", "none")."""
    s = " ".join(str(stage).split())
    if not s or s.casefold() == "none":
        return ""
    for k in STAGES:
        if k.casefold() == s.casefold():
            return k
    if len(s) > MAX_STAGE:
        raise R3VError(f"a stage is at most {MAX_STAGE} characters")
    return s


def _new_id(taken: set[str]) -> str:
    while True:
        id = "t-" + secrets.token_hex(4)
        if id not in taken:
            return id


class TasksMixin:
    """The song's task list (see the module's docstring)."""

    def _tasks_path(self: Repo) -> str:
        return os.path.join(self.dir, TASKS_FILE)

    def _read_tasks(self: Repo) -> dict | None:
        """What tasks.json holds, or None when there's no file yet.

        Raises:
            TasksError: when the file is there but can't be read.
        """
        try:
            with open(self._tasks_path(), encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            return None
        except (OSError, ValueError) as e:
            raise TasksError(f"{TASKS_FILE} can't be read ({e}); the tasks are left as they are") from None
        if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
            raise TasksError(f"{TASKS_FILE} isn't what it should be; the tasks are left as they are")
        return data

    def _moved_todos(self: Repo) -> list[dict]:
        """The to-dos versions had (in labels.json), as song tasks: oldest
        version first, the same text once (done if done anywhere)."""
        try:
            versions = self.labels()
        except LabelsError:
            return []
        found: list[tuple[str, str, dict]] = []  # (time, version, to-do)
        for vid, lab in versions.items():
            todos = lab.get("todos") or []
            if not todos:
                continue
            try:
                when = self.header(vid).time
            except (R3VError, OSError, ValueError):
                when = ""
            found += [(when, vid, t) for t in todos if isinstance(t, dict) and str(t.get("text", "")).strip()]
        found.sort(key=lambda x: x[0])
        tasks: list[dict] = []
        by_text: dict[str, dict] = {}
        taken: set[str] = set()
        for when, vid, t in found:
            text = " ".join(str(t["text"]).split())[:MAX_TEXT]
            key = text.casefold()
            task = by_text.get(key)
            if task is None:
                # (an id from the text: the same every time they're read, before the first change writes them)
                id = "t-" + hashlib.sha256(key.encode()).hexdigest()[:8]
                task = {"id": id if id not in taken else _new_id(taken), "text": text, "done": False, "added": when or now_rfc3339(),
                        "added_in": vid}
                taken.add(task["id"])
                by_text[key] = task
                tasks.append(task)
            if t.get("done") and not task["done"]:
                task.update(done=True, done_in=vid, done_at=when or task["added"])
        return tasks

    def tasks(self: Repo) -> list[dict]:
        """The song's tasks, in the song's order (as added, unless moved).

        Before tasks.json exists, the versions' old to-dos are read as the
        song's tasks (with the same ids each time); the first change writes them.

        Raises:
            TasksError: when tasks.json is there but can't be read.
        """
        data = self._read_tasks()
        if data is not None:
            return [t for t in data["tasks"] if isinstance(t, dict) and t.get("id") and "text" in t]
        return self._moved_todos()

    def notion_removed(self: Repo) -> set[str]:
        """The Notion pages of tasks removed here (a sync leaves them be)."""
        try:
            data = self._read_tasks() or {}
        except TasksError:
            return set()
        return {x for x in data.get("notion_removed") or [] if isinstance(x, str)}

    def _save_tasks(self: Repo, tasks: list[dict], removed: str = "") -> None:
        try:
            old = self._read_tasks() or {}
        except TasksError:
            old = {}
        gone = [x for x in old.get("notion_removed") or [] if isinstance(x, str)]
        if removed and removed not in gone:
            gone.append(removed)
        data: dict = {"format": FORMAT, "tasks": tasks, "moved_todos": True}
        if gone:
            data["notion_removed"] = gone[-REMOVED_KEPT:]
        write_atomic(self._tasks_path(), (json.dumps(data, indent=1, ensure_ascii=False) + "\n").encode())

    def _find_task(self: Repo, tasks: list[dict], which: str) -> int:
        """The index of a task given by its number (from 1, as listed) or its id."""
        w = which.strip()
        for i, t in enumerate(tasks):
            if t["id"] == w:
                return i
        try:
            n = int(w)
        except ValueError:
            raise R3VError(f"no task {w}: give its number (1 to {len(tasks)}) or its id") from None
        if not 1 <= n <= len(tasks):
            raise R3VError(f"no task {n}: the song has {len(tasks)}" if tasks else "the song has no tasks yet")
        return n - 1

    def rename_stage(self: Repo, old: str, new: str) -> list[tuple[dict, dict]]:
        """Gives every task with stage old (case ignored) the stage new.

        Returns:
            Each task changed, as (now, before); [] when none had it (nothing is written).

        Raises:
            TasksError: tasks.json can't be read.
        """
        o, n = " ".join(old.split()).casefold(), clean_stage(new)
        tasks = self.tasks()
        changed = []
        for t in tasks:
            if (t.get("stage") or "").casefold() == o and o:
                before = dict(t)
                if n:
                    t["stage"] = n
                else:
                    t.pop("stage", None)
                changed.append((t, before))
        if changed:
            self._save_tasks(tasks)
        return changed

    def task(self: Repo, op: str, arg: str, fields: dict | None = None) -> tuple[list[dict], dict | None]:
        """Changes the song's tasks: add TEXT, or done/undo/remove a task (by
        number from 1, or id), or edit WHICH TEXT, move WHICH TO (TO: the
        place, from 1) or stage WHICH STAGE ("none": no stage). fields: for
        add, extra keys to keep (such as where it came from, or its stage).

        Returns:
            Every task now, and the one changed (None when removed).
        """
        tasks = [dict(t) for t in self.tasks()]
        if op == "add":
            if len(tasks) >= MAX_TASKS:
                raise R3VError(f"a song can have at most {MAX_TASKS} tasks: remove some done ones first")
            t = {"id": _new_id({x["id"] for x in tasks}), "text": _clean(arg), "done": False, "added": now_rfc3339()}
            head = self.head()
            if head:
                t["added_in"] = head
            extra = dict(fields or {})
            if "stage" in extra:
                stage = clean_stage(extra.pop("stage") or "")
                if stage:
                    t["stage"] = stage
            t.update({k: v for k, v in extra.items() if k not in t})
            tasks.append(t)
            self._save_tasks(tasks)
            return tasks, t
        if op == "edit":
            which, _, text = arg.partition(" ")
            i = self._find_task(tasks, which)
            tasks[i]["text"] = _clean(text)
            self._save_tasks(tasks)
            return tasks, tasks[i]
        if op == "stage":
            which, _, stage = arg.partition(" ")
            i = self._find_task(tasks, which)
            s = clean_stage(stage)
            if s:
                tasks[i]["stage"] = s
            else:
                tasks[i].pop("stage", None)
            self._save_tasks(tasks)
            return tasks, tasks[i]
        if op == "move":
            which, _, to = arg.partition(" ")
            i = self._find_task(tasks, which)
            try:
                n = int(to.strip())
            except ValueError:
                raise R3VError("move a task to a place: dcm task move 3 1 (task 3 to the top)") from None
            n = min(max(n, 1), len(tasks))
            t = tasks.pop(i)
            tasks.insert(n - 1, t)
            self._save_tasks(tasks)
            return tasks, t
        i = self._find_task(tasks, arg)
        if op == "remove":
            gone = tasks.pop(i)
            self._save_tasks(tasks, removed=gone.get("notion", ""))
            return tasks, None
        t = tasks[i]
        if op == "done":
            if not t.get("done"):
                t.update(done=True, done_at=now_rfc3339())
                head = self.head()
                if head:
                    t["done_in"] = head
        elif op == "undo":
            t["done"] = False
            t.pop("done_at", None)
            t.pop("done_in", None)
        else:
            raise R3VError(f"unknown task change {op!r}")
        self._save_tasks(tasks)
        return tasks, t

    def save_tasks(self: Repo, tasks: list[dict]) -> None:
        """Writes the whole list, as given (for Notion's sync, under the project's lock)."""
        self._save_tasks(tasks)

    def new_task_id(self: Repo, tasks: list[dict]) -> str:
        """An id no task in tasks has."""
        return _new_id({x["id"] for x in tasks})

    def open_tasks(self: Repo) -> int:
        """How many of the song's tasks aren't done (0 when they can't be read)."""
        try:
            return sum(1 for t in self.tasks() if not t.get("done"))
        except TasksError:
            return 0
