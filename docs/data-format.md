# Your song's information: the format, actions and the local API

DAW Commit keeps your versions, branches, tags, notes, summaries and tasks.
You can take all of it out to use anywhere: a spreadsheet, Obsidian, Notion,
Airtable, a Discord channel, or a script of your own. Everything here uses
the same fields, described below, so whatever you build keeps working.

Nothing here is on until you use it, and nothing is sent anywhere unless you
add an action that sends it.

There are three ways to get the information:

1. **Export a file:** in the plug-in window, **⋯ → Export…**, or `dcm data` on
   the command line.
2. **Actions:** "when this happens, run this". DAW Commit runs a script, or
   sends the event to a web address, when you save a version, tag a
   milestone, or add or tick off a task.
3. **The local API:** the engine's own web address on your computer, for
   apps you write.

## The format (`daw-commit/1`)

`dcm data` (JSON) gives one object:

```json
{
  "format": "daw-commit/1",
  "song": { "name": "Midnight Drive", "branch": "main", "version": "<id of the version you're on>" },
  "branches": [ { "name": "main", "head": "<id>" }, { "name": "faster chorus", "head": "<id>" } ],
  "versions": [ <version>, ... ],
  "tasks": [ <task>, ... ]
}
```

Versions are newest first, across every branch. Ids are 64 hex characters;
`short` is the first 10, as the window shows them. Times are UTC, like
`2026-12-20T10:00:00Z`.

**A version**

| Field | What it is |
|---|---|
| `id`, `short` | Its id, and the short form. |
| `time` | When it was saved. |
| `author` | Who saved it (the name, never an email). |
| `title` | Its name: the first line of what you typed when saving. |
| `details` | The rest of what you typed, if anything. |
| `branch` | The branch it was saved on. |
| `parents` | The version(s) it came from: two for a merge, none for the first. |
| `tags` | Its milestone tags, e.g. `["Mix", "Sent to label"]`. |
| `note` | Its note. |
| `star`, `hidden` | Starred, or hidden from History (`true`/`false`). |
| `summary` | The plain-English summary, e.g. `Tempo 120 → 124 BPM, Bass down 6 dB`. Empty when not worked out yet: `dcm data --summaries` works them all out first (slow on a big project). |
| `tasks_done` | The song's tasks ticked off while on this version. |

**A task** (tasks are for the whole song, the same on every branch)

| Field | What it is |
|---|---|
| `id` | Its id, e.g. `t-3fa9c2d1`. Stays the same when renamed. |
| `text` | The task. |
| `done` | Ticked off (`true`/`false`). |
| `added`, `added_in` | When it was added, and the version you were on. |
| `done_at`, `done_in` | When it was ticked off, and the version you were on. Empty while not done. |

What's never in it: file paths, your samples or sets, and anything about
your computer.

### CSV and Markdown

- `dcm data --format csv` is the versions table, one row per version;
  `--table tasks` is the tasks table. The columns are the fields above.
  Lists are joined with `; `, and yes/no is `yes` or empty.
- `dcm data --format markdown` is the song as notes: open and done tasks as
  checkboxes, then each version with its tags, summary, note and ticked
  tasks.
- `-o FILE` writes it to a file. **Export…** in the window writes it to your
  Downloads folder, e.g. `Midnight Drive - versions.csv`.

## Actions: "when this happens, run this"

In the window: **⋯ → Export… → Advanced**. On the command line:

```sh
dcm action add --on version.saved --webhook https://hooks.zapier.com/...
dcm action add --on task.done,milestone.tagged --run /Users/you/scripts/post.sh --name "Post to Discord"
dcm action                 # list them, with what happened lately
dcm action test a-1f2e3d4c # run one now with a sample event
dcm action remove a-1f2e3d4c
```

Add `--all-projects` to run one for every song. Actions are kept in your own
settings folder (`actions.json`), never in a project, so a project someone
shares with you can't run anything on your computer.

### Events

