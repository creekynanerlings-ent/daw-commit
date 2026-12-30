"""A song's information in one published format, for export, actions and any
tool someone builds: docs/data-format.md describes every field.

What's in it: the song's name, branches, versions (with their tags, note,
star, plain-English summary and the tasks ticked in each), and its tasks.
What's not: file paths, file contents, samples, and the author's id, so a
file or a webhook carries nothing about your computer.

``song_data`` builds it; ``as_csv`` (versions or tasks, one table each) and
``as_markdown`` turn it into text for spreadsheets and notes apps.
"""

from __future__ import annotations

import csv
import io
from typing import TYPE_CHECKING

from ..store.manifest import short

if TYPE_CHECKING:
    from . import Repo

FORMAT = "daw-commit/1"

VERSION_FIELDS = ["id", "short", "time", "author", "title", "details", "branch", "parents", "tags", "note", "star",
                  "hidden", "summary", "tasks_done"]
TASK_FIELDS = ["id", "text", "done", "added", "added_in", "done_at", "done_in"]


def version_record(m, labels: dict, summary: str = "", tasks_done: list[str] | None = None) -> dict:
    """One version in the published format.

    Args:
        m: The version's manifest.
        labels: Its tags, note and marks (from labels.json).
        summary: Its plain-English summary, when worked out.
        tasks_done: The song's tasks ticked while on it.

    Returns:
        Every field of VERSION_FIELDS (empty ones as "", [] or False).
    """
    title, _, details = (m.message or "").partition("\n")
    return {
        "id": m.id, "short": short(m.id), "time": m.time, "author": m.author, "title": title.strip(),
        "details": details.strip(), "branch": m.branch or "", "parents": list(m.parents or []),
        "tags": list(labels.get("tags", [])), "note": labels.get("note", ""), "star": bool(labels.get("star")),
        "hidden": bool(labels.get("hidden")), "summary": summary, "tasks_done": list(tasks_done or []),
    }


def task_record(t: dict) -> dict:
    """One task in the published format (every field of TASK_FIELDS)."""
    return {k: bool(t.get(k)) if k == "done" else (t.get(k) or "") for k in TASK_FIELDS}


def song_data(r: Repo, summaries: bool = False) -> dict:
    """Everything about the song, in the published format.

    Args:
        r: The project.
        summaries: Work out the summaries not worked out yet (slow on a big
            project); otherwise only cached ones are included.

    Returns:
        ``{"format", "song": {name, branch, version}, "branches", "versions", "tasks"}``.
    """
    from . import LabelsError, TasksError

    heads = r.branch_heads()
    versions = r.log_from(list(heads.values())) if heads else []
    try:
        labels = r.labels()
    except LabelsError:
        labels = {}
    try:
        tasks = r.tasks()
    except TasksError:
        tasks = []
    cache = r.summary_cache()
    if summaries:
        r.summarize_versions([m.id for m in versions if m.parents], cache=cache)
    done_in: dict[str, list[str]] = {}
    for t in tasks:
        if t.get("done") and t.get("done_in"):
            done_in.setdefault(t["done_in"], []).append(t["text"])
    return {
        "format": FORMAT,
        "song": {"name": r.config.name, "branch": r.branch_name(), "version": r.head() or ""},
        "branches": [{"name": n, "head": h} for n, h in sorted(heads.items())],
        "versions": [version_record(m, labels.get(m.id, {}), cache.summaries.get(m.id, ""), done_in.get(m.id))
                     for m in versions],
        "tasks": [task_record(t) for t in tasks],
    }


def _cell(v) -> str:
    if isinstance(v, bool):
        return "yes" if v else ""
    if isinstance(v, list):
        return "; ".join(str(x) for x in v)
    return str(v)


def as_csv(data: dict, table: str = "versions") -> str:
    """One table of the song as CSV: "versions" (newest first) or "tasks".
    Lists are joined with "; ", yes/no as "yes" or empty."""
    rows, fields = (data["tasks"], TASK_FIELDS) if table == "tasks" else (data["versions"], VERSION_FIELDS)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(fields)
    for row in rows:
        w.writerow([_cell(row.get(f, "")) for f in fields])
    return buf.getvalue()


def as_markdown(data: dict) -> str:
    """The song as Markdown, for Obsidian, a notes app, or pasting anywhere:
    open tasks, then each version (newest first) with its tags, summary,
    note and ticked tasks."""
    s = data["song"]
    out = [f"# {s['name']}", ""]
    if s.get("branch"):
        out += [f"On **{s['branch']}**, version {short(s['version']) if s.get('version') else '(none yet)'}.", ""]
    open_tasks = [t for t in data["tasks"] if not t["done"]]
    done_tasks = [t for t in data["tasks"] if t["done"]]
    if data["tasks"]:
        out += ["## Tasks", ""] + [f"- [ ] {t['text']}" for t in open_tasks] + \
               [f"- [x] {t['text']}" for t in done_tasks] + [""]
    out += ["## Versions", ""]
    for v in data["versions"]:
        tags = "".join(f" `{t}`" for t in v["tags"])
        star = " ★" if v["star"] else ""
        out.append(f"### {v['title'] or '(no name)'}{star}{tags}")
        out.append(f"{v['time'][:10]} · {v['author']} · {v['short']}" + (f" · {v['branch']}" if v["branch"] else ""))
        out.append("")
        for line in (v["summary"] and f"*{v['summary']}*", v["details"], v["note"] and f"Note: {v['note']}"):
            if line:
                out += [line, ""]
        if v["tasks_done"]:
            out += [f"- [x] {t}" for t in v["tasks_done"]] + [""]
    return "\n".join(out).rstrip() + "\n"
