"""Random runs of both sides changing a song's tasks: here (add, tick,
untick, rename, give a stage, remove) and in Notion (rename, tick, untick,
add), with syncs between, some of them failing part-way. After each sync
that goes through, both sides agree as the rules say (a change made here
that hasn't gone yet wins; otherwise Notion's does; a task removed here
stays in Notion), nothing is lost and nothing is there twice (Hypothesis's
stateful tests, as test_random_actions.py)."""

from __future__ import annotations

import os
import shutil
import tempfile

import keyring
from hypothesis import HealthCheck, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, precondition, rule

from dawcommit.platform import livecheck

from ..conftest import LIVE
from ..unit.notion.conftest import MemoryKeyring, allow
from ..unit.notion.fake import Fake
from .notion import agree, linked, rows, sync, tasks
from .project import must

FAULTS = st.sampled_from([None, None, None, "500", "lost", "garbled", "drop", "rate"])


class BothSides(RuleBasedStateMachine):
    def __init__(self) -> None:
        super().__init__()
        self.tmp = tempfile.mkdtemp(prefix="dcm-notion-random-")
        self.env = {k: os.environ.get(k) for k in ("DCM_NOTION_MCP", "R3V_AUTHOR", "DCM_CONFIG_DIR")}
        os.environ["DCM_CONFIG_DIR"] = os.path.join(self.tmp, "config")
        os.environ["R3V_AUTHOR"] = "sam"
        self.kr = keyring.get_keyring()
        keyring.set_keyring(MemoryKeyring())
        self.open_set = livecheck.open_set
        livecheck.open_set = lambda root: ""  # type: ignore[assignment]
        self.fake = Fake()
        os.environ["DCM_NOTION_MCP"] = self.fake.url
        from dawcommit.notion import oauth

        url, pending = oauth.start("http://127.0.0.1:9/notion/callback")
        oauth.finish(pending, allow(url))
        self.p = os.path.join(self.tmp, "Song Project")
        os.makedirs(self.p)
        shutil.copy(LIVE / "SampleAbletonProject_v2.als", os.path.join(self.p, "Song.als"))
        must(self.p, "init")
        self.song = linked(self.fake, self.p)
        self.n = 0
        self.added = 6  # (4 here and in Notion after linking: 2 each)
        self.added = len(tasks(self.p))
        self.removed: set[str] = set()  # (Notion pages of tasks removed here: they stay there)

    def teardown(self) -> None:
        self.fake.close()
        keyring.set_keyring(self.kr)
        livecheck.open_set = self.open_set  # type: ignore[assignment]
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _name(self) -> str:
        self.n += 1
        return f"Task {self.n}"

    def _row_ids(self) -> list[str]:
        return [i for i, p in self.fake.store.rows(self.song["tasks"])
                if self.song["page"] in (p.get("Music Project") or []) and i not in self.removed]

    # --- here ---

    @rule()
    def add_here(self):
        must(self.p, "task", "add", self._name())
        self.added += 1

    @precondition(lambda self: tasks(self.p))
    @rule(data=st.data(), done=st.booleans())
    def tick_here(self, data, done):
        n = data.draw(st.integers(1, len(tasks(self.p))))
        must(self.p, "task", "done" if done else "undo", str(n))

    @precondition(lambda self: tasks(self.p))
    @rule(data=st.data())
    def rename_here(self, data):
        n = data.draw(st.integers(1, len(tasks(self.p))))
        must(self.p, "task", "edit", str(n), self._name())

    @precondition(lambda self: tasks(self.p))
    @rule(data=st.data(), stage=st.sampled_from(["Mixing", "Recording", ""]))
    def stage_here(self, data, stage):
        n = data.draw(st.integers(1, len(tasks(self.p))))
        must(self.p, "task", "stage", str(n), *([stage] if stage else []))

    @precondition(lambda self: tasks(self.p))
    @rule(data=st.data())
    def remove_here(self, data):
        ts = tasks(self.p)
        n = data.draw(st.integers(1, len(ts)))
        if ts[n - 1].get("notion"):
            self.removed.add(ts[n - 1]["notion"])
        must(self.p, "task", "remove", str(n))
        self.added -= 1

    # --- in Notion ---

    @precondition(lambda self: self._row_ids())
    @rule(data=st.data())
    def rename_there(self, data):
        i = data.draw(st.sampled_from(self._row_ids()))
        self.fake.store.pages[i]["props"]["Name"] = self._name()

    @precondition(lambda self: self._row_ids())
    @rule(data=st.data(), status=st.sampled_from(["Done", "Not started", "In progress"]))
    def tick_there(self, data, status):
        i = data.draw(st.sampled_from(self._row_ids()))
        self.fake.store.pages[i]["props"]["Status"] = status

    @rule()
    def add_there(self):
        self.fake.store.add_row(self.song["tasks"], {"Name": self._name(), "Status": "Not started",
                                                     "Music Project": [self.song["page"]]})
        self.added += 1

    # --- syncing ---

    @rule(fault=FAULTS, at=st.integers(0, 8))
    def sync_now(self, fault, at):
        if fault:
            self.fake.fail["*"] = [None] * at + [fault]
        code, r = sync(self.p)
        self.fake.fail.clear()
        err = r.get("result", {}).get("error") or r.get("error")
        assert code in (0, 1), r
        if err:
            assert "Traceback" not in err["message"], err
            return
        # (it went through: both sides agree, with nothing lost or twice)
        gone = {p["Name"] for i, p in self.fake.store.rows(self.song["tasks"]) if i in self.removed}
        agree(self.fake, self.p, self.song, removed=gone)
        assert len(tasks(self.p)) == self.added, (len(tasks(self.p)), self.added)
        assert len(rows(self.fake, self.song)) == self.added + len(self.removed)


BothSides.TestCase.settings = settings(
    max_examples=int(os.environ.get("DCM_STRESS_EXAMPLES", "25")), stateful_step_count=25, deadline=None,
    suppress_health_check=[HealthCheck.too_slow])
test_both_sides_changing = BothSides.TestCase
