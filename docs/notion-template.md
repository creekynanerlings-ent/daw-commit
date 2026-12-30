# Music Projects: Notion template

Use this file when creating or updating a music workspace in Notion. It describes the owner's "Music Projects" page as read on December 29, 2026. Copy the structure, not the song data.

## Page layout

- Title: **Music Projects**, with a red music-note icon
- Buttons under the title, in order: **New Music**, **New Assets**, **New Task**
- **Music Projects & Releases**: board view, full width
- Below it, side by side: **Studio Tasks** (left) and **Assets & Tools** (right)

## Visual presentation

### Overall look

- Clean and minimal, seen in dark mode, with no cover image
- Color carries meaning: it marks stage, genre, type and status
- Plenty of space at the top: large icon, large title, then a short stack of buttons

### Icons

| Where | Icon |
|---|---|
| Page | Large red beamed music notes |
| New Music, New Assets, New Task buttons | Small blue circle with a plus, on a rounded outlined button |
| Music Projects & Releases heading | Gray music notes |
| Studio Tasks heading | Gray mixer fader |
| Assets & Tools heading | Gray control knobs |
| Song pages and cards | Blue music album |
| Task rows and pages | Blue check badge |
| Asset cards | Blue hammer |

### View labels

Each database has a single view, labeled with a small rounded pill: **Music Projects** (music note), **Studio Tasks** (checkbox) and **Assets & Tools** (hammer). A blue **New** button sits at the right.

### Project board

- Each column is lightly tinted in its status color, with a colored pill and a card count at the top and **+ New page** at the bottom
- Cards are rounded and tinted to match their column
- Card layout, top to bottom: icon and bold song name; artist avatar with genre and project type tags; release date and status pill; first studio task with a "+N" count; comment count
- Empty fields are hidden, so cards vary in height
- The board is wider than the page and scrolls sideways

### Studio Tasks

A plain, compact list: check badge and task name on the left, status pill on the right.

### Assets & Tools

A single column of rounded cards. Line 1 is the hammer icon and bold name. Line 2 is the status pill, type tag, link and a **Favorite** checkbox.

### Tag colors

| Field | Colors |
|---|---|
| Genre | Hip-Hop purple, Lo-Fi red, Trap orange, Chill R&B dark gray |
| Project Type | Song brown |
| Task Status | Not started gray, In progress blue, Done green |
| Task Type | Recording orange, Editing gray, Mixing blue, Mastering pink, Admin yellow |
| Asset Type | Stem pink, Plugin blue |

## Database 1: Music Projects & Releases

One page per song or album. Board grouped by **Status**, with colored columns.

### Properties

| Property | Type | Values or use |
|---|---|---|
| Name | Title | Song name in capitals. Albums end in `[ALBUM]` |
| Artist / Client | Person | Who the project is for |
| Assets & Tools | Relation | Links to Assets & Tools |
| Distributor / Label | Text | |
| Genre | Select or multi-select | Hip-Hop, Lo-Fi, Trap, Chill R&B |
| Project Type | Select | Song (albums are separate pages) |
| Relation | Relation | Links a song to its album |
| Release Date | Date | |
| Status | Status | See below |
| Streaming Links | Text | |
| Studio Tasks | Relation | Links to Studio Tasks |

### Status columns, in board order

| Column | Color | Status group |
|---|---|---|
| Idea (default) | Gray | To-do |
| In progress | Blue | In progress |
| Session | Pink | In progress |
| Arrangement | Orange | In progress |
| Recording/Editing | Red | In progress |
| Mixing | Purple | In progress |
| Mastering | Yellow | Complete |
| Released | Green | Complete |

### Card shows

Name, artist, genre, project type, release date, status and linked studio tasks.

### Inside a song page

Properties only; the page body is left empty. Comments are the session log: one short note about what was done, for example "Worked on chorus drums and added an intro and bridge."

## Database 2: Studio Tasks

One page per task, each linked to a song.

| Property | Type | Values or use |
|---|---|---|
| Name | Title | Starts with a verb: "Finish Verse Lyrics", "Fix Clips in Samples" |
| Assigned To | Person | |
| Due Date | Date | |
| Music Project | Relation | The song this task belongs to |
| Status | Status | Not started, In progress, Done |
| Task Type | Select | Recording, Editing, Mixing, Mastering, Admin |

To close a task, set **Status** to **Done**.

The view on the main page showed only two tasks, both In progress, so it appears to be filtered.

## Database 3: Assets & Tools

Cards for stems and plugins. The names in the first column are descriptive, because the card view does not show property labels.

| Field | Values seen |
|---|---|
| Name | "Lead Vocal – Final", "Drum Bus", "Serum" |
| Status | Not started, In progress, Done |
| Type | Stem, Plugin |
| Link or source | Text or URL |
| Favorite | Checkbox |

## Rules for Claude

1. To add a song, create a page in Music Projects & Releases with Status **Idea**, unless told otherwise.
2. To add a task, create it in Studio Tasks and set **Music Project**.
3. Do not move cards between columns unless asked.
4. Use the existing option names exactly. Do not create near-duplicates.
5. Leave unknown fields empty rather than guessing.

## What DAW Commit makes

When Music Projects isn't in the workspace you connect, DAW Commit makes it
from this description (`src/dawcommit/notion/template.py`):

- the **Music Projects** page with its red music icon;
- the three databases, with every property, option, colour and Status
  group above, and the links between them (a song's album is the
  **Relation** property, added once the database exists);
- one view each: **Music Projects** as a board grouped by Status,
  **Studio Tasks** as a list, **Assets & Tools** as a gallery of small cards;
- new song pages with the blue album icon, and new tasks with the blue
  check badge.

Notion also gives every new database its own table view, **Default view**,
first; the views above come after it. Delete that tab in Notion if you
don't want it (DAW Commit reads through any view without a filter, and adds
one called **DAW Commit** only if a database has none).

Notion doesn't let apps make buttons, so **New Music**, **New Assets** and
**New Task** aren't made, and neither is the side-by-side layout of the two
lower databases. Add them in Notion if you want them; DAW Commit doesn't need
them. It never moves a card unless you turn on "Milestone tags move the
song's card".
