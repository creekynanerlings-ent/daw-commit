"""The JSON bodies the app's API takes, one model per POST route.

Fields the page doesn't send are ignored (extra="ignore"), and numbers are
taken as text where text is expected, as the server took them before it
checked types. A required text field that is missing or empty is answered
"<field> is missing" (see app._validation_message), as before.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


def required() -> Any:
    """A text field that must be there and not empty."""
    return Field(min_length=1)


class Body(BaseModel):
    """A request body: unknown fields ignored, numbers taken as text."""

    model_config = ConfigDict(extra="ignore", coerce_numbers_to_str=True, populate_by_name=True)


class ProjectBody(Body):
    """A body that names a listed project (and nothing else is needed)."""

    project: str = required()


class Settings(Body):
    """PUT /api/settings: the window's settings for this computer."""

    appearance: Literal["dark", "light", "system"] | None = None
    check_updates: bool | None = None
    tab_order: list[Literal["changes", "tasks", "branches", "history"]] | None = None


class AddProject(Body):
    """POST /api/projects: a folder to list; init: start tracking it too."""

    path: str = required()
    init: bool = False


class RemoveProject(Body):
    """POST /api/projects/remove: a folder to take off the list."""

    path: str = required()


class OpenLink(Body):
    """POST /api/open-link: one of the project's own pages on GitHub, by name."""

    name: Literal["guide", "issue", "privacy", "release"] = required()
    # the guide only: a heading to open it at, as GitHub names it ("answer-live-when-it-closes-your-song")
    section: str = Field("", pattern=r"^[a-z0-9-]{0,80}$")


class OpenApp(Body):
    """POST /api/open-app: the tab to show (changes, history, branches; else none)."""

    tab: str = ""


class Commit(ProjectBody):
    """POST /api/commit: the version's message (and more lines), and which paths."""

    message: str = ""
    details: str = ""
    next: str = ""  # what to try next: the new version's first to-do
    paths: list[str] = []


class BranchOp(ProjectBody):
    """POST /api/branch: new or archive, a name, and where a new one starts."""

    op: str = required()
    name: str = ""
    from_: str = Field(default="", alias="from")


class Switch(ProjectBody):
    """POST /api/switch: the branch to go to."""

    branch: str = required()
    force: bool = False


class Goto(ProjectBody):
    """POST /api/goto: the version to go to."""

    ref: str = required()
    force: bool = False


class Resolving(ProjectBody):
    """What a merge-like action takes: a strategy, and one choice per conflict."""

    strategy: str = ""
    resolve: dict[str, str] = {}


class Merge(Resolving):
    """POST /api/merge: the branch to bring in, and the version's message."""

    branch: str = required()
    message: str = ""
    force: bool = False


class Undo(Resolving):
    """POST /api/undo: the version to take back, and the new version's message."""

    ref: str = required()
    message: str = ""
    force: bool = False


class Parked(Resolving):
    """POST /api/parked: bring back or discard the changes parked at a place."""

    op: str = required()
    place: str = required()


class Discard(ProjectBody):
    """POST /api/discard: the paths to throw away (none: all)."""

    paths: list[str] = []
    undo: bool = False  # put back what the last discard threw away
    force: bool = False


class Tag(ProjectBody):
    """POST /api/tag: a milestone tag on a version (remove: take it off; rename: rename it on this version)."""

    ref: str = required()
    name: str = required()
    remove: bool = False
    rename: str | None = None


class ListChange(Body):
    """POST /api/lists/{kind}: a change to the milestone or stage list (see dcm milestones)."""

    op: Literal["add", "rename", "remove", "move", "color", "status", "reset"]
    name: str = ""
    to: str = ""  # rename: the new name
    color: str = ""
    pos: int = 0  # add, move: its place, from 1
    status: str | None = None  # status: a Notion Status, "" for none, None for the template's own


class Mark(ProjectBody):
    """POST /api/star, /api/hide: a version (remove: take the mark off)."""

    ref: str = required()
    remove: bool = False


class Restore(ProjectBody):
    """POST /api/restore: files (or folders) to put back as they were in a version."""

    ref: str = required()
    paths: list[str] = Field(min_length=1)
    force: bool = False


class Bring(ProjectBody):
    """POST /api/bring: one track (a group with its tracks) to put back as it was in a version."""

    ref: str = required()
    set: str = required()
    track: str = required()
    keep_both: bool = False
    force: bool = False


class Note(ProjectBody):
    """POST /api/note: a version's note ("" removes it)."""

    ref: str = required()
    text: str = ""


class Task(ProjectBody):
    """POST /api/task: the song's tasks: add TEXT (with stage), done/undo/remove WHICH (a
    task's id, or its number from 1), edit WHICH TEXT, move WHICH TO (text: the place,
    from 1), or stage WHICH STAGE (text; "" for none)."""

    op: Literal["add", "done", "undo", "remove", "edit", "move", "stage"]
    arg: str = required()
    text: str = ""
    stage: str = ""


class SaveData(ProjectBody):
    """POST /api/data/save: the song's information written to the Downloads folder."""

    format: Literal["json", "csv", "markdown"] = "json"
    table: Literal["versions", "tasks"] = "versions"


class Action(ProjectBody):
    """POST /api/action: add (on, and run or webhook), remove ID or test ID."""

    op: Literal["add", "remove", "test"]
    id: str = ""
    on: list[str] = []
    run: str = ""
    webhook: str = ""
    name: str = ""
    all_projects: bool = False


class NotionToken(BaseModel):
    """POST /api/notion/token: Advanced, a personal access token (never logged; kept only in the private key file)."""

    token: str


class NotionTemplate(BaseModel):
    """POST /api/notion/template: find the template (and make Music Projects when it's missing, with create)."""

    project: str = ""
    create: bool = False
    profile: str = ""


class NotionLink(ProjectBody):
    """POST /api/notion/link: the song's page, or create one (asked for first)."""

    page: str = ""
    create: bool = False
    profile: str = ""


class NotionSet(ProjectBody):
    """POST /api/notion/set: the song's choices."""

    comments: bool | None = None
    milestones: bool | None = None


class NotionProfile(BaseModel):
    """POST /api/notion/profile: a template profile of your own."""

    profile: dict


class Keep(ProjectBody):
    """POST /api/keep: on an older version, make it the latest, with this message."""

    message: str = required()


class Backup(ProjectBody):
    """POST /api/backup: a version; collect: copy every sample in (in the background)."""

    ref: str = required()
    collect: bool = False


class Open(ProjectBody):
    """POST /api/open: a set or folder in the project, or a backup copy next to it."""

    path: str = ""
    absolute: str = ""


class BisectState(ProjectBody):
    """PUT /api/bisect: where Find when it broke is (the page's own shape), or null to end it."""
    state: dict[str, Any] | None = None


class LiveAction(ProjectBody):
    """POST /api/live-action: what to do while Live closes the set; the
    action's own fields (branch, ref, resolve, ...) go on to it as they are."""

    model_config = ConfigDict(extra="allow", coerce_numbers_to_str=True, populate_by_name=True)

    action: str = required()
