"""A keychain in one file, for tests whose engines run as their own
processes (PYTHON_KEYRING_BACKEND=tests.stress.filekeyring.FileKeyring,
DCM_TEST_KEYRING=the file): they share it as they'd share the system one."""

from __future__ import annotations

import json
import os

import keyring.backend

from dawcommit.platform import flock


class FileKeyring(keyring.backend.KeyringBackend):
    priority = 1  # type: ignore[assignment]

    def _path(self) -> str:
        return os.environ["DCM_TEST_KEYRING"]

    def _all(self) -> dict:
        try:
            with open(self._path(), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def _change(self, key: str, value: str | None) -> None:
        unlock = flock.lock(self._path() + ".lock", 30)
        try:
            d = self._all()
            if value is None:
                d.pop(key, None)
            else:
                d[key] = value
            tmp = self._path() + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(d, f)
            os.replace(tmp, self._path())
        finally:
            unlock()

    def get_password(self, service, username):
        return self._all().get(f"{service}\n{username}")

    def set_password(self, service, username, password):
        self._change(f"{service}\n{username}", password)

    def delete_password(self, service, username):
        self._change(f"{service}\n{username}", None)
