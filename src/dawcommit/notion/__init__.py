"""Notion, optional and off until you connect: a song links to its page in
Notion, the song's tasks follow its Studio Tasks, and what you do in DAW
Commit (saved versions, ticked tasks, milestones) goes back.

Nothing here is imported, and nothing reaches the network, until Notion is
connected. Connecting goes through Notion's MCP service (oauth.py: no
secret, no server of ours), or under Advanced a personal access token
(rest.py). Both answer to the same small set of operations (backend.py), so
the rest (template.py, sync.py) never knows which one it's talking to.

The keys are kept in one private file in the settings folder (keys.py),
never in a project, a song, an export or a log.
"""

from __future__ import annotations

from ..project.repo import R3VError


class NotionError(R3VError):
    """Notion couldn't be reached, refused, or answered something unexpected.

    ``kind``: offline, signed_out (connect again), rate_limited, not_found,
    refused, or answer (an answer we couldn't read); ``code`` (for the
    command's JSON) is ``notion_`` and the kind. ``retry_after``: seconds, for
    rate_limited.
    """

    def __init__(self, message: str, code: str = "refused", retry_after: float = 0) -> None:
        super().__init__(message)
        self.kind = code
        self.code = "notion_" + code
        self.retry_after = retry_after
