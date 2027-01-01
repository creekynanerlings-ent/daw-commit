"""Branches on this computer: starting, switching, archiving, deleting.

Ported from R3V internal/project (branch.go). R3V keeps branches in a team's
storage; here they are files in .r3v/branches, one per branch, holding its
latest version's id as R3V's team storage does. As in Git, a name can have
a kind in front ("idea/louder chorus"), and the file is then in a folder for
each part before the last (.r3v/branches/idea/louder chorus). As in Git, a
name can't be a branch and a folder at once: "idea" and "idea/x" can't both
be branches.
"""

from __future__ import annotations

import json
import os
import re
from typing import TYPE_CHECKING

from .. import gojson
from ..store import manifest as mf
from ..store.store import write_atomic
from .repo import R3VError, is_macos_litter, join_inside, no_links_below, now_rfc3339

if TYPE_CHECKING:  # (each mixin's self: the Repo they make up, __init__.py)
    from . import Repo

BRANCHES_DIR = "branches"
# While a switch to a branch runs: "<branch>\n<version it left>". If the
# switch stops after the files and HEAD moved but before the branch was
# saved, finish_branch_switch saves it (R3V has no record of this).
SWITCHING_BRANCH_FILE = "switching-branch"


ARCHIVED_DIR = "branches-archived"


_BAD_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
MAX_NAME = 100


def branch_files(d: str) -> list[str]:
    """The branch names kept in a folder of branch files: "a/b" for d/a/b (macOS's litter left out)."""
    out = []
    for top, dirs, files in os.walk(d):
        dirs[:] = sorted(x for x in dirs if not is_macos_litter(x))
        rel = os.path.relpath(top, d)
        for f in sorted(files):
            if not is_macos_litter(f):
                out.append(f if rel == "." else f"{rel.replace(os.sep, '/')}/{f}")
    return out


def branch_file(d: str, name: str) -> str:
    """Where a branch's file is in a folder of branch files: one folder per
    part before the last, and never outside d (a name from a crafted record
    such as ``../../.zshrc`` is refused: UnsafePath), nor through a folder
    that links elsewhere (LinkInPath)."""
    path = join_inside(d, name)
    no_links_below(os.path.dirname(d), path, name)
    return path


def remove_branch_file(d: str, name: str) -> None:
    """Removes a branch's file from d, then any folders it leaves empty (never d itself)."""
    os.remove(branch_file(d, name))
    parts = name.split("/")[:-1]
    while parts:
        try:
            os.rmdir(os.path.join(d, *parts))
        except OSError:
            return  # (not empty: other branches of that kind)
        parts.pop()


def clash(name: str, names) -> str:
    """A name already there that can't be beside name, as in Git: "idea" and
    "idea/x" (one would be a file and a folder at once). Case aside, as on a Mac."""
    low = name.lower()
    for k in names:
        kl = k.lower()
        if kl.startswith(low + "/") or low.startswith(kl + "/"):
            return k
    return ""


def clash_error(name: str, other: str) -> R3VError:
    """What to say when name clashes with other."""
    if other.lower().startswith(name.lower() + "/"):
        why = f'there\'s a branch "{other}", so "{name}" is the name of a kind'
    else:
        why = f'there\'s a branch "{other}", so "{other}" can\'t also be a kind'
    return R3VError(f'"{name}" can\'t be a branch: {why}. Pick another name or kind (as in Git)')


_WIP = re.compile(r"(?i)\b(wip|draft|not for merge|do not merge)\b")


class NoBranch(R3VError):
    """There's no branch by that name.

    Attributes:
        suggestion: The branch probably meant ("" when none is close).
    """
    def __init__(self, name: str, suggestion: str = "") -> None:
        self.suggestion = suggestion
        msg = f'no branch "{name}"'
        if suggestion:
            msg += f' (did you mean "{suggestion}"?)'
        super().__init__(msg)


def check_branch_name(name: str) -> str:
    """A branch name, trimmed, when it can name a file on every system.

    Args:
        name: The name asked for.

    Returns:
        The name without surrounding spaces.

    Raises:
        R3VError: It's empty, too long (over 100), or a part of it (between
            "/"s) is empty, "." or "..", ends in a dot or space, or has a
            character Windows or a Mac can't take in a file name.
    """
    name = name.strip()
    parts = name.split("/")
    bad = not name or len(name) > MAX_NAME or any(
        not p or p in (".", "..") or _BAD_NAME.search(p) or p.endswith((".", " ")) or p.startswith(" ") for p in parts)
    if bad:
        raise R3VError(f'"{name}" can\'t be a branch name here (no \\ : * ? " < > |, no empty part between "/"s, '
                       'no part ending in a dot)')
    return name


