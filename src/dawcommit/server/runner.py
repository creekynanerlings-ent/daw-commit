"""Running the app (app.create_app) with Uvicorn, as ``dcm serve`` and the
plug-in's engine do: on 127.0.0.1, one engine per user, stopping on its own
once nothing has asked it anything for a while (--idle-exit), and once the
program it runs from has been replaced by an update.

EngineServer keeps the interface the server had before Uvicorn (bound at
once, so port 0 is known; serve_forever, shutdown, server_close), which the
tests and serve() use.
"""

from __future__ import annotations

import asyncio
import os
import signal
import socket
import sys
import threading
import time
import webbrowser
from collections.abc import Callable, Generator
from contextlib import contextmanager

import uvicorn

from . import enginefile
from .app import API, create_app


class _Server(uvicorn.Server):
    """Uvicorn's server, minus its habit of raising the signal again after a
    graceful stop (which would kill the process before serve() takes its
    card away)."""

    @contextmanager
    def capture_signals(self) -> Generator[None, None, None]:
        """Stops gracefully on SIGINT/SIGTERM while serving (main thread only)."""
        if threading.current_thread() is not threading.main_thread():
            yield
            return
        signals = [signal.SIGINT, signal.SIGTERM] + ([signal.SIGBREAK] if hasattr(signal, "SIGBREAK") else [])
        before = {s: signal.signal(s, self.handle_exit) for s in signals}
        try:
            yield
        finally:
            for s, h in before.items():
                signal.signal(s, h)


class EngineServer:
    """The engine's server: the app on a socket bound at once, run by Uvicorn.

    Attributes:
        api: The engine's state (port, token, jobs, last request).
        token: Its secret.
        server_address: (host, port) it listens on.
    """

    def __init__(self, api: API, sock: socket.socket) -> None:
        self.api = api
        self.token = api.token
        self.sock = sock
        self.server_address = sock.getsockname()[:2]
        config = uvicorn.Config(create_app(api), log_level="warning", access_log=False, lifespan="off",
                                server_header=False)
        self._uv = _Server(config)
        self._done = threading.Event()
        self._started = False

    @property
    def last_request(self) -> float:
        """When it was last asked something (time.monotonic)."""
        return self.api.last_request

    @last_request.setter
    def last_request(self, t: float) -> None:
        self.api.last_request = t

    def serve_forever(self) -> None:
        """Answers requests until shutdown() (or SIGINT/SIGTERM, in the main thread)."""
        self._started = True
        try:
            asyncio.run(self._uv.serve(sockets=[self.sock]))
        finally:
            self._done.set()

    def shutdown(self) -> None:
        """Stops serve_forever and waits for it (up to 10 s)."""
        self._uv.should_exit = True
        if self._started:
            self._done.wait(10)

    def server_close(self) -> None:
        """Closes the socket (if Uvicorn hasn't)."""
        try:
            self.sock.close()
        except OSError:  # pragma: no cover
            pass


Stamp = tuple[int, ...] | None


def program_stamp() -> Stamp:
    """What the program this engine runs from is on disk: its inode, size and
    time, or () when it's gone. None when it isn't a built engine (run from
    the source, where editing a file mustn't stop it)."""
    if not getattr(sys, "frozen", False):
        return None
    try:
        st = os.stat(sys.executable)
    except OSError:
        return ()
    return (st.st_ino, st.st_size, st.st_mtime_ns)


