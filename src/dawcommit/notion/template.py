"""Templates: which Notion databases hold songs and tasks, and which of
their properties DAW Commit uses. Music Projects (the layout in
docs/notion-template.md) is built in and the default; anyone can make their
own profile (Advanced), kept as a JSON file in the settings folder's
``notion-profiles``, to share with others.

A profile:

    {"name": "Music Projects",
     "songs": {"database": "Music Projects & Releases", "title": "Name", "status": "Status",
               "new": {"Status": "Idea", "Project Type": "Song"}, "capitals": true},
     "tasks": {"database": "Studio Tasks", "title": "Name", "status": "Status", "song": "Music Project",
               "new_status": "Not started", "done": "Done", "stage": "Task Type"},
     "milestones": {"Mix": "Mixing", "Master": "Mastering", "Released": "Released"}}

``tasks.stage`` is the select a task's stage goes in (optional: leave it
out, or name a property the database doesn't have, and stages stay here).
``songs.status`` and ``milestones`` are only used when "milestones move the
card" is turned on for a song. ``tasks.status`` can be a checkbox property
instead (then ``done``/``new_status`` aren't needed).

Where the template's databases are, once found or made, is kept per
workspace in the settings folder's ``notion-template.json``, with what was
made so far, so making it is never done twice, even if it stopped half-way.
"""

from __future__ import annotations

import json
import os
import re

from ..server.registry import config_dir
from ..store.store import write_atomic
from . import NotionError

MUSIC_PROJECTS: dict = {
    "name": "Music Projects",
    "songs": {"database": "Music Projects & Releases", "title": "Name", "status": "Status",
              "new": {"Status": "Idea", "Project Type": "Song"}, "capitals": True, "icon": "icons/music-album_blue"},
    "tasks": {"database": "Studio Tasks", "title": "Name", "status": "Status", "song": "Music Project",
              "new_status": "Not started", "done": "Done", "icon": "icons/verified_blue", "stage": "Task Type"},
    "milestones": {"Mix": "Mixing", "Master": "Mastering", "Released": "Released"},
}

# (as docs/notion-template.md describes it; icons are Notion's own, checked against Notion on 2026-12-29)
ROOT = {"title": "Music Projects", "icon": "icons/music_red"}
TASK_STATUS = [("Not started", "gray", "to_do"), ("In progress", "blue", "in_progress"), ("Done", "green", "complete")]
# The Music Projects databases, in the order they're made (a relation needs the one it points at first).
DATABASES = [
    ("Music Projects & Releases", [
        {"name": "Name", "type": "title"},
        {"name": "Artist / Client", "type": "people"},
        {"name": "Distributor / Label", "type": "text"},
        {"name": "Genre", "type": "multi_select",
         "options": [("Hip-Hop", "purple"), ("Lo-Fi", "red"), ("Trap", "orange"), ("Chill R&B", "default")]},
        {"name": "Project Type", "type": "select", "options": [("Song", "brown")]},
        {"name": "Release Date", "type": "date"},
        {"name": "Status", "type": "status", "options": [
            ("Idea", "gray", "to_do"), ("In progress", "blue", "in_progress"), ("Session", "pink", "in_progress"),
            ("Arrangement", "orange", "in_progress"), ("Recording/Editing", "red", "in_progress"),
            ("Mixing", "purple", "in_progress"), ("Mastering", "yellow", "complete"), ("Released", "green", "complete")]},
        {"name": "Streaming Links", "type": "text"},
    ]),
    ("Studio Tasks", [
        {"name": "Name", "type": "title"},
        {"name": "Assigned To", "type": "people"},
        {"name": "Due Date", "type": "date"},
        {"name": "Music Project", "type": "relation", "to": "Music Projects & Releases", "dual": "Studio Tasks"},
        {"name": "Status", "type": "status", "options": TASK_STATUS},
        {"name": "Task Type", "type": "select", "options": [
            ("Recording", "orange"), ("Editing", "gray"), ("Mixing", "blue"), ("Mastering", "pink"),
            ("Admin", "yellow")]},
    ]),
    ("Assets & Tools", [
        {"name": "Name", "type": "title"},
        {"name": "Status", "type": "status", "options": TASK_STATUS},
        {"name": "Type", "type": "select", "options": [("Stem", "pink"), ("Plugin", "blue")]},
        {"name": "Link or source", "type": "text"},
        {"name": "Favorite", "type": "checkbox"},
        {"name": "Music Projects", "type": "relation", "to": "Music Projects & Releases", "dual": "Assets & Tools"},
    ]),
]

