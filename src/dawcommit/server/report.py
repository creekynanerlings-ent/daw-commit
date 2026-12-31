"""A problem report: what someone pastes into a bug report on GitHub.

It says which DAW Commit, which computer and which Live, whether Notion is
connected, and the end of the engine's log. Nothing is sent anywhere: the
window shows it for the user to copy. Before it's shown, the user's home
folder becomes ``~``, their user name ``<user>``, and anything that looks
like a key, a token or an email address is blanked out.
"""

from __future__ import annotations

import os
import platform
import plistlib
import re
import sys

import psutil

from .. import R3V_COMPATIBLE, __version__
from ..platform import livecheck, livelog

LOG_LINES = 80  # (the end of the log: enough to see what went wrong, short enough to paste)

_SECRETS = [
    (re.compile(r"#t=[^\s&]+"), "#t=<token>"),  # (the window's address)
    (re.compile(r"([?&](?:t|token|code|state|nonce)=)[^&\s\"']+"), r"\1<hidden>"),
    (re.compile(r"(?i)\b(bearer|authorization:?)\s+[^\s\"']+"), r"\1 <hidden>"),
    (re.compile(r"(?i)(\"?(?:token|access_token|refresh_token|secret|password|key|code)\"?\s*[:=]\s*\"?)[^\s\",&]+"),
     r"\1<hidden>"),
    (re.compile(r"\b(?:secret_|ntn_)[A-Za-z0-9]+"), "<notion key>"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "<email>"),
    (re.compile(r"\b[A-Za-z0-9_-]{32,}\b"), "<long value>"),  # (keys and tokens; version ids are hex, 40 long)
]


def log_file() -> str:
    """Where the plug-in writes the engine's log (as plugin/src/engine.cpp's engineLogFile)."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "DAW Commit", "engine.log")
    return os.path.expanduser("~/Library/Logs/DAW Commit/engine.log")


def scrub(text: str) -> str:
    """text with the home folder, the user name, keys, tokens and email addresses taken out."""
    home = os.path.expanduser("~")
    if home and home not in ("~", "/"):
        text = text.replace(home, "~")
    user = os.path.basename(home)
    for pat, to in _SECRETS:
        text = pat.sub(to, text)
    if len(user) > 2:
        text = re.sub(rf"(?i)(?<![\w]){re.escape(user)}(?![\w])", "<user>", text)
    return text


def _tail(path: str, n: int = LOG_LINES) -> list[str]:
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 64 * 1024))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []
    return lines[-n:]


def live_versions() -> list[str]:
    """The running Lives, by name and version ("Ableton Live 12 Suite 12.3.1")."""
    out: list[str] = []
    try:
        pids = livecheck.live_pids()
    except (psutil.Error, OSError):  # pragma: no cover
        return out
    for pid in pids:
        try:
            exe = psutil.Process(pid).exe()
        except (psutil.Error, OSError):  # pragma: no cover
            continue
        i = exe.find(".app/")
        if i >= 0:
            app = exe[: i + 4]
            try:
                with open(os.path.join(app, "Contents", "Info.plist"), "rb") as f:
                    info = plistlib.load(f)
                out.append(f"{os.path.basename(app)[:-4]} {info.get('CFBundleShortVersionString', '')}".strip())
                continue
            except (OSError, ValueError, plistlib.InvalidFileException):
                pass
        out.append(os.path.splitext(os.path.basename(exe))[0])
    return sorted(set(out))


def build(notion_connected: bool | None = None) -> str:
    """The report, as plain text, scrubbed."""
    frozen = getattr(sys, "frozen", False)
    lives = live_versions()
    lines = [
        "DAW Commit problem report",
        f"DAW Commit: {__version__} (reads and writes R3V {R3V_COMPATIBLE} projects)",
        f"Engine: {'built' if frozen else 'from source'}, Python {platform.python_version()}",
        f"Computer: {platform.system()} {platform.release()} ({platform.mac_ver()[0] or platform.version()}), {platform.machine()}",
        f"Live: {', '.join(lives) if lives else 'not running'}",
        f"Live's log (finding the song): {livelog.status()}",
    ]
    if notion_connected is not None:
        lines.append(f"Notion: {'connected' if notion_connected else 'not connected'}")
    tail = _tail(log_file())
    lines += ["", f"The engine's log (last {len(tail)} lines):" if tail else "The engine's log: empty or not found"]
    lines += tail
    return scrub("\n".join(lines)) + "\n"
