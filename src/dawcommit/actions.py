"""Actions: "when this happens, run this". On an event (a version saved, a
milestone tagged, a task added or ticked off) DAW Commit runs a script you
picked, or sends the event to a web address (a webhook: Zapier, Make,
Discord, a sheet...). Off until you add one; docs/data-format.md lists the
events and what each sends.

Actions are kept in your own settings folder (``actions.json`` in
registry.config_dir), never in a project: a project someone shares with you
can't run anything on your computer.

Sending never holds up what you're doing: the event is queued in the
settings folder's ``outbox`` and a separate, detached ``dcm deliver`` sends
it (a webhook is tried up to 3 times over later deliveries). What happened
goes in ``actions.log`` there.
"""

from __future__ import annotations

import json
import os
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request

from . import __version__
from .platform import flock
from .project.repo import R3VError, now_rfc3339
from .project.songdata import FORMAT
from .server.registry import config_dir
from .store.store import remove as store_remove
from .store.store import write_atomic

ACTIONS_FILE = "actions.json"
OUTBOX = "outbox"
LOG_FILE = "actions.log"
EVENTS = ["version.saved", "milestone.tagged", "task.added", "task.done"]
SCRIPT_SECONDS = 60
WEBHOOK_SECONDS = 10
TRIES = 3
LOG_LINES = 500


def _path(name: str) -> str:
    return os.path.join(config_dir(), name)


def load() -> list[dict]:
    """Every action, for every project ([] when there are none or the file can't be read)."""
    try:
        with open(_path(ACTIONS_FILE), encoding="utf-8") as f:
            data = json.load(f)
        acts = data.get("actions", []) if isinstance(data, dict) else []
        return [a for a in acts if isinstance(a, dict) and a.get("id")]
    except (OSError, ValueError):
        return []


def _save(actions: list[dict]) -> None:
    os.makedirs(config_dir(), exist_ok=True)
    data = {"format": 1, "actions": actions}
    write_atomic(_path(ACTIONS_FILE), (json.dumps(data, indent=1, ensure_ascii=False) + "\n").encode())


def _key(project: str) -> str:
    return os.path.normcase(os.path.realpath(project))


def for_project(project: str, event: str = "") -> list[dict]:
    """The actions that run for a project (its own and those for every
    project), only those for an event when one is given."""
    k = _key(project)
    return [a for a in load() if (a.get("project") == "*" or _key(a.get("project", "")) == k)
            and (not event or event in a.get("on", []))]


def add(project: str, on: list[str], run: str = "", webhook: str = "", name: str = "") -> dict:
    """Adds an action.

    Args:
        project: The project folder, or "*" for every project.
        on: The events it runs on (from EVENTS).
        run: A script or program to run (its full path), or
        webhook: a web address (http or https) to send the event to.
        name: What to call it in the list.

    Returns:
        The action.

    Raises:
        R3VError: when the events, script or address aren't right.
    """
    bad = [e for e in on if e not in EVENTS]
    if not on or bad:
        raise R3VError(f"which events? choose from {', '.join(EVENTS)}" + (f" (not {', '.join(bad)})" if bad else ""))
    if bool(run) == bool(webhook):
        raise R3VError("give a script to run or a web address to send to (one of them)")
    a: dict = {"id": "a-" + secrets.token_hex(4), "project": project if project == "*" else os.path.realpath(project),
               "on": sorted(set(on), key=EVENTS.index), "name": name.strip()}
    if run:
        if not os.path.isabs(run) or not os.path.isfile(run):
            raise R3VError(f"{run}: not a file (give its full path)")
        if sys.platform != "win32" and not os.access(run, os.X_OK):
            raise R3VError(f"{run} can't be run: make it executable (chmod +x)")
        a["run"] = run
    else:
        if not webhook.startswith(("https://", "http://")):
            raise R3VError("a web address starts with https:// (or http://)")
        a["webhook"] = webhook
    acts = load()
    acts.append(a)
    _save(acts)
    return a


def remove(id: str) -> None:
    """Removes an action.

    Raises:
        R3VError: when there's none with that id.
    """
    acts = load()
    left = [a for a in acts if a["id"] != id]
    if len(left) == len(acts):
        raise R3VError(f"no action {id}")
    _save(left)


# --- events ---


def payload(repo, event: str, data: dict) -> dict:
    """What an event sends: the format, the event, when, the song, and its data."""
    return {"format": FORMAT, "event": event, "time": now_rfc3339(),
            "song": {"name": repo.config.name, "branch": repo.branch_name(), "version": repo.head() or ""}, **data}


def emit(repo, event: str, data: dict) -> int:
    """Queues an event for the actions that run on it, and starts sending.
    Nothing is done when there are none; a problem here never stops the
    command that made the event.

    Returns:
        How many actions it was queued for.
    """
    try:
        acts = for_project(repo.root, event)
        if not acts:
            return 0
        box = _path(OUTBOX)
        os.makedirs(box, exist_ok=True)
        item = {"project": repo.root, "actions": [a["id"] for a in acts], "payload": payload(repo, event, data),
                "tries": {}}
        name = f"{time.time_ns()}-{secrets.token_hex(3)}.json"
        write_atomic(os.path.join(box, name), (json.dumps(item, ensure_ascii=False) + "\n").encode())
        _start_delivery()
        return len(acts)
    except Exception as e:  # noqa: BLE001  (an action never breaks a save)
        _log(f"couldn't queue {event}: {e}")
        return 0


