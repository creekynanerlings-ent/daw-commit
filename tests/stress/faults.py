"""Fault injection for the stress tests: counts what a command does to the
disk, and at the nth thing it does, stops it (a crash), fails it for lack
of space (a full disk), or stops it and also empties every file whose data
never reached the disk (a power cut).

The things counted are the writes, renames and removals the engine makes
(through open, os.fdopen, os.replace, os.rename, os.remove, os.unlink and
shutil.copyfile). The project lock and its holder file are left alone: a
real crash lets go of them (the system does), and here the test process
goes on.

The power cut follows what file systems may do (ALICE, OSDI 2014): a rename
reaches the disk, but the data of a file not synced (os.fsync, or
F_FULLFSYNC on macOS) before it may not. That file is then empty.
"""

from __future__ import annotations

import builtins
import contextlib
import errno
import os
import shutil
import sys

_REAL = {
    "open": builtins.open, "fdopen": os.fdopen, "replace": os.replace, "rename": os.rename,
    "remove": os.remove, "unlink": os.unlink, "copyfile": shutil.copyfile, "fsync": os.fsync,
}
if sys.platform == "darwin":
    import fcntl

    _REAL["fcntl"] = fcntl.fcntl

_EXEMPT = ("lock", "lock-holder.json")


class Crash(BaseException):
    """The engine stopped here (a BaseException: nothing in it catches it)."""


def _exempt(path) -> bool:
    return os.path.basename(os.fspath(path)) in _EXEMPT if isinstance(path, (str, bytes, os.PathLike)) else False


class Faults:
    """Counts the engine's disk work, and fails it at the nth step.

    Args:
        at: The step to fail at (1 is the first); 0 counts without failing.
        kind: ``crash``, ``power`` (a crash plus a power cut) or ``full``
            (the disk is full from that write on).
    """

    def __init__(self, at: int = 0, kind: str = "crash") -> None:
        self.at, self.kind = at, kind
        self.steps = 0
        self.hit = False
        self.dirty: set[tuple[int, int]] = set()  # (dev, inode) written, not synced
        self.placed: dict[str, tuple[int, int]] = {}  # path -> the file now there

    # --- counting ---

    def step(self, writing: bool) -> None:
        """One step of disk work: fails it if it's the one (or after, for a crash)."""
        if self.hit and self.kind != "full":
            raise Crash()
        if self.kind == "full" and not writing:
            return  # (renames and removals need no space)
        self.steps += 1
        if self.at and self.steps >= self.at:
            if self.kind == "full":
                self.hit = True
                raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))
            self.hit = True
            if self.kind == "power":
                self.power_cut()
            raise Crash()

    def power_cut(self) -> None:
        """Empties every file put in place whose data wasn't synced."""
        for path, key in self.placed.items():
            if key in self.dirty:
                try:
                    st = os.stat(path)
                except OSError:
                    continue
                if (st.st_dev, st.st_ino) == key:
                    with _REAL["open"](path, "r+b") as f:
                        f.truncate(0)

    @staticmethod
    def _key(fd: int) -> tuple[int, int]:
        st = os.fstat(fd)
        return st.st_dev, st.st_ino

    # --- the wrappers ---

    def _wrap(self, f, path=None):
        faults = self

        class Writer:
            """A file whose writes count (and may fail)."""

            def __init__(self) -> None:
                self._f = f

            def write(self, data):
                faults.step(True)
                n = self._f.write(data)
                faults.dirty.add(faults._key(self._f.fileno()))
                return n

            def writelines(self, lines):
                for line in lines:
                    self.write(line)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                self._f.close()

            def __iter__(self):
                return iter(self._f)

            def __getattr__(self, name):
                return getattr(self._f, name)

        w = Writer()
        if path is not None and not _exempt(path):
            self.placed[os.fspath(path)] = self._key(f.fileno())
        return w

    def open(self, file, mode="r", *a, **k):
        f = _REAL["open"](file, mode, *a, **k)
        if any(c in mode for c in "wax+") and not _exempt(file) and not isinstance(file, int):
            return self._wrap(f, file)
        return f

    def fdopen(self, fd, mode="r", *a, **k):
        f = _REAL["fdopen"](fd, mode, *a, **k)
        return self._wrap(f) if any(c in mode for c in "wax+") else f

    def _move(self, name: str, src, dst, *a, **k):
        if not _exempt(dst):
            self.step(False)
            try:
                st = os.stat(src)
                key = (st.st_dev, st.st_ino)
            except OSError:
                key = None
        r = _REAL[name](src, dst, *a, **k)
        if not _exempt(dst) and key is not None:
            self.placed[os.fspath(dst)] = key
        return r

    def replace(self, src, dst, *a, **k):
        return self._move("replace", src, dst, *a, **k)

    def rename(self, src, dst, *a, **k):
        return self._move("rename", src, dst, *a, **k)

    def remove(self, path, *a, **k):
        if not _exempt(path):
            self.step(False)
        return _REAL["remove"](path, *a, **k)

    def unlink(self, path, *a, **k):
        if not _exempt(path):
            self.step(False)
        return _REAL["unlink"](path, *a, **k)

    def copyfile(self, src, dst, *a, **k):
        self.step(True)
        r = _REAL["copyfile"](src, dst, *a, **k)
        st = os.stat(dst)
        self.dirty.add((st.st_dev, st.st_ino))
        return r

    def fsync(self, fd):
        _REAL["fsync"](fd)
        self.dirty.discard(self._key(fd))

    def fcntl(self, fd, cmd, *a):
        r = _REAL["fcntl"](fd, cmd, *a)
        if cmd == getattr(sys.modules.get("fcntl"), "F_FULLFSYNC", None):
            self.dirty.discard(self._key(fd if isinstance(fd, int) else fd.fileno()))
        return r

    @contextlib.contextmanager
    def active(self):
        """Puts the wrappers in place for the block."""
        saved = []

        def put(obj, name, value):
            saved.append((obj, name, getattr(obj, name)))
            setattr(obj, name, value)

        put(builtins, "open", self.open)
        put(os, "fdopen", self.fdopen)
        for name in ("replace", "rename", "remove", "unlink", "fsync"):
            put(os, name, getattr(self, name))
        put(shutil, "copyfile", self.copyfile)
        if "fcntl" in _REAL:
            put(sys.modules["fcntl"], "fcntl", self.fcntl)
        # Locks a stopped command still holds: the system lets go of them
        # when a process dies; this one lives on, so they're let go here.
        from dawcommit.platform import flock

        held = []
        real_lock = flock.lock

        def lock(*a, **k):
            unlock = real_lock(*a, **k)
            held.append(unlock)
            return unlock

        put(flock, "lock", lock)
        try:
            yield self
        finally:
            for obj, name, value in reversed(saved):
                setattr(obj, name, value)
            if self.hit:
                for unlock in held:
                    unlock()  # (it does nothing the second time)


def steps(run, kind: str = "crash") -> int:
    """How many steps of disk work run() does, with nothing failing (for
    kind "full", only the writes: what a full disk can fail)."""
    f = Faults(0, kind)
    with f.active():
        run()
    return f.steps


def points(n: int, most: int) -> list[int]:
    """Up to most step numbers spread over 1..n (all of them when DCM_STRESS=full)."""
    if os.environ.get("DCM_STRESS") == "full" or n <= most:
        return list(range(1, n + 1))
    return sorted({1 + round(i * (n - 1) / (most - 1)) for i in range(most)})
