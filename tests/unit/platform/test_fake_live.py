"""DCM_FAKE_LIVE=closed: the browser tests' engine sees Live closed."""

from __future__ import annotations

from dawcommit.platform import livecheck


def test_fake_live_closed(monkeypatch):
    monkeypatch.delenv("DCM_FAKE_LIVE", raising=False)
    assert livecheck.faked_closed() is False
    monkeypatch.setenv("DCM_FAKE_LIVE", "open")
    assert livecheck.faked_closed() is False  # (only "closed" counts)
    monkeypatch.setenv("DCM_FAKE_LIVE", "closed")
    assert livecheck.faked_closed() is True