def looks_wip(message: str) -> bool:
    """Whether a version's title says it's work in progress (``wip``, ``draft``, ...)."""
    return bool(_WIP.search(mf.title(message)))


class BranchMixin:
    # --- branches ---

    """The Repo's branches: their heads, starting, switching, archiving and deleting them."""
    def _branch_path(self: Repo, name: str) -> str:
        """The file that holds a branch's head."""
        return branch_file(os.path.join(self.dir, BRANCHES_DIR), name)

    def branch_heads(self: Repo) -> dict[str, str]:
        """Every branch here and its latest version (the current one: the
        version the project's branch is at)."""
        heads: dict[str, str] = {}
        d = os.path.join(self.dir, BRANCHES_DIR)
        if os.path.isdir(d):
            for name in branch_files(d):
                try:
                    with open(branch_file(d, name)) as f:
                        h = f.read().strip()
                except (OSError, ValueError):  # (ValueError: not text)
                    continue
                if mf.valid_hash(h):
                    heads[name] = h
        cur = self.latest()
        if cur:
            heads[self.branch_name()] = cur
        elif self.branch_name() not in heads:
            heads[self.branch_name()] = ""
        return heads

    def set_branch_head(self: Repo, name: str, id: str) -> None:
        """Points a branch at a version (made when it doesn't exist)."""
        write_atomic(self._branch_path(name), (id + "\n").encode())

    def resolve_branch(self: Repo, name: str) -> str:
        """A branch's name as it's kept, case aside.

        Args:
            name: The name asked for.

        Returns:
            The branch's name.

        Raises:
            NoBranch: There's none by that name (with the closest as a suggestion).
        """
        heads = self.branch_heads()
        if name in heads:
            return name
        for k in heads:  # case aside
            if k.lower() == name.lower():
                return k
        raise NoBranch(name, closest_name(name, list(heads)))

    def create_branch(self: Repo, name: str, from_: str = "", switch: bool = True) -> str:
        """Starts a branch at the version the project is on and goes on with
        it: changes not committed come along (R3V's CreateBranch). With from_
        (a branch's latest, or a version) it starts there and the project
        switches to it as switch_branch does. Returns its head."""
        name = check_branch_name(name)
        if not self.head():
            raise R3VError("save a first version before creating branches")
        heads = self.branch_heads()
        archived = [a["name"] for a in self.archived_branches()]
        if any(k.lower() == name.lower() for k in [*heads, *archived]):  # (case aside, as a Mac's files are)
            raise R3VError(f'branch "{name}" already exists')
        other = clash(name, heads)  # (archived ones are kept apart: bringing one back is checked then)
        if other:
            raise clash_error(name, other)
        head = self.head()
        if from_:
            try:
                head = heads[self.resolve_branch(from_)]
            except NoBranch:
                head = self.resolve(from_)
        if self.latest():
            self.set_branch_head(self.branch_name(), self.latest())
        self.set_branch_head(name, head)
        if switch and not from_:
            # A branch started from an older version continues from there.
            self.config.branch, self.config.tip = name, ""
            self.save_config()
        return head

    def switch_branch(self: Repo, name: str, force: bool = False) -> dict:
        """Follows another branch: its latest version's files, the changes
        here parked (force: discarded) and that branch's own brought back."""
        self.guard_latest()
        name = self.resolve_branch(name)
        target = self.branch_heads()[name]
        if not target:
            raise R3VError(f'branch "{name}" has no versions yet')
        m = self.load(target)
        self.ensure_hashes(m.objects())
        frm = self.head()
        if self.latest():
            self.set_branch_head(self.branch_name(), self.latest())
        marker = os.path.join(self.dir, SWITCHING_BRANCH_FILE)
        write_atomic(marker, f"{name}\n{frm}\n".encode())
        if force:
            _, notes = self.checkout(target, True)
            park = None
        else:
            park, notes = self.switch_keeping(m, name, "")
        self.config.branch = name
        self.config.tip = ""
        self.save_config()
        os.remove(marker)
        self.arrived()
        return {"from": frm, "to": target, "relinked": notes, "park": park}

    def finish_branch_switch(self: Repo) -> bool:
        """Finishes a switch to a branch that stopped after the project's
        files and version were the branch's, but before the branch was
        saved: it's saved now. A switch that stopped earlier is put back by
        recover_switch, and only its record goes here.

        Returns:
            Whether the branch was saved.
        """
        path = os.path.join(self.dir, SWITCHING_BRANCH_FILE)
        try:
            with open(path, encoding="utf-8") as f:
                name, _, frm = f.read().strip().partition("\n")
        except OSError:
            return False
        if self.unfinished_switch():
            return False  # (the files are being put back first)
        done = False
        target = self.branch_heads().get(name)
        if name and target and target == self.head() and target != frm.strip() and name != self.config.branch:
            self.config.branch, self.config.tip = name, ""
            self.save_config()
            done = True
        os.remove(path)
        if done:
            self.arrived()
        return done

    def archive_branch(self: Repo, name: str) -> None:
        """Archives a branch: it leaves the list, its versions stay.

        Args:
            name: The branch.

        Raises:
            NoBranch: There's no such branch.
            R3VError: It's main, or the branch the project is on.
        """
        name = self.resolve_branch(name)
        if name == "main":
            raise R3VError("main can't be archived")
        if name == self.branch_name():
            raise R3VError("you are on that branch: switch to another first")
        head = self.branch_heads()[name]
        other = clash(name, [a["name"] for a in self.archived_branches()])
        if other:
            raise R3VError(f'"{name}" can\'t be archived while the archived branch "{other}" is there '
                           f'(a name can\'t be a branch and a kind at once): delete "{other}" or bring it back first')
        rec = {"head": head, "by": self.identity()[1], "time": now_rfc3339()}
        write_atomic(self._archived_path(name), (gojson.marshal_indent(rec) + "\n").encode())
        remove_branch_file(os.path.join(self.dir, BRANCHES_DIR), name)

    def _archived_path(self: Repo, name: str) -> str:
        """The record of an archived branch."""
        check_branch_name(name)  # (it names a file: never outside the folder)
        return branch_file(os.path.join(self.dir, ARCHIVED_DIR), name)

    def archived_branches(self: Repo) -> list[dict]:
        """The archived branches, by name: their head, who archived them and when."""
        d = os.path.join(self.dir, ARCHIVED_DIR)
        out = []
        for name in branch_files(d) if os.path.isdir(d) else []:
            try:
                with open(branch_file(d, name), "rb") as f:
                    rec = json.loads(f.read())
            except (OSError, ValueError):
                continue
            out.append({"key": name, "name": name, "head": rec.get("head", ""), "by": "", "by_name": rec.get("by", ""),
                        "time": rec.get("time", "")})
        return out

    def unarchive_branch(self: Repo, name: str) -> None:
        """Puts an archived branch back on the list.

        Args:
            name: The archived branch.

        Raises:
            R3VError: There's no archived branch by that name, or a branch by that
                name exists again.
        """
        try:
            with open(self._archived_path(name), "rb") as f:
                rec = json.loads(f.read())
        except (OSError, ValueError, R3VError):
            raise R3VError(f'no archived branch "{name}"') from None
        heads = self.branch_heads()
        if name in heads:
            raise R3VError(f'branch "{name}" exists again: archive or rename it first')
        other = clash(name, heads)
        if other:
            raise R3VError(f'"{name}" can\'t come back while there\'s a branch "{other}" '
                           f'(a name can\'t be a branch and a kind at once): archive "{other}" first')
        self.set_branch_head(name, rec["head"])
        remove_branch_file(os.path.join(self.dir, ARCHIVED_DIR), name)

    def delete_branch(self: Repo, name: str) -> None:
        """Deletes an archived branch for good (its versions others don't
        have stay on this computer until cleaned up)."""
        try:
            p = self._archived_path(name)
        except R3VError:
            raise R3VError(f'no archived branch "{name}"') from None
        if not os.path.isfile(p):
            if name in self.branch_heads():
                raise R3VError(f'archive branch "{name}" first (dcm branch archive {name})')
            raise R3VError(f'no archived branch "{name}"')
        remove_branch_file(os.path.join(self.dir, ARCHIVED_DIR), name)


def closest_name(name: str, names: list[str]) -> str:
    """The branch meant, when one asked for isn't there: the same but for
    case, separators or a typo or two."""
    norm = lambda s: re.sub(r"[\s/_.-]+", "-", s.lower())  # noqa: E731
    for n in names:
        if norm(n) == norm(name):
            return n
    best, best_d = "", 3
    for n in names:
        d = _edit_distance(name.lower(), n.lower())
        if d < best_d:
            best, best_d = n, d
    return best


def _edit_distance(a: str, b: str) -> int:
    """The Levenshtein distance between two strings."""
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]
