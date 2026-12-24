"""Random runs of what a musician does (write and delete files, save
versions, start branches, switch, discard, Undo), checked after every step
against a simple model of what the files should be: the project's files
are always what the model says, status agrees, and the store checks out.
Hypothesis finds the shortest run that breaks it (as Hypothesis's stateful
tests do; see its RuleBasedStateMachine)."""

from __future__ import annotations

import os
import shutil
import tempfile

from hypothesis import HealthCheck, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, precondition, rule

from .project import dcm, must

PATHS = ["a.txt", "b.txt", "loops/c.txt"]
TEXT = st.sampled_from(["", "kick", "snare", "hat", "kick and snare"])
NAMES = ["idea", "remix", "slow"]


def _files(root: str) -> dict[str, str]:
    out = {}
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".r3v"]
        for f in files:
            rel = os.path.relpath(os.path.join(folder, f), root).replace(os.sep, "/")
            if rel != ".r3v.yaml":
                with open(os.path.join(folder, f), encoding="utf-8") as fh:
                    out[rel] = fh.read()
    return out


class Musician(RuleBasedStateMachine):
    def __init__(self) -> None:
        super().__init__()
        self.tmp = tempfile.mkdtemp(prefix="dcm-random-")
        self.p = os.path.join(self.tmp, "Song Project")
        os.makedirs(os.path.join(self.p, "Ableton Project Info"))  # (what makes it a Live project)
        self.working: dict[str, str] = {"a.txt": "start"}
        self._write("a.txt", "start")
        must(self.p, "init")
        must(self.p, "commit", "-m", "First")
        self.branch = "main"
        self.saved = {"main": dict(self.working)}  # each branch's latest version
        self.parked: dict[str, dict[str, str]] = {}
        self.undo: dict[str, str] | None = None  # what Undo would put back

    def teardown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, path: str, text: str) -> None:
        full = os.path.join(self.p, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)

    def _changed(self) -> bool:
        return self.working != self.saved[self.branch]

    # --- what the musician does ---

    @rule(path=st.sampled_from(PATHS), text=TEXT)
    def write(self, path, text):
        self._write(path, text)
        self.working[path] = text
        self.undo = None

    @precondition(lambda self: self.working)
    @rule(data=st.data())
    def delete(self, data):
        path = data.draw(st.sampled_from(sorted(self.working)))
        os.remove(os.path.join(self.p, path))
        del self.working[path]
        self.undo = None

    @precondition(lambda self: self.working != self.saved[self.branch] and self.working)
    @rule()
    def save(self):
        must(self.p, "commit", "-m", "Take")
        self.saved[self.branch] = dict(self.working)
        self.undo = None

    @precondition(lambda self: len(self.saved) < len(NAMES) + 1)
    @rule(data=st.data())
    def new_branch(self, data):
        name = data.draw(st.sampled_from([n for n in NAMES if n not in self.saved]))
        must(self.p, "branch", "new", name)  # (changes come along)
        self.saved[name] = dict(self.saved[self.branch])
        self.branch = name
        self.undo = None

    @precondition(lambda self: len(self.saved) > 1)
    @rule(data=st.data())
    def switch(self, data):
        to = data.draw(st.sampled_from(sorted(b for b in self.saved if b != self.branch)))
        must(self.p, "switch", to)
        if self._changed():
            self.parked[self.branch] = dict(self.working)
        self.branch = to
        back = self.parked.pop(to, None)
        self.working = dict(self.saved[to]) if back is None else back
        self.undo = None

    @precondition(lambda self: self.working != self.saved[self.branch])
    @rule()
    def discard(self):
        must(self.p, "discard")
        self.undo = dict(self.working)
        self.working = dict(self.saved[self.branch])

    @precondition(lambda self: self.undo is not None)
    @rule()
    def undo_discard(self):
        must(self.p, "discard", "--undo")
        self.working, self.undo = self.undo, None

    # --- what must always hold ---

    @invariant()
    def files_are_what_they_should_be(self):
        assert _files(self.p) == self.working

    @invariant()
    def status_agrees(self):
        r = must(self.p, "status")["result"]
        assert r["branch"] == self.branch
        assert bool(r["changes"]) == self._changed(), r["changes"]

    @invariant()
    def store_checks_out(self):
        code, r = dcm(self.p, "verify")
        assert code == 0 and r["result"]["open_problems"] == 0, r


Musician.TestCase.settings = settings(
    max_examples=int(os.environ.get("DCM_STRESS_EXAMPLES", "25")), stateful_step_count=20, deadline=None,
    suppress_health_check=[HealthCheck.too_slow])
test_random_actions = Musician.TestCase
