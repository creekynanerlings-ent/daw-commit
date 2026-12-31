"""The window's settings for this computer (not the song): kept in the
settings folder's ``settings.json``.

- ``appearance``: "dark" (the default, like Live), "light", or "system"
  (follows the computer).
- ``milestones``: the milestone tags offered for versions, in order, each
  ``{"name", "color"}`` (a colour code, "#a678ff"), and optionally
  ``"status"``: the Notion Status the song's card moves to when a version is
  tagged with it ("" for none; no key: the Notion template's own choice).
- ``stages``: the task stages offered, in order, each ``{"name", "color"}``.
- ``check_updates``: whether the window looks for a newer release on GitHub
  (off unless turned on; see ``updates``).
- ``tab_order``: the window's tabs in the order you dragged them into, by
  name ("changes", "tasks", "branches", "history"); a missing or broken one
  is the usual order, and tabs it leaves out come last.

Every song on the computer shares the lists. Settings files from before the
lists keep the defaults.
"""

from __future__ import annotations

import json
import os
import re

from ..project.labels import clean_tag
from ..project.repo import R3VError
from ..store.store import write_atomic
from .registry import config_dir

FILE = "settings.json"
APPEARANCES = ("dark", "light", "system")
DEFAULT_MILESTONES = [{"name": n, "color": "#a678ff"}
                      for n in ("Demo", "Arrangement locked", "Mix", "Sent to label", "Master", "Released")]
DEFAULT_STAGES = [{"name": "Recording", "color": "#ff9a76"}, {"name": "Editing", "color": "#b7adc9"},
                  {"name": "Mixing", "color": "#93b2ff"}, {"name": "Mastering", "color": "#ff7ad9"},
                  {"name": "Admin", "color": "#f2c46d"}]
TABS = ("changes", "tasks", "branches", "history")
DEFAULTS: dict = {"appearance": "dark", "milestones": DEFAULT_MILESTONES, "stages": DEFAULT_STAGES, "check_updates": False,
                  "tab_order": list(TABS)}
LISTS = ("milestones", "stages")
MAX_ITEMS = 40
MAX_STAGE = 40
COLOR = re.compile(r"#[0-9a-fA-F]{6}")


def _path() -> str:
    return os.path.join(config_dir(), FILE)


def clean_name(kind: str, name: str) -> str:
    """A milestone or stage name, as kept (spaces trimmed and collapsed).

    Raises:
        R3VError: it's empty, too long, or (a milestone) can't be a tag.
    """
    if kind == "milestones":
        return clean_tag(name)
    s = " ".join(str(name).split())
    if not s or s.casefold() == "none":
        raise R3VError("a stage needs a name")
    if len(s) > MAX_STAGE:
        raise R3VError(f"a stage is at most {MAX_STAGE} characters")
    return s


def clean_color(color: str) -> str:
    """A colour code as kept: "#rrggbb", lower case.

    Raises:
        R3VError: it isn't one.
    """
    c = str(color).strip()
    if not c.startswith("#"):
        c = "#" + c
    if not COLOR.fullmatch(c):
        raise R3VError(f'"{color}" isn\'t a colour: give a code like #ff8a3d')
    return c.lower()


def _items(kind: str, raw) -> list[dict]:
    """A list as read (bad entries left out); the defaults when it isn't there."""
    if not isinstance(raw, list):
        return [dict(x) for x in DEFAULTS[kind]]
    out: list[dict] = []
    seen: set[str] = set()
    for x in raw:
        if not isinstance(x, dict):
            continue
        try:
            name = clean_name(kind, str(x.get("name", "")))
            color = clean_color(str(x.get("color", "")))
        except R3VError:
            continue
        if name.casefold() in seen:
            continue
        seen.add(name.casefold())
        item = {"name": name, "color": color}
        if kind == "milestones" and isinstance(x.get("status"), str):
            item["status"] = x["status"]
        out.append(item)
    return out[:MAX_ITEMS]