def make_server(port: int = 8765, idle_exit: float = 0, token: str = "",
                stamp: Callable[[], Stamp] = program_stamp) -> EngineServer:
    """The server on 127.0.0.1:port (0: any free port). idle_exit: stop after
    that many seconds without a request (the plugin starts the engine; its
    page asks every few seconds while open, so the engine goes once nothing
    shows it). token: the secret its API asks for ("": a new one, in
    ``server.token``). stamp: what the engine's program is on disk
    (program_stamp); when it changes, the engine stops once no work runs."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):  # pragma: no cover - Windows: no one else on our port
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    else:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", port))
    sock.listen(128)
    sock.setblocking(False)
    api = API(sock.getsockname()[1], token=token, fill_summaries=True)
    server = EngineServer(api, sock)
    if idle_exit > 0:
        threading.Thread(target=_stop_when_idle, args=(server, idle_exit, api.busy), daemon=True).start()
    first = stamp()
    if first is not None:
        threading.Thread(target=_stop_when_replaced, args=(server, first, stamp, api.busy), daemon=True).start()
    return server


def _stop_when_replaced(server: EngineServer, first: Stamp, stamp: Callable[[], Stamp],
                        busy: Callable[[], bool] = lambda: False, step: float = 2.0) -> None:
    """Shuts the server down once its program has been replaced (an update
    installed while it ran), as soon as no work runs.

    An engine that keeps running after an update would load the code it
    hasn't used yet from the new files, which don't fit the old program
    (Python's "incorrect header check"). Stopping lets the plug-in start the
    new one: its heartbeat finds no engine and starts one, and the page
    goes to it. Runs until then, so call it in a thread.

    Args:
        server: The server to watch and stop.
        first: program_stamp() when the engine started.
        stamp: program_stamp, or a stand-in in tests.
        busy: True while work runs (a backup, a hand-off): it waits for that.
        step: Seconds between looks.
    """
    while True:
        time.sleep(step)
        if stamp() != first and not busy():
            server.shutdown()
            return


def _stop_when_idle(server: EngineServer, idle: float, busy: Callable[[], bool] = lambda: False) -> None:
    """Shuts the server down once no request has come for a while (for ``--idle-exit``).

    Runs until then, so call it in a thread.

    Args:
        server: The server to watch and stop.
        idle: Seconds without a request before it stops.
        busy: True while work is running (a backup, a hand-off), which counts
            as being used.
    """
    step = min(1.0, idle / 4)
    while True:
        time.sleep(step)
        if busy():  # (a copy or hand-off running counts as being used)
            server.last_request = time.monotonic()
        elif time.monotonic() - server.last_request >= idle:
            server.shutdown()
            return


def _take_over() -> Callable[[], None] | None:
    """When the engine that holds the lock has stopped answering (busy for
    good, or hung), stops it and takes the lock, so the plug-in's next
    engine can start: an engine that answers is left alone.

    Returns:
        The function that lets the lock go, or None (it answers, it's
        starting up, or it couldn't be stopped).
    """
    card = enginefile.read()
    if card is None or enginefile.answers(card):
        return None
    pid = enginefile.stuck_engine(card)
    if pid is None or enginefile.answers(card, tries=1):
        return None
    print(f"The engine that was running (process {pid}) didn't answer for a while: "
          "it was stopped, and this one takes over.", flush=True)
    if not enginefile.stop_stuck(pid):
        return None
    for _ in range(50):
        release = enginefile.hold()
        if release is not None:
            return release
        time.sleep(0.2)
    return None


def serve(port: int = 8765, open_browser: bool = False, idle_exit: float = 0) -> None:  # pragma: no cover
    """Runs the app's server (``dcm serve``) until Ctrl+C, a kill, or idle.

    One engine runs per user (enginefile.hold): when one already does, this
    says where (and opens it, with open_browser) instead of starting another.
    One that no longer answers is stopped, and this one takes over
    (_take_over).

    Args:
        port: The port to listen on, on 127.0.0.1 (0: any free one).
        open_browser: Open the page in the browser once it's up.
        idle_exit: Stop after this many seconds without a request (0: never).
    """
    release = enginefile.hold() or _take_over()
    if release is None:
        card = enginefile.read()
        if card is None:
            print("DAW Commit's engine is already running (starting up)", flush=True)
            return
        url = enginefile.page_url(card["port"], card["token"])
        print(f"DAW Commit is already running at {url}", flush=True)
        if open_browser:
            webbrowser.open(url)
        return
    try:
        server = make_server(port, idle_exit)
        bound = server.server_address[1]
        enginefile.write(bound, server.token)
        url = enginefile.page_url(bound, server.token)
        print(f"DAW Commit at {url}  (Ctrl+C to stop)", flush=True)
        if open_browser:
            threading.Timer(0.3, webbrowser.open, (url,)).start()
        try:
            server.serve_forever()
        finally:
            enginefile.remove(server.token)
            server.server_close()
    finally:
        release()
