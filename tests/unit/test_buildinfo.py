"""A test build says so (buildinfo.py)."""

from __future__ import annotations

import importlib.resources

from dawcommit import buildinfo


def test_a_release_isnt_a_test_build():
    assert buildinfo.test_build() == ""  # (run from the source: no test-build.txt)


def test_a_test_build_says_which_commit(monkeypatch, tmp_path):
    (tmp_path / "test-build.txt").write_text("test e22eecc\n", encoding="utf-8")
    monkeypatch.setattr(importlib.resources, "files", lambda _pkg: tmp_path)
    assert buildinfo.test_build() == "test e22eecc"