# What's added once a database is made: a song's album (a link to the same database, which can only be
# made once it exists), and each database's one view, as the template shows it.
AFTER = {"Music Projects & Releases": ['ADD COLUMN "Relation" RELATION(\'{self}\')']}
VIEWS = {
    "Music Projects & Releases": ("board", "Music Projects", 'GROUP BY "Status" BY OPTION SHOW EMPTY; SHOW "Name", '
                                  '"Artist / Client", "Genre", "Project Type", "Release Date", "Status", "Studio Tasks"; '
                                  'ICON "icons/music_gray"'),
    "Studio Tasks": ("list", "Studio Tasks", 'SHOW "Name", "Status"; ICON "icons/checkmark-square_gray"'),
    "Assets & Tools": ("gallery", "Assets & Tools", 'SHOW "Name", "Status", "Type", "Link or source", "Favorite"; '
                       'CARD SIZE small; ICON "icons/hammer_gray"'),
}

STATE_FILE = "notion-template.json"
PROFILES_DIR = "notion-profiles"


# --- profiles ---


def profiles() -> list[dict]:
    """Music Projects, then your own (by name)."""
    out = [MUSIC_PROJECTS]
    d = os.path.join(config_dir(), PROFILES_DIR)
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith(".json"):
                try:
                    with open(os.path.join(d, f), encoding="utf-8") as fh:
                        p = check(json.load(fh))
                    if p["name"] != MUSIC_PROJECTS["name"]:
                        out.append(p)
                except (OSError, ValueError, NotionError):
                    continue
    return out


def profile(name: str = "") -> dict:
    """The profile called name (Music Projects when empty).

    Raises:
        NotionError: when there's none.
    """
    for p in profiles():
        if p["name"] == (name or MUSIC_PROJECTS["name"]):
            return p
    raise NotionError(f"no template called {name!r}", "not_found")


def check(p) -> dict:
    """A profile as given (from a file or the window), checked.

    Raises:
        NotionError: refused, saying what's missing.
    """
    if not isinstance(p, dict) or not str(p.get("name", "")).strip():
        raise NotionError("a template needs a name", "refused")
    s, t = p.get("songs"), p.get("tasks")
    if not isinstance(s, dict) or not s.get("database") or not s.get("title"):
        raise NotionError("a template needs songs: its database and title property", "refused")
    if not isinstance(t, dict) or not all(t.get(k) for k in ("database", "title", "status", "song")):
        raise NotionError("a template needs tasks: database, title, status and song properties", "refused")
    out: dict = {"name": str(p["name"]).strip()[:80],
           "songs": {k: s[k] for k in ("database", "title", "status", "new", "capitals", "icon") if k in s},
           "tasks": {k: t[k] for k in ("database", "title", "status", "song", "new_status", "done", "icon", "stage") if k in t},
           "milestones": {str(k): str(v) for k, v in (p.get("milestones") or {}).items()}}
    if not isinstance(out["songs"].get("new", {}), dict):
        raise NotionError("songs.new: the properties a new song gets", "refused")
    return out


def save_profile(p) -> dict:
    """Keeps a profile of your own (replacing one of the same name)."""
    p = check(p)
    if p["name"] == MUSIC_PROJECTS["name"]:
        raise NotionError("Music Projects is built in: give yours another name", "refused")
    d = os.path.join(config_dir(), PROFILES_DIR)
    os.makedirs(d, exist_ok=True)
    safe = re.sub(r"[^\w .-]+", "", p["name"]).strip() or "template"
    write_atomic(os.path.join(d, safe + ".json"), (json.dumps(p, indent=1, ensure_ascii=False) + "\n").encode())
    return p


