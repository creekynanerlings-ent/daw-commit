"""The window's settings for this computer (not the song): kept in the
settings folder's ``settings.json``. Only ``appearance`` so far: "dark"
(the default, like Live), "light", or "system" (follows the computer)."""

from __future__ import annotations

import json
import os

from ..store.store import write_atomic
from .registry import config_dir

FILE = "settings.json"
APPEARANCES = ("dark", "light", "system")
DEFAULTS = {"appearance": "dark"}


def _path() -> str:
    return os.path.join(config_dir(), FILE)


def load() -> dict:
    """The settings, with defaults for what isn't set (or can't be read)."""
    try:
        with open(_path(), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    out = dict(DEFAULTS)
    if isinstance(data, dict) and data.get("appearance") in APPEARANCES:
        out["appearance"] = data["appearance"]
    return out


def save(**changes) -> dict:
    """Changes settings; the whole set now."""
    s = load()
    for k, v in changes.items():
        if k == "appearance":
            if v not in APPEARANCES:
                raise ValueError(f"appearance: one of {', '.join(APPEARANCES)}")
            s[k] = v
    os.makedirs(config_dir(), exist_ok=True)
    write_atomic(_path(), (json.dumps(s, indent=1) + "\n").encode())
    return s
