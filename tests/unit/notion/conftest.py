import urllib.parse
import urllib.request

import keyring
import keyring.backend
import pytest

from .fake import Fake


class MemoryKeyring(keyring.backend.KeyringBackend):
    """The system keychain, for tests: in memory only."""

    priority = 1  # type: ignore[assignment]

    def __init__(self):
        super().__init__()
        self.d = {}

    def get_password(self, service, username):
        return self.d.get((service, username))

    def set_password(self, service, username, password):
        self.d[(service, username)] = password

    def delete_password(self, service, username):
        self.d.pop((service, username), None)


@pytest.fixture
def kr():
    old = keyring.get_keyring()
    k = MemoryKeyring()
    keyring.set_keyring(k)
    yield k
    keyring.set_keyring(old)


@pytest.fixture
def fake(monkeypatch, kr):
    f = Fake()
    monkeypatch.setenv("DCM_NOTION_MCP", f.url)
    monkeypatch.setenv("DCM_NOTION_SPAWN", "0")
    monkeypatch.setenv("DCM_NOTION_NO_BROWSER", "1")
    yield f
    f.close()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def allow(url: str) -> dict:
    """Clicks Allow on the fake's sign-in page: what it sends the browser back with."""
    opener = urllib.request.build_opener(NoRedirect)
    try:
        opener.open(url)
    except urllib.error.HTTPError as e:
        loc = e.headers["Location"]
        return {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(loc).query).items()}
    raise AssertionError("no redirect")


@pytest.fixture
def connected(fake):
    from dawcommit.notion import oauth

    url, pending = oauth.start("http://127.0.0.1:9/notion/callback")
    oauth.finish(pending, allow(url))
    return fake