def problems(p: dict, songs: dict, tasks: dict) -> list[str]:
    """What doesn't match between a profile and the databases (their schemas): [] when it fits."""
    out = []

    def need(schema, prop, types, what):
        got = schema["props"].get(prop)
        if not got:
            out.append(f"{schema['title'] or what} has no property {prop!r}")
        elif got["type"] not in types:
            out.append(f"{prop!r} in {schema['title'] or what} is a {got['type']}, not a {' or '.join(types)}")
        return got

    need(songs, p["songs"]["title"], ("title",), "the songs' database")
    if p["songs"].get("status"):
        need(songs, p["songs"]["status"], ("status", "select"), "the songs' database")
    need(tasks, p["tasks"]["title"], ("title",), "the tasks' database")
    need(tasks, p["tasks"]["song"], ("relation",), "the tasks' database")
    st = need(tasks, p["tasks"]["status"], ("status", "select", "checkbox"), "the tasks' database")
    if st and st["type"] != "checkbox":
        for k in ("done", "new_status"):
            if p["tasks"].get(k) and p["tasks"][k] not in st.get("options", []):
                out.append(f"{p['tasks']['status']!r} has no option {p['tasks'][k]!r}")
    return out


# --- where it is in a workspace ---


def _state() -> dict:
    try:
        with open(os.path.join(config_dir(), STATE_FILE), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_state(d: dict) -> None:
    os.makedirs(config_dir(), exist_ok=True)
    write_atomic(os.path.join(config_dir(), STATE_FILE), (json.dumps(d, indent=1) + "\n").encode())


def placed(workspace: str, name: str) -> dict:
    """Where a profile's databases are in a workspace, as found or made (may be {})."""
    return _state().get(f"{workspace}\n{name}", {})


def _place(workspace: str, name: str, d: dict) -> None:
    s = _state()
    s[f"{workspace}\n{name}"] = d
    _save_state(s)


def forget(workspace: str = "") -> None:
    """Forgets where templates are (in one workspace, or all)."""
    s = {k: v for k, v in _state().items() if workspace and not k.startswith(workspace + "\n")}
    _save_state(s)


def find(b, p: dict, workspace: str) -> dict | None:
    """Finds a profile's databases in the workspace.

    Returns:
        ``{"songs": ds, "tasks": ds, "problems": [...]}``, or None when the
        databases aren't both there.
    """
    known = placed(workspace, p["name"])
    if known.get("songs") and known.get("tasks") and known.get("done"):
        return {"songs": known["songs"], "tasks": known["tasks"], "problems": []}
    songs = b.find_sources(p["songs"]["database"])
    tasks = b.find_sources(p["tasks"]["database"])
    if not songs or not tasks:
        return None
    best = None
    for s in songs:  # (several with the name: the pair that fits)
        ss = b.schema(s)
        for t in tasks:
            ts = b.schema(t)
            pr = problems(p, ss, ts)
            if best is None or len(pr) < len(best["problems"]):
                best = {"songs": s, "tasks": t, "problems": pr}
            if not pr:
                break
        if best and not best["problems"]:
            break
    if best and not best["problems"]:
        _place(workspace, p["name"], {**known, "songs": best["songs"], "tasks": best["tasks"], "done": True})
    return best


def create(b, workspace: str) -> dict:
    """Makes Music Projects in the workspace: its page and three databases,
    with your properties and Status columns, and no songs. Each step is
    written down as it's done, so a second try carries on where the first
    stopped rather than making anything twice.

    Returns:
        ``{"songs": ds, "tasks": ds, "problems": [], "made": True}``.
    """
    name = MUSIC_PROJECTS["name"]
    got = dict(placed(workspace, name))
    if not got.get("root"):
        got["root"] = b.create_root(ROOT["title"], ROOT["icon"])
        _place(workspace, name, got)
    sources = dict(got.get("sources", {}))
    for title, columns in DATABASES:
        if title not in sources:
            sources[title] = b.create_database(got["root"], title, columns, sources)
            got["sources"] = sources
            _place(workspace, name, got)
    finished = list(got.get("finished", []))  # (the columns and views added after, by database)
    for title, _ in DATABASES:
        for step, run in (("after", lambda t=title: b.alter(sources[t], [s.replace("{self}", sources[t])
                                                                         for s in AFTER.get(t, [])])),
                          ("view", lambda t=title: b.create_view(sources[t], *VIEWS[t]))):
            if f"{step}:{title}" in finished or (step == "after" and title not in AFTER) or (
                    step == "view" and title not in VIEWS):
                continue
            run()
            finished.append(f"{step}:{title}")
            got["finished"] = finished
            _place(workspace, name, got)
    got.update({"songs": sources["Music Projects & Releases"], "tasks": sources["Studio Tasks"], "done": True})
    _place(workspace, name, got)
    return {"songs": got["songs"], "tasks": got["tasks"], "problems": [], "made": True}