Every event sends `format`, `event`, `time` (when it happened) and `song`
(as above), plus:

| Event | When | Also sends |
|---|---|---|
| `version.saved` | You save a version, merge a branch in, undo a version, or keep an older one. | `how` (`commit`, `merge`, `undo` or `keep`) and `version` (a version, without tags or note yet). |
| `milestone.tagged` | You put a tag on a version. | `tag` and `version`. |
| `task.added` | You add a task (also from **What to try next?** when saving). | `task`. |
| `task.done` | You tick off a task. | `task`. |

`dcm action test` sends the action's first event with `"test": true` and
nothing else.

### How they run

- **A script** gets the event as JSON on its standard input. It runs in the
  project folder, with `DCM_EVENT` (the event's name) and `DCM_PROJECT` (the
  folder) set. Give its full path; on a Mac or Linux it must be executable
  (`chmod +x`). It's stopped after 60 seconds.
- **A web address** gets the event as the body of a `POST`, with
  `Content-Type: application/json`. If it doesn't answer with success (2xx),
  it's tried again at the next two events, then dropped.
- Neither ever holds up saving: they run in the background, after the save.
  What happened (ran, sent, or why not) is in `actions.log` in the settings
  folder, and under **What happened lately** in the window.

The settings folder is `~/Library/Application Support/DAW Commit` on a Mac
and `%APPDATA%\DAW Commit` on Windows.

## The local API

While the plug-in window is open, its engine answers on your own computer
only (`127.0.0.1`). It's for apps you write; everything the window does goes
through it.

- **Where:** `engine.json` in the settings folder has `port` and `token`.
  Only your user account can read it.
- **Every call** needs the header `X-DCM-Token: <token>`. Without it the
  engine answers 403.
- **Answers** are JSON: `{"schema": 1, "ok": true, "command": "...", "result": {...}}`,
  or `{"ok": false, "error": {"code": "...", "message": "..."}}` with a 4xx
  status.
- `project` is the project folder's full path.

The calls for your information:

| Call | What it does |
|---|---|
| `GET /api/data?project=...&format=json` | The song in the format above (`result` is the object). `format=csv` or `markdown` gives `{"format", "text"}`; `&table=tasks` for the tasks CSV. |
| `POST /api/data/save` `{"project", "format", "table"}` | Writes it to Downloads; answers `{"written": "<path>"}`. |
| `GET /api/log?project=...` | Versions of the branch you're on (`&all=true`: every branch), with search and filters (`search`, `since`, `until`, `starred`, `tag`). |
| `GET /api/tasks?project=...` | The song's tasks. |
| `POST /api/task` `{"project", "op", "arg", "text"}` | `op`: `add` (arg: the text), `done`, `undo`, `remove` (arg: its number or id), `edit` (arg: number or id, text: the new text). |
| `GET /api/actions?project=...` | Actions, the events, and what happened lately. |
| `POST /api/action` `{"project", "op", ...}` | `op`: `add` (`on`, and `run` or `webhook`, `name`, `all_projects`), `remove` or `test` (`id`). |

The engine was started by the plug-in, and stops with it: an app should read
`engine.json` each time it starts, and expect the port to change.

When developing DAW Commit, start the engine with `DCM_DEV=1` to see every
call, with its fields, at `/api/docs`.

## Notion

Linking a song to Notion (optional) keeps two files in the project's
`.r3v` folder, neither shared with R3V: `notion.json` (which page and
databases, and the song's choices) and `notion-queue.json` (changes waiting
to go). Keys are never in either: they're in `notion-key.json` in DAW
Commit's settings folder, readable by your computer user only. Templates
of your own are JSON files in DAW Commit's settings folder
(`notion-profiles/`): names of databases and properties only. The Music
Projects template is described in `src/dawcommit/notion/template.py`.

The local API's Notion calls are under `/api/notion/` (`GET /api/notion`,
`POST /api/notion/connect`, `/link`, `/sync`, `/set` and so on); they answer
the same JSON as `dcm notion ... --json`.

