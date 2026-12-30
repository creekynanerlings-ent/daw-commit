"""Milestone tags, notes, stars and hidden marks on versions.

A version's id is the hash of its record, so what's added to a version
after it was saved can't go in the record: it's kept beside the history,
in ``.r3v/labels.json``, keyed by version id (as git keeps tags and notes
apart from commits). R3V has none of this, and leaves the file alone.

The file::

    {"format": 1, "versions": {"<id>": {"tags": ["Mix", "Master"],
     "note": "kick too loud", "star": true, "hidden": true}}}

Older files may have "todos" on versions too: they're read once as the
song's tasks (project/tasks.py), and left in place.
"""

from __future__ import annotations

import json
import os
from typing import TYPE_CHECKING

from ..store.store import write_atomic
from .repo import R3VError

if TYPE_CHECKING:
    from . import Repo

LABELS_FILE = "labels.json"
FORMAT = 1

# Offered in the app; any other name works too.
SUGGESTED_TAGS = ["Demo", "Arrangement locked", "Mix", "Sent to label", "Master", "Released"]

MAX_TAG = 40  # characters in a tag
MAX_TEXT = 10_000  # characters in a note or a to-do


class LabelsError(R3VError):
    """labels.json can't be read: what's in it is kept, and nothing is written over it."""


def clean_tag(name: str) -> str:
    """A tag as kept: spaces trimmed and collapsed, checked.

    Raises:
        R3VError: when it's empty, too long, or could be taken for something else.
    """
    t = " ".join(name.split())
    if not t:
        raise R3VError("a tag needs a name")
    if len(t) > MAX_TAG:
        raise R3VError(f"a tag is at most {MAX_TAG} characters")
    if t.upper() == "HEAD" or t.upper().startswith("HEAD~"):
        raise R3VError(f'"{t}" can\'t be a tag: it names the version you\'re on')
    return t


def _text(s: str, what: str) -> str:
    s = s.strip()
    if len(s) > MAX_TEXT:
        raise R3VError(f"a {what} is at most {MAX_TEXT} characters")
    return s


