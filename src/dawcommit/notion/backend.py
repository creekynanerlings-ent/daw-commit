"""The few things DAW Commit asks of Notion, the same whichever way it's
connected (mcp.py: Notion's MCP service; rest.py: a personal access token
and Notion's regular API).

Values are kept simple both ways: a title, text, select or status is its
text; a relation is a list of page ids; multi-select a list of names. Page
and data source ids are UUIDs with dashes, lower case.

A schema: ``{"id", "title", "props": {name: {"type", "options": [...],
"groups": {"to_do": [...], "in_progress": [...], "complete": [...]}}}}``
(options for select and multi-select; groups for status). A row:
``{"id", "props": {name: value}}``.
"""

from __future__ import annotations

import re

from . import NotionError

UUID = re.compile(r"[0-9a-fA-F]{8}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{12}")


def norm_id(s: str) -> str:
    """The UUID in s (an id with or without dashes, or a page URL), with dashes, lower case."""
    m = UUID.findall(s or "")
    if not m:
        raise NotionError(f"not a Notion id: {s[:80]!r}", "answer")
    h = m[-1].replace("-", "").lower()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"


def ids_in(s: str) -> list[str]:
    """Every UUID in s, in order, each once."""
    seen: list[str] = []
    for m in UUID.findall(s or ""):
        i = norm_id(m)
        if i not in seen:
            seen.append(i)
    return seen


class Backend:
    """What a connection can do."""

    kind = ""

    def workspace(self) -> str:
        """The connected workspace's name ("" when Notion doesn't say)."""
        raise NotImplementedError

    def find_sources(self, title: str) -> list[str]:
        """The data sources of the databases called title (case ignored)."""
        raise NotImplementedError

    def schema(self, ds: str) -> dict:
        """A data source's schema."""
        raise NotImplementedError

    def rows(self, ds: str, relation: str = "", page: str = "", limit: int = 2000) -> list[dict]:
        """A data source's rows (only those whose relation includes page,
        when given), up to limit."""
        raise NotImplementedError

    def create_page(self, ds: str, props: dict, schema: dict, icon: str = "") -> str:
        """Makes a row in a data source (with icon, a Notion icon or emoji, if any); its page id."""
        raise NotImplementedError

    def update_page(self, page: str, props: dict, schema: dict) -> None:
        """Changes some of a row's properties."""
        raise NotImplementedError

    def comment(self, page: str, text: str) -> None:
        """Adds a comment to a page."""
        raise NotImplementedError

    def comments(self, page: str) -> list[str]:
        """A page's comments, as text."""
        raise NotImplementedError

    def create_root(self, title: str, icon: str) -> str:
        """Makes a private page at the top of the workspace; its id."""
        raise NotImplementedError

    def create_database(self, parent: str, title: str, columns: list[dict], sources: dict[str, str]) -> str:
        """Makes a database inside parent (template.COLUMNS shape); its data
        source id. sources: data source ids by database title, for relations."""
        raise NotImplementedError

    def alter(self, ds: str, statements: list[str]) -> None:
        """Changes a data source's columns (ADD COLUMN ...)."""
        raise NotImplementedError

    def create_view(self, ds: str, kind: str, name: str, configure: str) -> None:
        """Adds a view (board, list, gallery...) to the database the data source is in."""
        raise NotImplementedError

    def add_option(self, ds: str, prop: str, name: str, color: str, schema: dict) -> None:
        """Adds an option (with a Notion colour) to a select column, keeping the
        others as they are; schema (the data source's, as read) gets it too."""
        raise NotImplementedError


NOTION_COLORS = ("default", "gray", "brown", "orange", "yellow", "green", "blue", "purple", "pink", "red")


def notion_color(hex: str) -> str:
    """The nearest of Notion's ten option colours to a colour code ("#ff8a3d": orange)."""
    import colorsys

    try:
        r, g, b = (int(hex.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return "default"
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < 0.25 or l > 0.93 or l < 0.08:
        return "gray"
    deg = h * 360
    if deg < 15 or deg >= 345:
        return "red"
    if deg < 36:
        return "brown" if l < 0.38 else "orange"
    if deg < 66:
        return "brown" if l < 0.3 else "yellow"
    if deg < 170:
        return "green"
    if deg < 250:
        return "blue"
    if deg < 290:
        return "purple"
    return "pink"


def connect() -> Backend:
    """The backend for this computer's connection.

    Raises:
        NotionError: signed_out when Notion isn't connected.
    """
    from . import keys

    conn = keys.load()
    if not conn:
        raise NotionError("Notion isn't connected", "signed_out")
    if conn["kind"] == "token":
        from .rest import Rest

        return Rest(conn)
    from .mcp import Mcp

    return Mcp()


def value(prop: dict, raw):
    """A property's value, simple (see the module's docstring), from what Notion gave."""
    import json

    t = prop.get("type")
    if t in ("relation", "multi_select", "people", "person"):
        if isinstance(raw, str):
            try:
                raw = json.loads(raw) if raw.strip().startswith("[") else [x.strip() for x in raw.split(",") if x.strip()]
            except ValueError:
                raw = []
        items = raw if isinstance(raw, list) else []
        if t == "relation":
            out = []
            for x in items:
                try:
                    out.append(norm_id(str(x)))
                except NotionError:
                    pass
            return out
        return [str(x) for x in items]
    if raw is None:
        return ""
    return raw if isinstance(raw, (str, int, float, bool)) else str(raw)
