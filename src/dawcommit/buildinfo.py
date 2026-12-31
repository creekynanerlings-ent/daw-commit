"""Whether this engine is a test build: one made for trying out a branch
(scripts/build_engine.py --test-build, used by /live-test), not a release.
Such a build carries dawcommit/test-build.txt, saying "test <commit>"."""

from __future__ import annotations

import importlib.resources


def test_build() -> str:
    """A test build's label, like "test e22eecc" ("" for a release or a run from the source)."""
    try:
        return (importlib.resources.files("dawcommit") / "test-build.txt").read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return ""