def load() -> dict:
    """The settings, with defaults for what isn't set (or can't be read)."""
    try:
        with open(_path(), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    out = {"appearance": data.get("appearance") if data.get("appearance") in APPEARANCES else DEFAULTS["appearance"]}
    for kind in LISTS:
        out[kind] = _items(kind, data.get(kind))
    out["check_updates"] = data.get("check_updates") is True
    out["tab_order"] = tab_order(data.get("tab_order"))
    return out


def tab_order(v) -> list[str]:
    """A tab order as kept: the known tabs in the order given, once each,
    then any it left out in the usual order."""
    seen: list[str] = []
    for t in v if isinstance(v, list) else []:
        if isinstance(t, str) and t in TABS and t not in seen:
            seen.append(t)
    return seen + [t for t in TABS if t not in seen]


def _write(s: dict) -> None:
    os.makedirs(config_dir(), exist_ok=True)
    write_atomic(_path(), (json.dumps(s, indent=1, ensure_ascii=False) + "\n").encode())


def save(**changes) -> dict:
    """Changes settings; the whole set now."""
    s = load()
    for k, v in changes.items():
        if k == "appearance":
            if v not in APPEARANCES:
                raise ValueError(f"appearance: one of {', '.join(APPEARANCES)}")
            s[k] = v
        elif k == "check_updates":
            s[k] = bool(v)
        elif k == "tab_order":
            s[k] = tab_order(v)
    _write(s)
    return s


def _find(items: list[dict], name: str) -> int:
    key = " ".join(str(name).split()).casefold()
    for i, x in enumerate(items):
        if x["name"].casefold() == key:
            return i
    return -1


def check_rename(kind: str, old: str, new: str) -> tuple[str, str]:
    """The names a rename would change, checked, changing nothing.

    Returns:
        The item's name as kept, and the new name.

    Raises:
        R3VError: there's no item old, or another is already called new.
    """
    one = "milestone" if kind == "milestones" else "stage"
    items = load()[kind]
    i = _find(items, old)
    if i < 0:
        raise R3VError(f'no {one} "{" ".join(str(old).split())}"')
    n = clean_name(kind, new)
    j = _find(items, n)
    if j >= 0 and j != i:
        raise R3VError(f'"{n}" is already a {one}')
    return items[i]["name"], n


def change_list(kind: str, op: str, name: str = "", to: str = "", color: str = "", pos: int = 0,
                status: str | None = None) -> tuple[list[dict], dict]:
    """Changes the milestone or stage list.

    Args:
        kind: "milestones" or "stages".
        op: add (name, optional color, optional pos), rename (name to to), remove (name),
            move (name to pos, from 1), color (name, color), status (a milestone's Notion
            Status: "" for none, None to use the template's), or reset.
        name: The item.
        to: rename's new name.
        color: A colour code.
        pos: A place in the list, from 1 (0: the end).
        status: For status.

    Returns:
        The list now, and what was done ({"old", "new"} for rename; the item removed for remove).

    Raises:
        R3VError: the item isn't there (or is already, for add and rename), or a value is wrong.
    """
    if kind not in LISTS:
        raise R3VError(f"no list {kind}")
    one = "milestone" if kind == "milestones" else "stage"
    s = load()
    items: list[dict] = s[kind]
    done: dict = {}
    if op == "reset":
        items = [dict(x) for x in DEFAULTS[kind]]
    elif op == "add":
        n = clean_name(kind, name)
        if _find(items, n) >= 0:
            raise R3VError(f'"{n}" is already a {one}')
        if len(items) >= MAX_ITEMS:
            raise R3VError(f"at most {MAX_ITEMS} {kind}")
        item = {"name": n, "color": clean_color(color) if color else DEFAULTS[kind][0]["color"]}
        at = len(items) if not pos else max(0, min(len(items), pos - 1))
        items.insert(at, item)
        done = dict(item)
    else:
        i = _find(items, name)
        if i < 0:
            raise R3VError(f'no {one} "{" ".join(str(name).split())}"')
        if op == "rename":
            n = clean_name(kind, to)
            j = _find(items, n)
            if j >= 0 and j != i:
                raise R3VError(f'"{n}" is already a {one}')
            done = {"old": items[i]["name"], "new": n}
            items[i]["name"] = n
        elif op == "remove":
            done = items.pop(i)
        elif op == "move":
            item = items.pop(i)
            items.insert(max(0, min(len(items), (pos or len(items) + 1) - 1)), item)
        elif op == "color":
            items[i]["color"] = clean_color(color)
        elif op == "status" and kind == "milestones":
            if status is None:
                items[i].pop("status", None)
            else:
                items[i]["status"] = " ".join(status.split())
        else:
            raise R3VError(f"usage: dcm {kind} add|rename|remove|move|color{'|status' if kind == 'milestones' else ''}|reset")
    s[kind] = items
    _write(s)
    return items, done