class LabelsMixin:
    """Tags, notes and marks: what's kept about versions besides their records."""

    def _labels_path(self: Repo) -> str:
        return os.path.join(self.dir, LABELS_FILE)

    def labels(self: Repo) -> dict[str, dict]:
        """Every version's labels, by id ({} when there are none).

        Raises:
            LabelsError: when the file is there but can't be read.
        """
        try:
            with open(self._labels_path(), encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            return {}
        except (OSError, ValueError) as e:
            raise LabelsError(f"{LABELS_FILE} can't be read ({e}); tags and notes are left as they are") from None
        if not isinstance(data, dict) or not isinstance(data.get("versions"), dict):
            raise LabelsError(f"{LABELS_FILE} isn't what it should be; tags and notes are left as they are")
        return data["versions"]

    def labels_of(self: Repo, id: str) -> dict:
        """One version's tags, note and to-dos (only those it has); {} when
        the file can't be read (history still shows)."""
        try:
            return self.labels().get(id, {})
        except LabelsError:
            return {}

    def _save_labels(self: Repo, versions: dict[str, dict]) -> None:
        kept = {id: {k: v for k, v in lab.items() if v} for id, lab in versions.items()}
        kept = {id: lab for id, lab in kept.items() if lab}
        data = {"format": FORMAT, "versions": dict(sorted(kept.items()))}
        write_atomic(self._labels_path(), (json.dumps(data, indent=1, ensure_ascii=False) + "\n").encode())

    def _change(self: Repo, ref: str, fn) -> tuple[str, dict]:
        """Runs fn on a version's labels (a dict it may change), and saves."""
        id = self.resolve(ref)
        versions = self.labels()
        lab = versions.setdefault(id, {})
        fn(lab)
        self._save_labels(versions)
        return id, {k: v for k, v in versions.get(id, {}).items() if v}

    # --- tags ---

    def tag(self: Repo, ref: str, name: str, remove: bool = False) -> tuple[str, dict]:
        """Adds a tag to a version (or with remove, takes it off).

        Returns:
            The version's id and its labels now.
        """
        t = clean_tag(name)

        def fn(lab: dict) -> None:
            tags = [x for x in lab.get("tags", []) if x.lower() != t.lower()]
            if remove:
                if len(tags) == len(lab.get("tags", [])):
                    raise R3VError(f'that version has no tag "{t}"')
            else:
                tags.append(t)
            lab["tags"] = tags

        return self._change(ref, fn)

    def rename_tag(self: Repo, ref: str, old: str, new: str) -> tuple[str, dict]:
        """Renames one tag on one version (the tag keeps its place among the version's tags).

        Returns:
            The version's id and its labels now.

        Raises:
            R3VError: the version has no tag old.
        """
        o, n = " ".join(old.split()), clean_tag(new)

        def fn(lab: dict) -> None:
            tags = list(lab.get("tags", []))
            i = next((k for k, x in enumerate(tags) if x.casefold() == o.casefold()), -1)
            if i < 0:
                raise R3VError(f'that version has no tag "{o}"')
            tags[i] = n
            lab["tags"] = [x for k, x in enumerate(tags) if k == i or x.casefold() != n.casefold()]

        return self._change(ref, fn)

    def rename_tag_everywhere(self: Repo, old: str, new: str) -> int:
        """Renames a tag on every version that has it (case ignored).

        Returns:
            How many versions changed (0: none had it, and nothing is written).

        Raises:
            LabelsError: labels.json can't be read.
        """
        o, n = " ".join(old.split()).casefold(), clean_tag(new)
        versions = self.labels()
        count = 0
        for lab in versions.values():
            tags = lab.get("tags") or []
            if not any(t.casefold() == o for t in tags):
                continue
            out: list[str] = []
            for t in tags:
                t = n if t.casefold() == o else t
                if t.casefold() not in (x.casefold() for x in out):
                    out.append(t)
            lab["tags"] = out
            count += 1
        if count:
            self._save_labels(versions)
        return count

    def tags(self: Repo) -> dict[str, list[str]]:
        """Each tag (as first written) and the versions that have it, newest first."""
        out: dict[str, list[str]] = {}
        names: dict[str, str] = {}
        stored = set(self.stored_versions())
        for id, lab in self.labels().items():
            if id not in stored:
                continue
            for t in lab.get("tags", []):
                key = names.setdefault(t.lower(), t)
                out.setdefault(key, []).append(id)
        # Newest first, as history lists them (times can tie: versions saved
        # in the same second); versions no branch leads to come after, by time.
        heads = [h for h in self.branch_heads().values() if h] + ([self.head()] if self.head() else [])
        place = {m.id: i for i, m in enumerate(self.log_from(heads))} if out else {}

        def newest_first(ids: list[str]) -> list[str]:
            listed = sorted((i for i in ids if i in place), key=place.__getitem__)
            stray = sorted((i for i in ids if i not in place), key=lambda i: self.header(i).time, reverse=True)
            return listed + stray

        order = {id: n for n, id in enumerate(newest_first(sorted({i for ids in out.values() for i in ids})))}
        return {t: newest_first(ids) for t, ids in sorted(out.items(), key=lambda kv: order[newest_first(kv[1])[0]])}

    def tagged(self: Repo, name: str) -> list[str]:
        """The versions with a tag, newest first ([] when none has it, or
        labels.json can't be read)."""
        try:
            tags = self.tags()
        except LabelsError:
            return []
        for t, ids in tags.items():
            if t.lower() == " ".join(name.split()).lower():
                return ids
        return []

    # --- stars and hiding ---

    def mark(self: Repo, ref: str, what: str, on: bool = True) -> tuple[str, dict]:
        """Stars a version, or hides it from the app's history (what: "star"
        or "hidden"); on=False takes it off. Nothing is deleted."""
        if what not in ("star", "hidden"):
            raise ValueError(what)

        def fn(lab: dict) -> None:
            lab[what] = on

        return self._change(ref, fn)

    # --- notes ---

    def set_note(self: Repo, ref: str, text: str) -> tuple[str, dict]:
        """Sets a version's note ("" takes it away)."""
        note = _text(text, "note")

        def fn(lab: dict) -> None:
            lab["note"] = note

        return self._change(ref, fn)
