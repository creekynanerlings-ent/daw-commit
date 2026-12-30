# DAW Commit: User Guide

DAW Commit is a plugin for Ableton Live that keeps **versions** of your songs.
Save a version whenever the track sounds good. Later you can go back to how
the song sounded yesterday, last week, or before you "fixed" the drums, and
then come back to today.

You don't need to know anything about computers or programming to use it. If
you can save a song in Live, you can use DAW Commit.

![The DAW Commit plugin window open in Ableton Live](images/live-plugin-window.png)

---

## Contents

1. [New to this? Start here](#new-to-this-start-here)
2. [Words you'll see](#words-youll-see)
3. [What you need](#what-you-need)
4. [Install on a Mac](#install-on-a-mac)
5. [Install on Windows](#install-on-windows)
6. [Add it to your song](#add-it-to-your-song)
7. [Your first ten minutes](#your-first-ten-minutes)
8. [Save a version](#save-a-version)
9. [Look back at old versions](#look-back-at-old-versions)
10. [Mark milestones and keep notes](#mark-milestones-and-keep-notes)
11. [Back up a version](#back-up-a-version)
12. [Take back one version (undo)](#take-back-one-version-undo)
13. [Try an idea without risking your song (branches)](#try-an-idea-without-risking-your-song-branches)
14. [Keep the idea (merge)](#keep-the-idea-merge)
15. [When Live closes and reopens your song](#when-live-closes-and-reopens-your-song)
16. [Dark or light window](#dark-or-light-window)
17. [Good habits](#good-habits)
18. [Problems and fixes](#problems-and-fixes)
19. [Privacy: what it sends where](#privacy-what-it-sends-where)
20. [Remove DAW Commit](#remove-daw-commit)

---

## New to this? Start here

### The problem it solves

You've probably done this:

```
Midnight Drive.als
Midnight Drive v2.als
Midnight Drive v3 NEW BASS.als
Midnight Drive v3 NEW BASS (old drums).als
Midnight Drive FINAL.als
Midnight Drive FINAL final USE THIS.als
```

It works, until you can't remember which file had the good chorus, or which
one you sent to the singer. DAW Commit does the same job without the mess:
you keep **one** song, and it keeps the earlier versions for you, each with a
short note saying what you changed.

### How it works, in studio terms

Think of it like a studio notebook that also keeps a copy of the session
every time you write in it.

| In the studio | In DAW Commit |
|---|---|
| Writing "Day 3: new bass line, chorus at 124 BPM" in the session notebook | **Saving a version** with a note |
| Flipping back through the notebook | The **History** tab |
| Pulling out last Tuesday's session to hear it again | **Go to this version** |
| Doing a remix or a second take on a copy, so the keeper stays safe | A **branch** |
| Comping: taking the best bits of the second take back into the keeper | A **merge** |
| Putting something on the shelf to deal with later | **Parked** changes |

### What happens to your files

Nothing strange. Your song stays where it is, as a normal Live project you can
open without the plugin. DAW Commit adds one hidden folder, called `.r3v`,
inside your project folder, and keeps the versions there. Nothing is uploaded:
everything stays on your computer.

### Live's Save and a version are different things

This is the one idea worth getting right from the start:

- **Live's Save** (⌘S on a Mac, Ctrl+S on Windows) writes your song to disk,
  over the top of what was there. Keep doing it as often as you always do.
- **A version** is an extra snapshot you choose to keep, with a note. You can
  always go back to it, however many times you've pressed Save since.

The plugin only sees what Live has saved. So the order is always:
**Save in Live first, then save a version.**

---

## Words you'll see

| Word | What it means |
|---|---|
| **Version** | A snapshot of your whole song (the set, samples and all) at one moment, with your note. Some screens call saving one a **commit**. |
| **Note** | The short description you type for a version, like "new drum groove". You can also add longer **notes** to a version later, in History. |
| **Star** | A mark on a version you like, to find it again. |
| **Hide** | Leave a version out of History. Nothing is deleted. |
| **Restore this file** | Bring back one file as it was in an older version; the rest of the song stays. |
| **Milestone** | A tag you put on a version to find it again, like **Demo**, **Mix** or **Master**. |
| **Task** | Something to try or fix in the song, ticked off when it's done. A song has one task list, the same on every branch and version. |
| **Stage** | What kind of work a task is: Recording, Editing, Mixing, Mastering or Admin. |
| **⋯ (More)** | The menu at the top right: Project check, Export, Notion, your Milestones and Stages, Refresh, and whether the window is dark or light. |
| **Changes** | What you've changed and saved in Live since your last version. |
| **History** | The list of every version you've saved, newest at the top. |
| **You are here** | The version your song is on right now. |
| **main** | Your main song: the normal, everyday path your versions go on. |
| **Branch** | A separate path for trying an idea. Versions you save there don't touch main. |
| **Switch** | Move your song to another branch. |
| **Merge** | Bring the changes from one branch into another (usually into main). |
| **Both changed the same setting** | During a merge, both branches changed the same knob or fader to different values, so you pick which one to keep. |
| **Parked** | Changes you hadn't saved as a version yet, put safely aside when you went somewhere else. They come back when you return. |
| **Discard** | Throw away changes you don't want. |
| **Go to this version** | Turn your whole song back into an older version (you can come back). |
| **Undo this version** | Take back just what one version changed, and keep everything after it. |
| **Back up** | Save a version as a separate Live Set you can open any time. |

---

## What you need

- **Ableton Live 12** (Intro, Standard or Suite). Live 11 should also work.
- A **Mac** with Apple Silicon (M1 or later) or an Intel chip, on macOS 11 or newer,
  or a **Windows 10/11** PC. The Mac installer is the same file for both chips.
- The installer file:
  - Mac: **DAW Commit 0.2.0.pkg**
  - Windows: **DAW Commit 0.2.0 Setup.exe**

Your song needs to be saved as a **Live project**: a folder with your `.als`
file and a folder called **Ableton Project Info** inside it. Live makes this
folder for you the first time you save a song, so if you've saved your song
at least once, you already have one.

---

## Install on a Mac

1. **Quit Ableton Live** if it's open.
2. **Double-click** `DAW Commit 0.2.0.pkg`.
3. If your Mac says the installer **"can't be opened"** or is from an
   **"unidentified developer"**, that's expected for now. Do this:
   1. Click **Done** (or **OK**) on the warning.
   2. Open **System Settings** → **Privacy & Security**.
   3. Scroll down. Next to the message about "DAW Commit", click
      **Open Anyway**, and confirm.
4. Follow the installer: **Continue** → **Install**. Your Mac asks for your
   password; that's your normal Mac login password.
5. Click **Close** when it says the installation was successful.

That's it. There's nothing else to install.

---

## Install on Windows

1. **Close Ableton Live** if it's open.
2. **Double-click** `DAW Commit 0.2.0 Setup.exe`.
3. If Windows shows **"Windows protected your PC"**, click **More info**, then
   **Run anyway**. (This appears because the installer isn't signed yet.)
4. Click **Yes** if Windows asks whether to allow changes.
5. Click through the installer: **Next** → **Install** → **Finish**.

---

## Add it to your song

You do this once per song.

1. **Open Live** and open your song.
2. In Live's browser on the left, click **Plug-Ins**. Open the
   **Creeky Nanerlings Productions** folder and find **DAW Commit**.
   - Don't see it? See [The plugin isn't in Live's list](#the-plugin-isnt-in-lives-list).

   ![Live's browser: Plug-Ins on the left, then DAW Commit inside the Creeky Nanerlings Productions folder](images/live-browser-plugins.png)

3. **Drag DAW Commit onto the Main track** (the master track, at the bottom
   of the track list). Any track works, but Main is easy to find again. It
   doesn't change your sound at all: audio passes straight through.

   ![DAW Commit in the device area at the bottom of Live, with the Main track selected](images/live-on-main-track.png)

4. Open the plugin's window: click the **wrench icon** on the plugin, in the
   device area at the bottom of the screen.

   ![The wrench icon in the DAW Commit device's title bar](images/live-wrench.png)

5. The first time, it asks **"Which project is this?"**
   - Click **Use (your song's name)**. It suggests the song you have open.
   - Or click **Choose folder…** and pick your song's project folder (the one
     with "Ableton Project Info" in it).

   ![The plugin asks which project this is, with a Use Night Bus button](images/first-which-project.png)

6. It asks **"Start keeping versions of (your song)?"**. Click
   **Start tracking it**.

   ![The plugin asks whether to start keeping versions, with Start tracking it](images/first-start-tracking.png)

7. The **Changes** tab opens and lists the files in your project. Save your
   first version: type a note like *"First version"* in **"What changed?"**
   and press **Enter** (or click **Save version**). See [Save a version](#save-a-version).

   ![The Changes tab right after tracking starts, listing the project's files](images/first-tracked.png)

8. **Save your song in Live** (⌘S on Mac, Ctrl+S on Windows), so the plugin
   remembers which project it belongs to.

From now on, whenever you open this song, the plugin is already set up.

---

## Your first ten minutes

A quick tour to get the feel of it. Try it on a song you don't mind
experimenting with.

1. **Set it up** on your song: [Add it to your song](#add-it-to-your-song).
   Your first version is saved.
2. **Change something you'll hear.** Nudge the tempo, mute a track, turn a
   fader down.
3. **Save in Live** (⌘S / Ctrl+S).
4. **Look at Changes** in the plugin. Within a few seconds it shows what you
   changed, in music words: *"Tempo 120 → 124 BPM"*.
5. **Save a second version** with a note: *"faster"*.
6. **Open History.** Both versions are there, newest at the top, with
   **you are here** on the newest.
7. **Go back:** click your first version, then **Go to this version**. Live
   closes the song for a moment and reopens it: press play, and it's the old
   tempo. (Live asks whether to save; the plugin tells you which button to
   click.)
8. **Come back:** click **Back to latest** in the amber bar at the top. You're
   on the newest version again.

That's the whole idea. Everything else in this guide is a variation on it.

---

## Save a version

Do this whenever you're happy with where the song is, or before you try
something risky.

1. **Save in Live first** (⌘S / Ctrl+S). The plugin only sees what Live has
   saved.
2. Open the plugin window (wrench icon) and go to the **Changes** tab.
   Within a few seconds it lists what changed since your last version. Click a
   file to see the details, in Live's words: for example *"Tempo 124 → 126
   BPM"*, *"Bass (MIDI track): Volume 0 dB → −6 dB"* or *"Reverb added"*.

   ![Changes lists Midnight Drive.als; clicked open it shows Tempo 124 → 126 BPM](images/changes-detail.png)

3. Type a short note in **"What changed?"**, like *"new drum groove"*. There's
   a **Details** box under it if you want to write more, and a
   **What to try next?** box: anything you type there is added to the song's
   tasks, so next time you know where you left off.
4. Press **Enter** (or click **Save version**).

   ![A note typed in What changed?, with the Save version button highlighted](images/changes-note.png)

Your version is saved. A message at the bottom says so, and the version is
now in the **History** tab.

![Changes is empty again and a message says the version was saved](images/changes-committed.png)

**Tip:** Short, clear notes make old versions easy to find later.
"Louder chorus, new hi-hats" beats "stuff".

Above the note box, **Saving on main** (or the branch's name) tells you
where the version will go. Wrong branch? **Switch…** next to it opens the
**Branches** tab.

### What the words mean

Next to each file in Changes is a coloured word:

- **New**: a new file, like a sample you just recorded.
- **Changed**: a file you changed, usually your song's `.als`.
- **Removed**: a file you deleted.
- **Moved**: a file you moved or renamed, like a sample you put in
  another folder.

Inside a song, each track says **New**, **Changed** or **Removed** the same
way, with what changed in it underneath.

### Saved with which Live?

Next to each changed song, Changes says which Live saved it last (for example
*saved with Live 12.4.17*). Handy when a friend's copy of Live is older than
yours.

### Throwing away changes

In the **Changes** tab you can **Discard** changes you don't want, to put the
song back as it was in your last version. Point at a file (or press Tab to
reach it) to see its **Discard** button.

Changed your mind? The message that says it's discarded has an **Undo**
button: it puts your changes back. Only the last discard can be undone, and
only until you save a version, switch, or change those files again.

---

## Look back at old versions

Open the **History** tab (the last tab). It lists every version, newest at the top, with
your notes. **"you are here"** marks the version you're on.

![History: a list of versions with notes and dates, and a tree of colored lines on the left](images/history.png)

The colored lines on the left are a **tree** of your branches: each branch has
its own color (main is purple), a line splits off where a branch started, and
joins back in where it was merged. Click **This branch** at the top to see
only the versions that led to where you are; **All branches** shows them all.
Clicking a version that started a branch, or a merge, says so under its name
("Started *faster chorus* from … on main", "Merged *faster chorus* into
main").

Click a version to see what it changed, in music words (here, the Bass
track's volume went from 0 dB to −14 dB). **In short** sums it up in one
line, like *"Tempo 120 → 128 BPM, Bass down 6 dB"*; once you've opened a
version, that line shows under its name in the list too.

![A version clicked in History, with Go to this version, Back up this version and Undo this version highlighted](images/history-version.png)

Files you moved show as **moved** (*Samples/kick.wav → Stems/kick.wav*), not
as one deleted and one added. Click **History of this file** next to any file
to list every version that added, changed, moved or deleted it; click one of
those to jump to it. (The **History** button next to a file in **Changes**
does the same.)

![History of this file lists each version that added or changed Midnight Drive.als](images/history-file.png)

Then you can:

- **Back up this version…**: saves that version as a Live Set you can open
  any time, without touching your song. See
  [Back up a version](#back-up-a-version).
- **Go to this version**: turns your song back into that version. (Live
  closes and reopens the song for a moment; see
  [below](#when-live-closes-and-reopens-your-song).)
  - Changes you hadn't saved as a version aren't lost: they're put aside
    (**parked**) and come back when you return.
- **Back to latest** (in the amber bar at the top while you're on an older
  version), or **Go to latest** on the newest version in **History**: takes
  you back to the newest version.

### Find a version

In a long history, type in the **search** box above the list: it looks in
each version's name and details, its notes and tags, the tasks you ticked off
in it, and its
**In short** line, and in the names of the tracks, devices and samples in your
song. *"bass"* finds every version where you wrote about the bass, changed its
level, or had a track called Bass. Next to it, pick **Past week**, **Past
month** or **Pick dates…** to see only versions saved then.

The first time you open History on a song with a long history, DAW Commit
works out each version's **In short** line in the background, newest first.
Until it's done, the search box says *"Still summarizing 120 versions: more may
match"*, and more results appear as it goes.

![The search box with "bass" typed in and a starred version in the list](images/history-find.png)

- **Star** a version you like (the ☆ on the right of its row) to find it
  again: **★ Starred** at the top then shows only those.
- **Hide** a version you'll never want (click it, then **Hide** next to its
  date). It's not deleted: **Show hidden** at the top brings hidden ones back
  into the list, and **Show in history** puts one back for good.

### Bring back one file

Lost a take, or liked one sample better before? You don't have to go back
to that whole version. Click the version, then **Restore this file** next to
the file: just that file goes back to how it was then, and the rest of your
song stays as it is now. A file you deleted since comes back too.

![A version clicked in History: In short: Bass down 14 dB, and Restore this file next to Midnight Drive.als](images/history-restore.png)

The message that says so has **Undo**, which puts the file back the way it was
a moment ago. If the file is a Live Set that's open in Live, Live closes and
reopens it, as when you go to a version.

### While you're on an older version

An amber bar at the top reminds you that you're listening to the past.

![The amber bar: You're on an older version of main, with Back to latest, Make this the latest and Start a branch from here](images/history-older-version.png)

Saving a version, merging, switching branches and undo wait while you're
here, because a new version always goes on top of the newest one. The bar
gives you three ways on:

- **Back to latest**: back to the newest version.
- **Make this the latest**: you liked it better back then. It saves the old
  version (with anything you changed since) as a new version on top of the
  newest one. The versions in between stay in History, so nothing is lost.
  Your song stays open in Live.
- **Start a branch from here**: type a name, and a new branch begins at that
  old version, where you can save and merge.

If you had unsaved changes when you went back, they wait under
**Parked changes** in the **Changes** tab. **Bring here** brings them into
where you are now; **Discard** throws them away (with **Undo** in the
message, in case you didn't mean to).

![Parked changes in the Changes tab: On main, 1 file, with Bring here and Discard](images/parked-changes.png)

---

## Mark milestones and keep notes

Some versions matter more than others: the demo you sent out, the mix you
were happy with, the master. Tag them, so you can find them again in a
long history. Notes keep your thinking with the version: what works, what
doesn't. The song's tasks keep track of what's left to do.

Tags, notes and tasks can be added or changed any time, and changing them
doesn't change any version.

### Tag a version

1. In **History**, click the version.
2. Click **+ Tag** under its buttons, then pick one: **Demo**,
   **Arrangement locked**, **Mix**, **Sent to label**, **Master** or
   **Released** (or whichever are in [your milestones](#your-own-milestones-and-stages)).
   Or type your own, like *"mix v3"*, and click **Tag**. Tick **Add to my
   milestones** first to offer it on every version, in every song, from
   then on.

   ![A version's tags: Mix, with + Tag open showing Demo, Arrangement locked, Sent to label, Master, Released and a box for your own](images/tags-version.png)

The tag shows next to the version in the list. To take it off, click the
**×** on it. To rename it on this version only, click its name. A version can have several tags, and the same tag can go on
several versions (a **Mix** tag on each mix pass, for example).

To see only your milestones, click **Milestones only** above the list.
Click it again to see every version.

![Milestones only: just the versions tagged Mix, Arrangement locked and Demo](images/history-milestones.png)

### Your own milestones and stages

The milestones offered in **+ Tag**, and the stages offered for tasks, are
lists you can change: click **⋯** at the top right, then **Milestones…** or
**Stages…**. Every song on this computer shares them.

- **Add one:** type it at the top, like *"Vocals done"* or *"Sound design"*,
  and click **Add**.
- **Rename one:** click its name, type the new one and click **Rename**. It's
  renamed everywhere it's used, in every song: the versions tagged with it,
  or the tasks with it. The message has **Undo**.
- **Give it any colour:** click its colour dot. Turn the colour wheel (the
  colour around it, how strong towards the edge), move **Lightness**, type a
  colour code like *#ff8a3d*, or click a quick colour. It shows how it looks
  in the dark and the light window, and the plugin keeps the text readable in
  both. Click **Done**.
- **Put them in order:** drag one by its ⠿, or click its name and press
  **Alt+↑** or **Alt+↓**.
- **Remove one:** click **Remove**. Versions and tasks that have it keep it;
  it's just no longer offered. The message has **Undo**.
- **Reset to the usual six** (or five) brings back the ones it came with.

![The Milestones list: each milestone with its colour, and Remove; Add at the top, Reset at the bottom](images/milestones-list.png)

![Changing a stage's colour: the colour wheel, Lightness, the colour code and quick colours, and how it looks in each window](images/stage-colour.png)

With [Notion](#connect-notion-optional) and **milestones move the card** on,
each milestone also says where it moves the song's card: **As the template
says**, **Doesn't move the card**, or a Status like **Mixing**. A stage that
isn't yet in Notion's **Task Type** column is added there the first time a task
with it is sent, in the nearest of Notion's colours. Renaming a stage moves
the song's tasks to the new name in Notion; the old option stays there until
you delete it in Notion.

Notion can't take a stage with a comma in its name (like *"Vocals, comp"*).
Those tasks still go to Notion, just with no **Task Type**: the plugin says so
once, and marks each such task **Not in Notion** in the Tasks tab. Rename the
stage without the comma to fix it.

### Tasks

The **Tasks** tab, the first tab, is the song's to-do list: things to try or
fix, like *"record the bridge vocals"*. A song has one task list. It's the
same on every branch and every version, so switching to a branch or going
back to an older version never hides a task. The number on the tab is how
many are left. When you open a song with tasks to do and nothing changed
yet, the plugin opens on **Tasks**, so you see where you left off.

- **Add one:** type it in the box at the top and press **Enter** (or click
  **Add**). What you type in **What to try next?** when you save a version
  is added here too.
- **Tick it off:** click anywhere on the task. The message that says it's
  done has **Undo**. Done tasks fold away under **Show N done**; untick one
  there to bring it back.
- **Give it a stage:** **Recording**, **Editing**, **Mixing**, **Mastering**
  or **Admin** (or [your own stages](#your-own-milestones-and-stages)), from
  the box next to the task (or when you add it). Once a
  task has a stage, a row of stages shows above the list: click one to see
  only those tasks.
- **Put them in order:** drag a task by its ⠿, or click it and press
  **Alt+↑** or **Alt+↓**.
- **Rename** a task in place, or **Remove** it. Removed by mistake? Click
  **Undo** in the message: it comes back in its place.
- Under each task, **from "..."** names the version it was added on. Click it
  to see that version in History.

![The Tasks tab: the Add box, the stages Recording and Mixing, and the song's tasks with their stages](images/tasks-tab.png)

The number next to a song in the project list is how many tasks are still to
do. If you used to-dos on versions before, they're moved into the song's tasks
the first time you open it. If the song is [linked to Notion](#connect-notion-optional),
the top of the tab says when it last synced, with **Sync now**.

### Notes

Under **What it changed**, each version has **Notes**: click **Add a note**
(or **Edit note**), write anything about the version, as long as you like,
and click **Save note**.

Below the note, **Tasks ticked off in this version** lists the tasks you
ticked while on that version, and a small ✓ with a number next to the
version in the list says how many.

![A version's note, "Chop works in the second verse. Kick is tamed.", and Tasks ticked off in this version: Tame the kick around 60 Hz](images/notes-version.png)

### Take your song's information anywhere

Click **⋯** at the top right of the window, then **Export…**, to save your song's versions,
tags, notes, summaries and tasks as a file in your **Downloads** folder:

- **Versions** or **Tasks**: a table for a spreadsheet (Excel, Numbers,
  Google Sheets, Airtable).
- **Everything as notes**: for Obsidian or any notes app.
- **Everything as data**: for scripts and apps.

Nothing is sent anywhere. Each export is a new file, so older ones are kept.

**Advanced: when something happens, run this.** Under **Advanced** in the
same window, DAW Commit can tell another app whenever you save a version,
tag a milestone, or add or tick off a task. Pick the events, then either
paste a web address (from Zapier, Make, Discord and so on) or choose a
script of your own, and click **Add**. **Try it** sends a test, and **What
happened lately** shows if anything went wrong. These are kept on your
computer, not in the song, so sharing a song never shares them.

What's in each file and event is described in
[Your song's information](data-format.md), for anyone building their own.

### Connect Notion (optional)

If you plan your songs in Notion, DAW Commit can keep the song's tasks in
step with it. You don't need Notion for anything else, and nothing is sent
to Notion until you connect.

1. Click **⋯** at the top right of the window, then **Notion…**, then **Connect with
   Notion**. Your browser opens Notion's own sign-in.
2. Choose the workspace you want, and click **Allow**. You can close the
   browser tab when it says DAW Commit is connected.
3. DAW Commit looks for **Music Projects** in that workspace. If it isn't
   there, click **Make Music Projects in Notion**, and it makes the page with
   three databases: *Music Projects & Releases*, *Studio Tasks* and *Assets &
   Tools*. ([What's in it](notion-template.md).)
4. It suggests the song page with your project's name (in capitals, like
   *MIDNIGHT DRIVE*). Click **Link to MIDNIGHT DRIVE**. No page yet? Click
   **Create MIDNIGHT DRIVE…**, and it asks before making one (Status *Idea*).

**Once linked:**

- The song's **Studio Tasks** show up as its tasks in DAW Commit. A task you
  add here is added there (*Not started*); ticking one off sets it to
  *Done*, and unticking puts it back the way it was.
- A task you add or change in Notion comes back the next time the song is
  opened, or when you click **Sync now**. If you changed the same task in
  both, Notion's wins.
- Each version you save adds a comment to the song's page, like "drop
  finally hits: Bass down 6 dB". You can turn that off.
- If you like, your milestone tags can move the song's card: **Mix** to
  *Mixing*, **Master** to *Mastering*, **Released** to *Released*. That's
  off until you turn it on.
- Offline? Changes wait and go when you're back online.

**What goes to Notion:** only the song's tasks, the version titles and
summaries you save (as comments), and, if you turn it on, the song's
status. Never your sets, samples or audio. The key Notion gives DAW Commit
is kept in a private file in DAW Commit's settings on your computer (only
your user can read it), not in the song, so sharing a song never shares
your Notion. **Disconnect Notion** (under Advanced) takes the
key back from Notion. See also [Privacy](#privacy-what-it-sends-where).

### Make your own Notion template

Use your own Notion layout instead of Music Projects: under **Advanced** in
the Notion window, open **Make your own template**, click **Start from
Music Projects**, and change the database and property names to yours. Type
a database's name next to **Show** to see its properties. Save it with a new
name and pick it under **Template**. You can share a template as a file with
anyone: it holds names only, nothing from your workspace.

Can't use the sign-in? Under **Advanced** you can paste a *personal access
token* from Notion's developer settings instead. With a token, make or
duplicate Music Projects yourself first: DAW Commit only makes it after
**Connect with Notion**.

---

## Back up a version

Want a copy of a version as a normal Live Set, to send to someone, play
live, or just keep? Click **Back up this version…** on a version in
**History**, or **⋯** → **Back up…** on a branch in **Branches** (for that
branch's newest version). DAW Commit asks which kind of backup you want:

![The Back up dialog: Just save the set, or Save and collect all, and Open it in Live afterwards](images/backup-dialog.png)

| | What you get | Where |
|---|---|---|
| **Just save the set** | One `.als` of that version. It uses your project's samples, so it's small. | Your project's **vc-backups** folder, named like *Song (main, 3f9c2a1b44, 2026-12-21).als* |
| **Save and collect all** | A whole project of its own with every sample copied in, like Live's **File → Collect All and Save**. Move it, share it, open it on another computer. | A new folder next to your project, like *Song (2026-12-21, 3f9c2a1b) Project* |

- **Save and collect all** says how much it copies first (for example
  "Copies 94 samples · about 3.7 GB"). A big copy takes a while, and into a
  folder Google Drive, Dropbox or iCloud syncs, all of it is uploaded too.
  It copies in the background: the dialog closes and a bar above the tabs
  shows how far it is. You can keep working, or even close the plugin's
  window: the bar is back when you open it again. **Stop** ends it and
  removes the half-made copy.
- Tick **Open it in Live afterwards** to open the backup straight away. Live
  closes the song you have open to do that; if it asks to save, choose
  **Save**.
- Your song and its versions don't change. The **vc-backups** folder is left
  out of versions, so backups never show up as changes.
- From the command line: `dcm backup <version or branch>`, or add
  `--collect` for a project with all its samples.

---

## Take back one version (undo)

Changed something a few versions ago and want only **that** change gone,
keeping everything you did after it? Say you turned the bass down on Tuesday,
added a vocal chop on Wednesday, and now want the bass back up but keep the
vocal chop. Use **Undo this version**:

1. In **History**, click the version.
2. Click **Undo this version**. It shows what goes back.
3. Click **Undo it**. A new version is saved that takes back just what that
   version changed (in a song, only the settings it changed). Nothing is
   deleted: the old version is still in History, and you can undo the undo.

![Undo Bass a bit quieter: a new version takes back what it changed in 1 file, with Undo it](images/undo-dialog.png)

If a **later** version changed the same setting again, it asks for each one:

- **Keep current**: leave it as it is now.
- **Take back**: put it back to how it was before that version.

(Changes you hadn't saved as a version are kept. Like a merge, Live closes
and reopens the song for a moment.)

> **Go to this version** is different: it turns your *whole* song back into
> that old version. **Undo this version** takes back only what *one* version
> changed.

---

## Try an idea without risking your song (branches)

A **branch** is a separate path for your song. Try a wild idea on a branch
(a faster chorus, a stripped-back remix, a different drop) and your main
song, called **main**, stays exactly as it was. If the idea doesn't work,
switch back to main and forget it. If it does, [merge](#keep-the-idea-merge)
it in.

![The Branches tab: faster chorus with Switch and Merge into main highlighted, and main marked current](images/branches.png)

### Start a branch

1. Open the **Branches** tab.
2. Type a name, like *"faster chorus"*, and click **Start branch**.
   The branch starts from the version you're on, and takes any unsaved
   changes with it.
3. Keep working in Live as usual and save versions. They go on the branch.

![A branch name typed into the New branch box, next to Start branch](images/branches-start.png)

The name at the top of the plugin (*on main*, *on faster chorus*) always
tells you which branch you're on.

Each branch shows its latest version. **See its versions** next to it opens
**History** at that version.

### Switch between branches

In the **Branches** tab, click **Switch** next to the branch you want.
Live closes and reopens the song, now showing that branch.

If you had changes you hadn't saved as a version, they're **parked**: put
aside on the branch you left, and they come back when you switch back to it.
You'll see them under **Parked changes** in the **Changes** tab, with
**Bring here** and **Discard** buttons.

---

## Keep the idea (merge)

Liked the idea? **Merge** brings it into your main song.

1. Switch to the branch you want to bring the idea **into** (usually
   **main**).
2. In the **Branches** tab, click **Merge into main** next to your idea's
   branch. (The button shows only when that branch has something new. Nothing
   new? It's under the branch's **⋯** instead.)
3. It shows which versions come in. Click **Merge**.
   Changes from both branches are combined, even on the same track: one
   branch can change a track's volume, an effect's settings or a plugin while
   the other changes something else on that track.
   Changes you hadn't saved as a version are kept and combined too.
4. Only if **both** branches changed the **same setting** differently (the
   same volume, the same effect knob, or the same plugin) does it ask. Each
   such setting gets one row, grouped by track, with a button for each branch
   showing its value:

   ![Merge faster chorus into main: the Bass track's Mixer Volume is -14.0 dB on main and -6.0 dB on faster chorus](images/merge-dialog.png)

   Click the branch whose value you want. **Take everything from** at the top
   picks one branch for all of them at once. Everything else is combined
   either way.
   - If one branch **deleted** a track the other changed, you choose for the
     whole track, and there's a third button, **Keep both**: both versions of
     the track side by side, so you can choose by ear.

Live closes and reopens the song with the merged result, saved as a new
version. In History you can see the branch's line join back into main:

![History after the merge: the pink faster chorus line joins back into main at the merge version](images/merge-history.png)

> **Plugins:** a plugin keeps all its settings in one block, so two
> different changes to the *same* plugin (say, both branches turned knobs on
> the same Wider) count as one setting changed on both sides.

---

## When Live closes and reopens your song

**Go to this version**, **Undo this version**, **Switch**, **Merge**,
**Discard** and bringing back parked changes all rewrite your song's files.
Live keeps the open song in memory and would save its own copy over the new
files, so DAW Commit has Live close the song for a moment. While your song is
open, a yellow bar at the top of the plugin reminds you of this.

1. You click the button and confirm with **Continue**.

   ![Switching to faster chorus: Live closes Midnight Drive for a moment. Live's Save button is marked choose this; Continue is highlighted](images/handoff-ask.png)

2. Live asks **"Save changes to (your song) before closing?"** The plugin
   shows which button to click, highlighted, both before you click
   **Continue** and while Live's question is on screen:

   ![The blue bar while waiting for Live: If Live asks Save changes, choose Save](images/handoff-bar.png)

   | You're doing | Click in Live | Why |
   |---|---|---|
   | **Merge**, **Undo this version**, **Switch**, **Go to this version**, bringing back parked changes | **Save** | Anything you changed since your last save is kept: combined into the merge or undo, or set aside until you come back. Nothing is lost. |
   | **Discard** | **Don't Save** | You're throwing those changes away anyway. |

   - **Cancel** stops everything: the song stays open and nothing changes.
     Then click **Stop** in the plugin's blue bar.
   - Live often asks even when you didn't change anything. That's normal;
     click the same button.
   - On a song in Google Drive, Dropbox or iCloud, Live can take a few
     seconds to save. DAW Commit waits for it before changing anything.
3. Live opens the song again a few seconds later, with the change done.
   Playback stops during this.
4. **The plugin window doesn't reopen by itself.** Click the wrench icon to
   open it; it shows how it went.

---

## Dark or light window

The plugin is dark, like Live. To change it, click **⋯** at the top right,
and under **Appearance** choose **Dark**, **Light**, or **Match my computer**
(light or dark with your Mac's or PC's own setting). It's kept for this
computer, for every song.

![The ⋯ menu: Project check, Export, Notion, Refresh, and Appearance with Dark, Light and Match my computer](images/more-menu.png)

![The Tasks tab in the light window](images/appearance-light.png)

---

## Good habits

- **Save a version before anything risky**: before a big arrangement change,
  before trying a new mix, before you let someone else at the song.
- **Save a version at the end of every session.** Tomorrow-you will thank
  you.
- **Save a version before you send the song to anyone** (a singer, a mix
  engineer, a label), with a note like *"sent to Sam for vocals"*. Then you
  always know exactly what they heard.
- **Tag the versions that matter**: the demo you sent, each mix pass, the
  master. **Milestones only** in History then shows just those.
- **Before you stop for the day, type what to try next.** It's waiting on the
  **Changes** tab when you come back.
- **Write notes you'll understand in six months.** Say what you changed and
  why: *"Chorus at 124, bass down 2 dB, it was muddy"*.
- **Use a branch for "what if" ideas** instead of making copies of the song.
- **Keep pressing ⌘S / Ctrl+S in Live** as you always have. Versions are on
  top of that, not instead of it.
- **Back up the whole project folder** (for example to an external drive) as
  you normally would. Your versions are inside it and go along.

---

## Problems and fixes

**First:** click **⋯** → **About and help…** → **Make a problem report**.
It's a short text saying which DAW Commit, computer and Live you have, and
the end of the engine's log (your user name, keys and email addresses are
taken out). If nothing below helps, click **Copy**, then **Report a problem
on GitHub**, and paste it there. Nothing is sent until you do.

### The plugin isn't in Live's list

1. In Live, open **Settings** (Mac: **Live** menu → **Settings…**;
   Windows: **Options** → **Settings…**).
2. Go to **Plug-Ins**.
3. Turn on **Use VST3 Plug-In System Folders**.
4. Click **Rescan**.

![Live's Settings, Plug-Ins page: Rescan Plug-Ins and Use VST3 Plug-In System Folders set to On](images/live-settings-plugins.png)

Still missing? Run the installer again, then quit and reopen Live.

Still missing on a Mac? macOS may have marked the plug-in as downloaded
from the internet, and Live then leaves it out. Open **Terminal** and run:

```
xattr -dr com.apple.quarantine "/Library/Audio/Plug-Ins/VST3/DAW Commit.vst3"
```

Then **Rescan** in Live again.

### Windows: the plugin window says it needs WebView2

DAW Commit's window is shown by Microsoft Edge WebView2 Runtime, a free part
of Windows that most PCs already have. If yours doesn't, the window says so.
Click **Get WebView2 from Microsoft**, download and install the "Evergreen"
runtime, then close the plugin window and open it again. Your sound isn't
affected while it's missing: the plugin passes audio through as normal.

### The plugin shows "Starting DAW Commit again…"

It's restarting its background helper. Wait a few seconds. If it stays, close
the plugin window and open it again.

### The top says "Open in Live"

That's information, not an error. It's a reminder that switching, going back
or merging closes and reopens your song for a moment. The plugin asks first,
and tells you which button to click when Live asks to save.

### Nothing shows up in Changes after I edited my song

Save in Live first (⌘S / Ctrl+S). The plugin only sees saved changes. It
updates within about 5 seconds, or click **⋯** → **Refresh**.

### Mac: it can't tell which song Live has open

Give Live permission to read window names: **System Settings** →
**Privacy & Security** → **Accessibility** → turn on **Ableton Live**.
Then quit and reopen Live.

### "Some plug-ins are disabled" in Live

That's about other plugins your song uses that aren't installed on this
computer, not about DAW Commit.

### Check the project: plugins, samples, which Live

Click **⋯** at the top right of the plugin, then **Project check**. It lists each song in the
project, the Live that saved it and the plugins it uses, and where your
samples are: in the project folder, elsewhere on your computer, or from Live
packs. Samples that are **missing** are listed first in red; in Live, use
**File → Manage Files** to find them. The check only reads; it changes
nothing.

![Project check: 1 sample missing in red, then the set, its plugins, and where the samples are](images/project-check.png)

### "needs R3V … or later"

The project's `.r3v.yaml` rules file was written for a newer R3V than this
DAW Commit understands. Update DAW Commit.

### Where are my versions kept?

In a hidden folder called **.r3v** inside your project folder. Back up or move
the whole project folder as usual and your versions go with it (your tags,
notes and tasks too). Don't delete
the `.r3v` folder: that deletes all your versions.

---

## Privacy: what it sends where

Your versions stay on your computer. DAW Commit has no account and no
analytics, and sends nothing to the people who make it. It only goes
online for things you turn on:

- **Notion**, if you connect it: the song's tasks, version titles and
  summaries, and the song's status if you ask. Never your sets or audio.
- **Actions** you add under Export… → Advanced: only to the addresses you
  give.
- **Tell me when a new version is out** (⋯ → About and help…): asks GitHub
  once a day, and says nothing about you or your songs. Off unless you
  tick it.

The details are in [What DAW Commit sends where](privacy.md).

---

## Remove DAW Commit

Removing the plugin doesn't delete your versions: they stay in each project's
`.r3v` folder.

- **Mac:** quit Live, open Finder, choose **Go** → **Go to Folder…**, type
  `/Library/Audio/Plug-Ins/VST3`, and move **DAW Commit.vst3** to the
  Trash.
- **Windows:** quit Live, open **Settings** → **Apps** → **Installed apps**,
  find **DAW Commit**, and click **Uninstall**.

---

*DAW Commit is an independent project and isn't made by or affiliated
with Ableton.*