def _start_delivery() -> None:
    if os.environ.get("DCM_ACTIONS_INLINE"):  # (tests: send now, in this process)
        deliver()
        return
    from .server.summaryfill import dcm_command

    kw: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if sys.platform == "win32":
        kw["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW
    else:
        kw["start_new_session"] = True
    subprocess.Popen([*dcm_command(), "deliver"], **kw)  # noqa: S603


def deliver() -> int:
    """Sends what's queued, oldest first; one delivery at a time (another
    running: it sends these too). A webhook that fails stays queued for the
    next delivery, up to TRIES times.

    Returns:
        How many were sent.
    """
    box = _path(OUTBOX)
    if not os.path.isdir(box):
        return 0
    try:
        unlock = flock.lock(os.path.join(config_dir(), "outbox.lock"), 0)
    except flock.BusyError:
        return 0
    sent = 0
    try:
        acts = {a["id"]: a for a in load()}
        for name in sorted(os.listdir(box)):
            if not name.endswith(".json") or name.startswith("._"):  # (._: macOS's own)
                continue
            path = os.path.join(box, name)
            try:
                with open(path, encoding="utf-8") as f:
                    item = json.load(f)
            except (OSError, ValueError):
                store_remove(path)
                continue
            left = []
            for id in item.get("actions", []):
                a = acts.get(id)
                if a is None:
                    continue  # (removed since)
                ok, said = run_action(a, item["payload"], item.get("project", ""))
                tries = item["tries"].get(id, 0) + 1
                _log(f"{item['payload']['event']} -> {a.get('name') or a.get('run') or a.get('webhook')}: {said}")
                if ok:
                    sent += 1
                elif "webhook" in a and tries < TRIES:
                    item["tries"][id] = tries
                    left.append(id)
            if left:
                item["actions"] = left
                write_atomic(path, (json.dumps(item, ensure_ascii=False) + "\n").encode())
            else:
                store_remove(path)
    finally:
        unlock()
    return sent


def run_action(a: dict, data: dict, project: str) -> tuple[bool, str]:
    """Runs one action for an event.

    A script gets the event as JSON on its standard input, runs in the
    project folder, and has DCM_EVENT and DCM_PROJECT set. A webhook gets it
    as the body of a POST (JSON).

    Returns:
        Whether it worked, and what happened, in a few words.
    """
    body = json.dumps(data, ensure_ascii=False).encode()
    if "run" in a:
        env = dict(os.environ, DCM_EVENT=data.get("event", ""), DCM_PROJECT=project)
        try:
            p = subprocess.run([a["run"]], input=body, cwd=project if os.path.isdir(project) else None, env=env,  # noqa: S603
                               capture_output=True, timeout=SCRIPT_SECONDS, check=False)
        except subprocess.TimeoutExpired:
            return False, f"stopped after {SCRIPT_SECONDS} s"
        except OSError as e:
            return False, f"couldn't run it ({e})"
        if p.returncode:
            err = p.stderr.decode(errors="replace").strip().splitlines()
            return False, f"exit {p.returncode}" + (f": {err[-1][:200]}" if err else "")
        return True, "ran"
    req = urllib.request.Request(a["webhook"], body, method="POST", headers={
        "Content-Type": "application/json", "User-Agent": f"DAW-Commit/{__version__}"})
    try:
        with urllib.request.urlopen(req, timeout=WEBHOOK_SECONDS) as r:  # noqa: S310
            return True, f"sent ({r.status})"
    except urllib.error.HTTPError as e:
        return False, f"the address answered {e.code}"
    except (urllib.error.URLError, OSError, ValueError) as e:
        return False, f"couldn't send ({getattr(e, 'reason', e)})"


def test(id: str, project: str, repo) -> tuple[bool, str]:
    """Runs an action now with a sample event (``"test": true``), waiting for it.

    Raises:
        R3VError: when there's none with that id.
    """
    a = next((x for x in load() if x["id"] == id), None)
    if a is None:
        raise R3VError(f"no action {id}")
    data = payload(repo, a["on"][0], {"test": True})
    ok, said = run_action(a, data, project)
    _log(f"test -> {a.get('name') or a.get('run') or a.get('webhook')}: {said}")
    return ok, said


def recent_log(n: int = 50) -> list[str]:
    """The last lines of actions.log."""
    try:
        with open(_path(LOG_FILE), encoding="utf-8") as f:
            return f.read().splitlines()[-n:]
    except OSError:
        return []


def _log(line: str) -> None:
    try:
        os.makedirs(config_dir(), exist_ok=True)
        lines = recent_log(LOG_LINES - 1) + [f"{now_rfc3339()} {line}"]
        write_atomic(_path(LOG_FILE), ("\n".join(lines) + "\n").encode())
    except OSError:
        pass
