# Features to try in Live

One line per feature: **what** — the steps — what you should see. Areas are
the `##` headings (`/live-test <area>`). A new feature gets a line here in
the change that adds it.

## install
- **Plug-in shows in Live** — Settings › Plug-Ins › Rescan; Plug-Ins ›
  VST3 › DAW Commit — DAW Commit is listed and loads on a track.
- **Test build in About** — ⋯ › About and help — "This is a test build
  (test <commit>)".
- **Engine starts** — open the plug-in window — the song list or the song
  shows, no "Starting DAW Commit again…" for more than a few seconds.

## first-run
- **Finds the song** — add DAW Commit to a new, saved song — "Turn on
  versions for <song>?", with its folder; Turn on versions makes the first
  version.
- **Not this song** — on the question, Not this song… — the folder picker.
- **A song with versions** — add DAW Commit to a song that has versions but
  isn't in the window's list (copied from another computer, or moved) —
  "Show the versions of <song>?", by the name its versions were given; Show
  versions opens them, no "Turn on versions".

## save
- **Save a version** — change something, save in Live, describe it, Save
  version — the version is first in History, and Changes is empty.
- **Throw away changes** — change something, Discard, then Undo — the change
  is gone, then back.

## changes
- **Plug-in value** — change a device's parameter, save in Live — Changes
  names the track, device, parameter, old and new value.
- **Sample repointed or moved** — replace a clip's sample / move a clip,
  save — Changes says which sample changed to which, or where the clip moved.
- **An older set saved by a newer Live** — open a set made in an older Live,
  change one thing, save (Live asks to Save As: replace it) — Changes says
  that one thing; Live's own additions (empty automation lists, freeze
  notes, new device settings, its library found where it's installed) say
  nothing, or "new settings from Live …".
- **Fits the plug-in window** — a long change line, at the plug-in's own
  size — nothing is cut off on the right, and History doesn't jump.

## history
- **Go to a version and back** — History › a version › Go to this version;
  answer Live — Live reopens the song as it was; Back to latest.
- **Search** — type a word from a version's description — only matching
  versions show.

## tracks
- **Bring back one track** — History › an older version › Tracks › Bring
  back… on a track › Bring back; answer Live — the track is as it was, the
  others as today; Undo puts it back.
- **Keep both** — same, Keep both — a copy "(from <version>)" beside it.
- **Last changed in** — a version's Tracks list — each track says "last
  changed in …"; clicking opens that version.

## listen
- **Listen to a bounce** — History › a version with a bounce › ▶ Listen —
  it plays in the window (not through Live), the time moves, the waveform
  shows.
- **AIFF** — ▶ Listen on an .aif — it plays.
- **A/B** — open a second version's bounce, switch A/B while playing — the
  other plays from the same point.

## bisect
- **Find when it broke** — ⋯ › Find when it broke…, pick fine and wrong,
  Start; answer each step — "Opening … in Live…" until Live has reopened
  the version, then the question; the window that opens with the song
  carries on with the same search (add DAW Commit again at a version
  without it: it resumes); ends on "It broke in …"; Back to latest.
- **Hand-off warnings** — switch to a branch or go to a version saved
  before DAW Commit was on a track — the dialog says "This window closes
  and doesn't come back"; with a set last saved by an older Live, it says
  Live may offer Save As…; choose Cancel in Live's question — the blue bar
  goes away by itself ("Live kept the set open: nothing changed"), no Stop
  needed.

## labels
- **Milestone** — + Milestone on a version — ⚑ chip, shown in the header.
- **Tag** — + Tag, type a word — a grey chip; Milestones only hides it.
- **Note** — write a note on a version — kept after reopening the window.
- **Own milestones and stages** — ⋯ › Milestones… add, recolour, rename —
  the chips change everywhere.

## tasks
- **Tasks** — add, tick, reorder (Alt+↑/↓), set a stage — kept for the song,
  the same on every branch.

## branches
- **Start with a kind** — Branches: kind Idea, name, Start branch — "It will
  be called idea/…"; the header says on idea/….
- **Milestone kind** — kind Milestone, Mix — mix/….
- **Clash** — with a branch "idea", try kind Idea — the message, Start
  branch greyed out.
- **Grouped** — the tab — main first, then Ideas, the milestones, Edits;
  fold a heading.
- **Switch with Live open** — Switch; answer Live — Live reopens the song as
  it is on that branch; unsaved changes parked, back on return.
- **Bring in** — Bring into main — the dialog (its note folded); after it,
  main has the idea's change.

## window
- **Tab order** — drag a tab; ⋯ › Reset tab order — kept after reopening;
  back to Changes, Tasks, Branches, History.
- **Dark and light** — ⋯ › Window › Dark / Light — the window follows.
- **The new look** — open each tab beside Live — graphite like Live's own window, the Atkinson font; Changes is one line with **● Save version** (+ Details, next task, milestone folds out); History shows only the search and **Filter**; a version's Back up and Undo are in its ⋯; a task's or file's buttons are grey until you point at the row.
- **Easy without help** — a new song, a change, an older version — first run: the found song is one big Use “…” button; a new song shows only **● Save first version**, then one line about ⌘S; Changes says what changed in the song first, with the files folded under it; an older version is one amber line (**Back to latest**, the rest in its ⋯); the switch message says where your unsaved change waits; Branches shows a count only when a branch has something new.
- **A copied song** — copy a song's folder (with DAW Commit on a track), open the copy in Live, open the plug-in — it offers **Turn on versions** for the copy, not the other song's versions; Change song… offers the song Live has open.
- **Branch group** — Branches tab: a **Group** box (starting as *idea*), a "/", and a **Name** box, no Kind menu; type *vocals* and *take 2* — "It will be called “vocals/take 2”", it's made and listed under **vocals**, and *vocals* is suggested in the Group box next time; a "/" in either box says "Use the two boxes" and Start branch waits.; the next branch starts with the group the last one had; the **+** on a group's heading fills in that group and puts the cursor in Name.
- **Small window / large text** — make the plug-in window small — nothing
  cut off.
- **Less to read, and the help line** — open the plug-in window and go through each tab, the ⋯ menu and its dialogs: each shows a few short lines. Point at a button or line, or Tab to it: the strip along the window's foot says what it does, and clears when you leave. In the hand-off dialog a warning's **How?** opens the user guide in the browser at "Answer Live when it closes your song". With Live's text bigger (or the Mac's larger text), the strip still shows two whole lines.

## drives
- **External drive** — a copy of the demo song on an exFAT drive (ask
  first): save a version, switch a branch — no `._` files in Changes, it
  works as on the Mac's own disk.
- **Copied song** — switch a branch and back, then copy the song's folder
  in Finder and add the copy — Changes says nothing changed (no Song.als
  "(no changes)").

## backup
- **Back up a version** — History › Back up… — a Live Set folder that opens
  in Live, with its samples.

## notion (only if the user says so)
- **Connect and sync** — ⋯ › Notion… — tasks and versions show in the
  Music Projects template.
