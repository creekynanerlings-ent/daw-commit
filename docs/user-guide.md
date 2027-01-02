# DAW Commit: User Guide

DAW Commit is a plugin for Ableton Live that keeps **versions** of your
song. A version is a saved snapshot of the whole song, with a short note
from you. You can go back to any version, listen, and come back to today.

You don't need to know anything about programming. If you can save a song
in Live, you can use DAW Commit.

![The DAW Commit plugin window open in Ableton Live, on the Tasks tab, with the tabs Tasks, Changes, Branches and History](images/live-plugin-window.png)

[Screenshot: the window with the tabs in their new order, Changes, Tasks, Branches, History]

This guide has four parts:

- **[Part 1: Start here](#part-1-start-here)**: install the plugin, then
  follow the tutorial. In about ten minutes you save a version, go back to
  it, and come back.
- **[Part 2: How to](#part-2-how-to)**: one section for each thing you'll
  want to do, simplest first.
- **[Part 3: Reference](#part-3-reference)**: words, buttons, settings,
  messages and limits, to look up.
- **[Part 4: How it works](#part-4-how-it-works)**: the ideas behind it,
  and good habits.

---

## Contents

**Part 1: Start here**

1. [What you need](#what-you-need)
2. [Install on a Mac](#install-on-a-mac)
3. [Install on Windows](#install-on-windows)
4. [Tutorial: your first version, and back again](#tutorial-your-first-version-and-back-again)
5. [Next: try an idea on a branch](#next-try-an-idea-on-a-branch)

**Part 2: How to**

6. [Save a version](#save-a-version)
7. [Throw away changes](#throw-away-changes)
8. [See a plug-in's settings in Changes](#see-a-plug-ins-settings-in-changes)
9. [Keep a to-do list for the song](#keep-a-to-do-list-for-the-song)
10. [Find an old version](#find-an-old-version)
11. [Go back to an old version, and come back](#go-back-to-an-old-version-and-come-back)
12. [Bring back one file](#bring-back-one-file)
13. [Bring back one track from an old version](#bring-back-one-track-from-an-old-version)
14. [Listen to a version](#listen-to-a-version)
15. [See when a track last changed](#see-when-a-track-last-changed)
16. [Find the version that broke it](#find-the-version-that-broke-it)
17. [Mark milestones, add tags and write notes](#mark-milestones-add-tags-and-write-notes)
18. [Make your own milestones and stages](#make-your-own-milestones-and-stages)
19. [Back up a version as a Live Set](#back-up-a-version-as-a-live-set)
20. [Take back one version (undo)](#take-back-one-version-undo)
21. [Try an idea on a branch](#try-an-idea-on-a-branch)
22. [Keep the idea (merge)](#keep-the-idea-merge)
23. [Answer Live when it closes your song](#answer-live-when-it-closes-your-song)
24. [Export your song's information](#export-your-songs-information)
25. [Connect Notion](#connect-notion)
26. [Use your own Notion template](#use-your-own-notion-template)
27. [Switch between dark and light](#switch-between-dark-and-light)
28. [Get help and report a problem](#get-help-and-report-a-problem)
29. [Remove DAW Commit](#remove-daw-commit)

**Part 3: Reference**

30. [Words](#words)
31. [The window](#the-window)
32. [Settings](#settings)
33. [Problems and messages](#problems-and-messages)
34. [Limits](#limits)
35. [Where things are kept](#where-things-are-kept)

**Part 4: How it works**

36. [Versions, in studio terms](#versions-in-studio-terms)
37. [Live's Save and a version](#lives-save-and-a-version)
38. [Why Live closes and reopens your song](#why-live-closes-and-reopens-your-song)
39. [Branches and merges](#branches-and-merges)
40. [Milestones and stages](#milestones-and-stages)
41. [Privacy: what it sends where](#privacy-what-it-sends-where)
42. [Good habits](#good-habits)

---

# Part 1: Start here

## What you need

- **Ableton Live 12** (Intro, Standard or Suite). Live 11 should also work.
  [CHECK: has DAW Commit been tried in Live 11?]
- A **Mac** with Apple Silicon (M1 or later) or an Intel chip, on macOS 11
  or later, or a **Windows 10 or 11** PC. The Mac installer is one file for
  both kinds of Mac.
- The installer file, from the
  [Releases page](https://github.com/creekynanerlings-ent/daw-commit/releases):
  - Mac: **DAW Commit 0.5.0.pkg**
  - Windows: **DAW Commit 0.5.0 Setup.exe**
- A song saved as a **Live project**: a folder with your `.als` file and a
  folder called **Ableton Project Info** inside it. Live makes this folder
  the first time you save a song, so if you've saved your song once, you
  have one.

## Install on a Mac

Before you start, **quit Ableton Live**.

1. Double-click `DAW Commit 0.5.0.pkg`.
2. If your Mac says the installer **"can't be opened"** or is from an
   **"unidentified developer"**: this is expected, because the installer
   isn't signed yet. To open it:
   1. Click **Done** (or **OK**) on the warning.
   2. Open **System Settings** → **Privacy & Security**.
   3. Scroll down. Next to the message about "DAW Commit", click
      **Open Anyway**, and confirm.
3. Click **Continue**, then **Install**. When your Mac asks for a password,
   type your normal Mac login password.
4. Click **Close**.

You should see *"The installation was successful."* There's nothing else
to install.

**You can now** [add it to a song](#tutorial-your-first-version-and-back-again).

## Install on Windows

Before you start, **close Ableton Live**.

1. Double-click `DAW Commit 0.5.0 Setup.exe`.
2. If Windows shows **"Windows protected your PC"**: click **More info**,
   then **Run anyway**. This appears because the installer isn't signed
   yet.
3. If Windows asks whether to allow changes, click **Yes**.
4. Click **Next**, then **Install**, then **Finish**.

**If the plugin window later says it needs WebView2**, see
[Windows: the plugin window says it needs WebView2](#windows-the-plugin-window-says-it-needs-webview2).

**You can now** [add it to a song](#tutorial-your-first-version-and-back-again).

## Tutorial: your first version, and back again

In about ten minutes you'll save two versions of a song, go back to the
first one, hear it, and come back. Use a song you don't mind trying things
on.

**Before you start:** install DAW Commit, and open your song in Live.

### Add the plugin to the song

You do this once for each song.

1. In Live's browser on the left, click **Plug-Ins**. Open the
   **Creeky Nanerlings Productions** folder.

   ![Live's browser: Plug-Ins on the left, then DAW Commit inside the Creeky Nanerlings Productions folder](images/live-browser-plugins.png)

   **If DAW Commit isn't there**, see
   [The plugin isn't in Live's list](#the-plugin-isnt-in-lives-list).

2. Drag **DAW Commit** onto the **Main** track (the master track, at the
   bottom of the track list). It doesn't change your sound: audio passes
   straight through.

   ![DAW Commit in the device area at the bottom of Live, with the Main track selected](images/live-on-main-track.png)

3. Click the **wrench icon** on the plugin, in the device area at the
   bottom of the screen. The plugin's window opens.

   Point at anything in the window to see what it does, in the line along
   its bottom.

   ![The wrench icon in the DAW Commit device's title bar](images/live-wrench.png)

4. The window finds the song Live has open and asks **"Turn on versions
   for"** your song's name, with its folder under it. Check it's the right
   song, and click **Turn on versions**.

   ![The plugin asks "Turn on versions for Night Bus?", with the song's folder under it, and the buttons Not this song… and Turn on versions](images/first-which-project.png)

   **If the song has versions already** (it was used with DAW Commit on
   another computer, or its folder was moved), the window asks **"Show the
   versions of"** your song's name instead. Click **Show versions**: they're
   all there, and nothing new is added to the folder.

   **If it shows the wrong song**, click **Not this song…**, then **Choose
   the song’s folder…**, and pick your song's project folder (the one with "Ableton
   Project Info" in it).

   **If it says the song isn't saved yet**, save it in Live (**⌘S** on a
   Mac, **Ctrl+S** on Windows), then click **Look again**.

   You should see the **Changes** tab, with one button: **Save first
   version**. Click it to keep the song as it is now.

   ![The Changes tab right after tracking starts, with Save first version](images/first-tracked.png)

### Save your first version

5. Click the **"What changed?"** box, type *First version*, and press
   **Enter**.

   You should see a message saying the version is saved, and the Changes
   list is empty.

6. Save your song in Live: press **⌘S** (Mac) or **Ctrl+S** (Windows). This
   lets the plugin find its project again next time.

### Change something, and save a second version

7. In Live, change something you'll hear: raise the tempo, mute a track, or
   turn a fader down.
8. Save in Live (**⌘S** or **Ctrl+S**). The plugin only sees what Live has
   saved.

   You should see your song's `.als` file in **Changes** within a few
   seconds. Click it: it says what you changed, for example
   *"Tempo 120 → 124 BPM"*.

9. Type *faster* in **"What changed?"** and press **Enter**.

### Go back, and come back

10. Click the **History** tab. You should see both versions, newest at the
    top, with **you are here** on *faster*.
11. Click *First version*, then click **Go to this version**, then
    **Continue**.
12. Live asks **"Save changes … before closing?"** Click the button the
    plugin highlights (here, **Save**). Live closes the song and opens it
    again a few seconds later.
13. Click the wrench icon to open the plugin window again. Press play in
    Live: you hear the old tempo.

    You should see an amber bar at the top: you're on an older version.

14. Click **Back to latest** in the amber bar, then **Continue**, and
    answer Live as before.

You're back on *faster*. That's the whole idea of DAW Commit: everything
else is a variation on it.

**You can now** save a version whenever the song sounds good, and go back
to any of them. Next, try something a little harder:
[try an idea on a branch](#next-try-an-idea-on-a-branch).

## Next: try an idea on a branch

A **branch** is a separate path for your song. Versions you save on a
branch don't touch your main song, which is called **main**. Try this on
your tutorial song, using what you learned above:

1. In the **Branches** tab, start a branch called *slower*. With the group
   *idea*, it's called *idea/slower*.
2. In Live, lower the tempo, save, and save a version on the branch.
3. Switch back to **main**, and listen: main still has the faster tempo.
4. Switch to *idea/slower* again. If you like it better, merge it into
   main.

If you get stuck, [Try an idea on a branch](#try-an-idea-on-a-branch) and
[Keep the idea (merge)](#keep-the-idea-merge) have every step.

---

# Part 2: How to

## Save a version

Save a version whenever you're happy with where the song is, and before
you try something risky.

**Before you start:** the plugin is on your song, and the song is
[tracked](#words).

1. Save in Live (**⌘S** or **Ctrl+S**).
2. Open the plugin window (wrench icon), and click the **Changes** tab.

   You should see, within a few seconds, what changed since your last
   version. Under each file's name, one line says what changed in it.
   Click a file to see everything, in Live's words, with the values
   before and after: for example *"Tempo 124 → 126 BPM"*, *"Bass (MIDI
   track): Volume 0 dB → −6 dB"*, *"Compressor: Threshold −12 → −18"* or
   *"Reverb added"*. A sample says how long it is and which tracks play
   it, and a text file (your lyrics, say) shows the lines you added and
   removed.

   ![Changes says Tempo 124 → 126 BPM first; under 1 file, Midnight Drive.als says the same](images/changes-detail.png)

   **If nothing shows up**, save in Live again, then wait 5 seconds or
   click **⋯** → **Refresh**.

3. Check the line under the note box. It says **Saving on main** (or the
   name of the branch you're on). To save on another branch, click
   **Switch…** first.
4. Type a short note in **"What changed?"**, like *new drum groove*.
   - To write more, click **+ Details, next task, milestone** under it,
     then use the **Details** box.
   - To remind yourself what to do next, type it in
     **What to try next?** (in the same fold): it's added to the song's
     [tasks](#keep-a-to-do-list-for-the-song).
5. Press **Enter**, or click **Save version**.

   ![A note typed in What changed?, with the Save version button highlighted](images/changes-note.png)

   You should see a message saying the version is saved. The version is now
   in **History**.

   ![Changes is empty again and a message says the version was saved](images/changes-committed.png)

Short, clear notes help you find old versions. *Louder chorus, new
hi-hats* is better than *stuff*.

**You can now** [find any version later](#find-an-old-version). Next, try
[marking the versions that matter](#mark-milestones-add-tags-and-write-notes).

## Throw away changes

Throw away changes when you don't want what you've done since your last
version.

**Before you start:** only the **last** discard can be undone, and only
until you save a version, switch, or change those files again.

1. In the **Changes** tab, point at a file (or press **Tab** to reach it).
2. Click **Discard** next to it.
3. If the file is your song's set and it's open in Live, Live closes and
   reopens it: see
   [Answer Live when it closes your song](#answer-live-when-it-closes-your-song).
   Here, click **Don't Save**.

   You should see a message saying the changes are discarded, with
   **Undo**.

**If you discarded by mistake**, click **Undo** in that message. Your
changes come back.

**You can now** tidy up before you save a version.

## See a plug-in's settings in Changes

Do this for the few settings of a plug-in you want to follow, like a
synth's filter cutoff or a reverb's mix. Live's own devices need nothing:
Changes shows their settings with values already.

A plug-in (VST or AU) keeps most of its settings sealed inside it, where
DAW Commit can't read them. Then Changes says *"Vital (VST3): changed
inside the plug-in"*. Live's **Configure** button lets you pick settings to
show in Live itself; Live then saves them in the song by name, and Changes
can show them with values, for example *"Vital (VST3): Filter Cutoff
42% → 61%"*. Configure doesn't change the sound.

**Before you start:** the plug-in is on a track in your song.

1. In Live, click the track's title, so its devices show at the bottom of
   the window.
2. On the plug-in's device, click the small triangle in its title bar to
   show its parameters, then click **Configure**. It lights up.
3. Open the plug-in's own window (the wrench icon on the device) and move
   each knob you want to follow a little.

   You should see a slider for each one appear in the device in Live.

4. Click **Configure** again to finish.
5. Save in Live (**⌘S** or **Ctrl+S**), and
   [save a version](#save-a-version).

**If a knob doesn't show up** in step 3, the plug-in doesn't let Live see
that setting: move another one, or follow it with automation instead.

[CHECK: the triangle's and Configure's names in Live 12's device title bar]

**You can now** see those settings change, with values, in **Changes**
and in **History**. The rest of the plug-in's settings are still saved
and come back with every version: only their names and values aren't
shown.

## Keep a to-do list for the song

Use **tasks** to remember what to try or fix, like *record the bridge
vocals*.

A song has one task list. It's the same on every branch and every version,
so switching or going back never hides a task. The number on the **Tasks**
tab is how many are left.

1. Click the **Tasks** tab.
2. Type the task in the box at the top, and press **Enter** (or click
   **Add**).
3. To say what kind of work it is, pick a **stage** from the box next to
   it: **Recording**, **Editing**, **Mixing**, **Mastering** or **Admin**
   (or [your own](#make-your-own-milestones-and-stages)).

   You should see the task in the list. Once a task has a stage, a row of
   stages shows above the list: click one to see only those tasks.

   ![The Tasks tab: the Add box, the stages Recording and Mixing, and the song's tasks with their stages](images/tasks-tab.png)

4. When it's done, click anywhere on the task to tick it off.

   You should see a message with **Undo**. Done tasks fold away under
   **Show N done**: untick one there to bring it back.

More things you can do:

- **Change the order:** drag a task by its ⠿, or click it and press
  **Alt+↑** or **Alt+↓**.
- **Rename** a task in place, or **Remove** it. Removed by mistake? Click
  **Undo** in the message.
- **See where it came from:** **from "…"** under a task names the version
  it was added on. Click it to open that version in History.

The **Tasks** tab shows how many tasks are left, so you see them when you
come back to the song. To have the plugin open on Tasks, drag the tab to
the front (see [The window](#the-window)).

**You can now** keep track of what's left. Next, try
[connecting Notion](#connect-notion) if you plan your songs there.

## Find an old version

Find a version when you remember what it sounded like, but not when you
saved it.

1. Click the **History** tab (the last tab). It lists every version,
   newest at the top.

   ![History: a list of versions with notes and dates, and a tree of colored lines on the left](images/history.png)

2. Type in the search box (**Search names, notes, tags…**). It looks in
   each version's note and details, notes, tags, ticked tasks and
   **In short** line, and in the names of tracks, devices and samples.
   *bass* finds every version where you wrote about the bass, changed its
   level, or had a track called Bass.
3. To narrow it down, click **Filter**, then pick **Past week**,
   **Past month** or **Pick dates…**, or click **★ Starred** or
   **Milestones only**.

   ![The search box with "bass" typed in and a starred version in the list](images/history-find.png)

4. Click a version to see what it changed.

   You should see **In short**, a one-line summary like *"Tempo 120 → 128
   BPM, Bass down 6 dB"*, and the full list under **What it changed**.

   ![A version clicked in History: In short, and Go to this version highlighted, with ⋯ beside it for Back up and Undo](images/history-version.png)

**If the search box says "Still summarizing … versions: more may match"**,
wait: on a long history the plugin works out each version's summary in the
background the first time, and more results appear as it goes.

Two more ways to find versions:

- **Star** a version you like (the ☆ on the right of its row).
  **★ Starred** then shows only those.
- **History of this file**, next to any file, lists every version that
  added, changed, moved or deleted that file.

  ![History of this file, open under Bounces/Mix v2.aif: the version that added it, and when](images/history-file.png)

To keep a version out of the list, click it, then **Hide**. Nothing is
deleted: **Show hidden** brings hidden ones back, and **Show in history**
puts one back for good.

The colored lines on the left are your branches: see
[The window](#the-window).

**You can now** [go back to the version you found](#go-back-to-an-old-version-and-come-back),
or [bring back one file from it](#bring-back-one-file).

## Go back to an old version, and come back

Go back to hear the song as it was, or to start again from there.

**Before you start:** save in Live. Changes you hadn't saved as a version
aren't lost: they're put aside (**parked**) and come back when you return.

1. In **History**, click the version.
2. Click **Go to this version**, then **Continue**.
3. Answer Live: click **Save**. See
   [Answer Live when it closes your song](#answer-live-when-it-closes-your-song).
4. Click the wrench icon to open the plugin window again.

   You should see an amber bar at the top: **Listening to** and the
   version's name.

   ![The amber bar: Listening to "First version", with Back to latest and ⋯](images/history-older-version.png)

While you're on an older version, saving a version, bringing a branch in,
switching branches and undo wait. The amber bar gives you three ways on:

- **Back to latest**: back to the newest version. (**Go to latest** on the
  newest version in History does the same.)
- **⋯** → **Keep this one…**: you liked it better back then. It saves this
  old version, with anything you changed since, as a new version on top.
  The versions in between stay in History. Your song stays open in Live.
- **⋯** → **Start a branch from here…**: type a name, then click **Start
  branch**. The new branch starts at this version, where you can save.

**If you had unsaved changes when you went back**, they're under **Parked
changes** in the **Changes** tab. **Bring here** brings them to where you
are now. **Discard** throws them away, with **Undo** in the message.

![Parked changes in the Changes tab: On main, 1 file, with Bring here and Discard](images/parked-changes.png)

**You can now** listen to any version and come back safely. Next, try
[taking back one version](#take-back-one-version-undo) instead of going
back to all of it.

## Bring back one file

Bring back one file, like a lost take or a sample you liked better, without
going back to the whole version.

1. In **History**, click the version that has the file as you want it.
2. Click **Restore this file** next to the file.

   ![A version clicked in History: In short: 1 new sample, Bass down 14 dB, and Restore this file next to Midnight Drive.als](images/history-restore.png)

   You should see a message saying the file is back. The rest of the song
   stays as it is now. A file you deleted since comes back too.

**If you restored the wrong file**, click **Undo** in the message.

**If the file is a Live Set that's open in Live**, Live closes and reopens
it: see [Answer Live when it closes your song](#answer-live-when-it-closes-your-song).

**You can now** mix and match: today's song with yesterday's take.

## Bring back one track from an old version

Bring back one track as it was in an old version, like the drums from the
day the drop finally hit, and keep everything else in the song as it is
now. A group track brings the tracks in it.

Before you start, save in Live (**⌘S** or **Ctrl+S**).

1. In **History**, click the version that has the track as you want it.
2. Under **What it changed**, click **Tracks** next to your song's set.
   The set's tracks as they were then are listed. **not in your song now**
   marks a track you've deleted since.

   ![A version's tracks, with Bring back… open on Bass: Bring back, Keep both and Cancel](images/history-bring-back.png)

3. Click **Bring back…** next to the track.
4. Click **Bring back** to put the track in place of today's, or
   **Keep both** to add it as a copy, like *Drums (from drop finally
   hits)*, next to today's.

   You should see a message saying the track is back. The other tracks, the
   tempo and the rest of the song stay as they are now. Samples the track
   plays that you've deleted since come back too.

5. Listen, then [save a version](#save-a-version) if you want to keep it.

**If it's the wrong track**, click **Undo** in the message: the song goes
back to how it was before.

**If the set is open in Live**, Live closes and reopens it: see
[Answer Live when it closes your song](#answer-live-when-it-closes-your-song).

**If it says the track couldn't be brought back cleanly**, nothing was
changed. Use [Back up a version as a Live Set](#back-up-a-version-as-a-live-set)
instead, and drag the track from that set in Live's browser.

**You can now** take the best part of any version without giving up
today's work.

## Listen to a version

Play a bounce or any audio file as it was in a version, right in the
plugin window, without opening it in Live. With two open, compare them at
the same point.

Before you start, save your bounce or export inside the song's project
folder (for example in a *Bounces* folder), and save a version, so it's
kept with that version.

1. In **History**, click the version.
2. Under **What it changed**, click **▶ Listen** next to the audio file.

   You should see the player, with **▶** (play), the position and the
   waveform.

   ![The player in History: Ready to play: Mix v2.aif, with ▶ (play), the waveform and the time](images/history-listen.png)

3. To compare, click another version and click **▶ Listen** next to its
   file. The first is now **A** and the second **B**. Click **A** or **B**
   to switch: the other one plays from the same point.
4. Click **×** to close the player.

- The player plays in the window only, not through Live.
- WAV, AIFF and MP3 play everywhere. FLAC and OGG may not play on an older
  Mac.

**If it says "Can't play this file here"**, open it in Live instead, or
[back up the version](#back-up-a-version-as-a-live-set) and play it from
there.

**If it says the file is too big to play here**, the file is over 400 MB:
open it in Live instead.

**You can now** hear what changed between two versions in seconds.

## See when a track last changed

Find the version where a track got the way it is, like when the bass
started to sound muddy, and who saved it.

1. In **History**, click a version (the latest, to start from today).
2. Under **What it changed**, click **Tracks** next to your song's set.

   Each track says how many versions before this one it last changed, like
   **changed 3 versions before**. **changed here** means this version
   changed it. Hover over it to see when, and who saved it.

   ![A version's tracks, each with "changed here" or "changed 3 versions before", and Bring back…](images/history-tracks.png)

3. Click **changed … versions before** to open that version and see what it
   changed.

- It follows the versions that led to the one you picked, as **This
  branch** does in History. A track changed on another branch shows the
  version that merged it.
- Moving a track into a group, changing its sends, or adding a scene
  doesn't count as changing it.

**You can now** go straight to the version that changed a part, and
[bring the track back](#bring-back-one-track-from-an-old-version) from
before it if you like.

## Find the version that broke it

Something sounds wrong now that sounded right before, like a click, a
muddy mix or a part that's gone, and you don't know which version did it.
DAW Commit goes to versions in between and asks you about each one, halving
what's left each time. Ten versions take about four checks.

Before you start, save any changes as a version, or park them. Each check
goes to a version, so if the song is open in Live, Live closes and reopens
it, as when you go to a version.

1. Click **⋯**, then **Find when it broke…**.
2. Under **Where it sounded right**, pick a version where it was fine.
   **Where it's wrong** starts as the latest: leave it, or pick another.
3. Click **Start**.

   While Live closes and reopens the song, you see "Opening *a version* in
   Live…". Then you should see "*A version*: is it fine here?" at the top
   of the window. Play the song in Live, then answer.

   ![The Find when it broke bar: "Bass line in the chorus": is it fine here? with It's fine here, It's wrong here, Can't tell (skip) and Stop](images/history-broke.png)

4. Play the song in Live (or [listen to its bounce](#listen-to-a-version)),
   then click **It's fine here** or **It's wrong here**. If you can't tell
   on this one, click **Can't tell (skip)**.
5. Repeat until you see **It broke in** a version.
6. Click **See what it changed** to look at that version in History, or
   **Back to latest** to go back to your song as it is.

**If the plugin window is gone after a check**, that version was saved
before DAW Commit was on a track, so the plugin isn't in it. Add DAW
Commit to any track (**Plug-Ins** › **Creeky Nanerlings Productions**),
open it, and choose your song if it asks: it carries on with the same
question. DAW Commit warns you before a step that does this.

**If you want to stop part-way**, click **Stop**. You're back on the
latest version, and nothing is changed.

**If it says it broke in a version or one you skipped**, any of them could
be the one: look at what each changed.

**You can now** go to the version that broke it, see what it changed, and
[bring back the track](#bring-back-one-track-from-an-old-version) from the
version before.

## Mark milestones, add tags and write notes

Mark the versions that matter, like the demo you sent out or the master, so
you can find them in a long history. There are two kinds of label:

- A **milestone** (⚑) is a step in the song's life: **Demo**,
  **Arrangement locked**, **Mix**, **Sent to label**, **Master** or
  **Released**, or [your own](#make-your-own-milestones-and-stages). Each has
  its own colour, shows as a flag in History, and every song shares the
  list.
- A **tag** is any word you like, to find a version by, like *mix v3* or
  *for Sam*. Tags are grey and belong to the song.

Milestones, tags, notes and tasks can be changed any time. Changing them
doesn't change any version.

### Mark a milestone

When you save a version, you can pick a milestone under the note box at the
same time: click it (it lights up), then click **Save version**.

To mark a version you've already saved:

1. In **History**, click the version.
2. Click **+ Milestone**, then click one of the milestones offered.

   ![A version's labels: the ⚑ Demo milestone and a grey "rough mix" tag, with + Milestone open showing Arrangement locked, Mix, Sent to label, Master and Released](images/tags-version.png)

   You should see the milestone, with its ⚑ and colour, next to the version
   in the list. The top of the window shows the latest milestone on the way
   to where you are, like **⚑ Mix · 3 days ago**.

- To take a milestone off, click the **×** on it.
- To add, rename or colour milestones, use ⋯ → **Milestones…** (see
  [Make your own milestones and stages](#make-your-own-milestones-and-stages)).

To see only the versions with a milestone, click **Filter**, then
**Milestones only** above the list. Click it again to see every version.

![Milestones only: only the versions marked Mix, Arrangement locked and Demo](images/history-milestones.png)

### Add a tag

1. In **History**, click the version.
2. Click **+ Tag**, type a word, like *mix v3*, and click **Tag**. Tags
   you've used before in this song are offered under the box: click one to
   use it again.

   You should see the tag, in grey, next to the version in the list.

- To take a tag off, click the **×** on it.
- To rename a tag on this version only, click its name.
- A version can have several tags, and a tag can go on several versions.
- To find the versions with a tag, type it in History's search box.

### Write a note

1. In **History**, click the version.
2. Under **What it changed**, click **Add a note** (or **Edit note**).
3. Write anything, as long as you like, and click **Save note**.

Below the note, **Tasks ticked off in this version** lists the tasks you
ticked while on that version. A ✓ with a number next to the version in the
list says how many.

![A version's note, "Chop works in the second verse. Kick is tamed.", and Tasks ticked off in this version: Tame the kick around 60 Hz](images/notes-version.png)

**You can now** find the versions that matter in seconds. Next, try
[making the milestones your own](#make-your-own-milestones-and-stages).

## Make your own milestones and stages

Change the milestones offered in **+ Tag**, and the stages offered for
tasks, to fit how you work. Every song on this computer shares the lists.

1. Click **⋯** at the top right, then **Milestones…** or **Stages…**.
2. Change the list:
   - **Add one:** type it at the top, like *Vocals done* or
     *Sound design*, and click **Add**.
   - **Rename one:** click its name, type the new name, and click
     **Rename**. It's renamed everywhere it's used, in every song.
   - **Change the order:** drag one by its ⠿, or click its name and press
     **Alt+↑** or **Alt+↓**.
   - **Remove one:** click **Remove**. Versions and tasks that have it keep
     it; it's no longer offered.
   - **Go back to the lists it came with:** click **Reset to the usual six**
     (or five).

   ![The Milestones list: each milestone with its colour, and Remove; Add at the top, Reset at the bottom](images/milestones-list.png)

3. To change a colour, click its colour dot. Turn the colour wheel, move
   **Lightness**, type a colour code like *#ff8a3d*, or click a quick
   colour. Then click **Done**.

   You should see how it looks in the dark and the light window. The plugin
   keeps the text readable in both.

   ![Changing a stage's colour: the colour wheel, Lightness, the colour code and quick colours, and how it looks in each window](images/stage-colour.png)

**If you renamed or removed one by mistake**, click **Undo** in the
message.

**If the song is linked to Notion**, a stage can't have a comma in its name
(like *Vocals, comp*): see [Limits](#limits).

With [Notion](#connect-notion) and **milestones move the card** on, click
**Advanced: where each milestone moves the song's Notion card** under the
list. Each milestone then says where it moves the song's card: **As the
template says**, **Doesn't move the card**, or a Status like **Mixing**.

**You can now** tag and sort with your own words.

## Back up a version as a Live Set

Back up a version as a normal Live Set, to send to someone, play live, or
keep.

**Before you start:** decide which kind of backup you need:

- **Just save the set**: one `.als` of that version, using your project's
  samples. It's small, and goes in your project's **vc-backups** folder,
  named like *Song (main, 3f9c2a1b44, 2026-12-21).als*.
- **Save and collect all**: a whole project of its own with every sample
  copied in, like Live's **File → Collect All and Save**. You can move it,
  share it, or open it on another computer. It goes in a new folder next to
  your project, like *Song (2026-12-21, 3f9c2a1b) Project*.

1. In **History**, click the version, then its **⋯** → **Back up this version…**. (Or,
   in **Branches**, click a branch's **⋯** → **Back up…** for its newest
   version.)

   ![The Back up dialog: Just save the set, or Save and collect all, and Open it in Live afterwards](images/backup-dialog.png)

2. Pick **Just save the set** or **Save and collect all**.

   **Save and collect all** says how much it copies first, for example
   *"Copies 94 samples · about 3.7 GB"*. In a folder that Google Drive,
   Dropbox or iCloud syncs, all of that is uploaded too.

3. To open the backup straight away, tick **Open it in Live afterwards**.
   Live closes the song you have open to do that: if it asks to save,
   choose **Save**.
4. Click **Back up**.

   You should see, for **Save and collect all**, a bar above the tabs
   showing how far it is. You can keep working, or close the plugin window:
   the bar is back when you open it again.

**If you want to stop a big copy**, click **Stop**. This can't be undone:
it removes the half-made copy, and you start again from step 1.

Your song and its versions don't change, and backups never show up as
changes.

**You can now** hand anyone a version they can open in Live.

## Take back one version (undo)

Take back what one version changed, and keep everything you did after it.
Say you turned the bass down on Tuesday, added a vocal chop on Wednesday,
and now want the bass back up but keep the chop.

**Before you start:** be on the latest version. Changes you hadn't saved as
a version are kept.

1. In **History**, click the version to take back.
2. Click its **⋯** (next to **Go to this version**) → **Undo this version**.

   You should see what goes back.

   ![Undo Bass a bit quieter: it takes back what that version changed in 2 files, with Undo it](images/undo-dialog.png)

3. If a later version changed the same setting again, choose for each one:
   - **Keep current**: leave it as it is now.
   - **Take back**: put it back to how it was before that version.
4. Click **Undo it**, then answer Live: click **Save**. See
   [Answer Live when it closes your song](#answer-live-when-it-closes-your-song).

   You should see a new version in History that takes back what that
   version changed (in a song, only the settings it changed).

Nothing is deleted: the old version is still in History. **If you change
your mind**, undo the undo the same way.

**Go to this version** is different: it turns your *whole* song back into
an old version. **Undo this version** takes back what *one* version changed.

**You can now** fix one mistake without losing later work.

## Try an idea on a branch

Try a wild idea, like a faster chorus, a stripped-back remix or a different
drop, without touching your main song.

![The Branches tab: faster chorus with Switch and Bring into main highlighted, and main marked current](images/branches.png)

### Start a branch

1. Click the **Branches** tab.
2. In the **Group** box, type what the branch is for. It starts as *idea*
   (or the group your last branch had), for something to try, like a
   different drop or a new bass. Other
   groups could be *mix*, *vocals* or *edit* (for a radio edit or a club
   mix). The groups your branches already use are suggested as you type.
   Leave it empty for no group.
3. Type a name, like *faster chorus*, in the **Name** box, and click
   **Start branch**.

   ![The Group box with idea, "stripped-back verse" typed beside it, Start branch, and "It will be called “idea/stripped-back verse”" under it](images/branches-start.png)

   [Screenshot: the Group box, a "/", and the Name box]

   The group goes in front of the name, with a "/": *idea/faster chorus*,
   *mix/warmer*, *vocals/take 2*. Under the boxes, "It will be called…"
   shows the whole name.

   You should see the name at the top of the plugin change to
   *on idea/faster chorus*. The branch starts from the version you're on,
   and takes any unsaved changes with it.

3. Keep working in Live as usual, and save versions. They go on the
   branch.

Each branch shows its latest version. **See its versions** next to it opens
**History** at that version.

The Branches tab shows main and branches without a group first, then a
heading for each group (**Ideas**, your milestones' names, **Edits**, then
any others), with how many branches it has. Click a heading to fold it away
or open it again. The **+** at the end of a group's heading starts another
branch in that group: it fills in the Group box, and you type the name.

- Neither box can have a "/" in it: the plugin says "Use the two boxes:
  no “/” in either". A group you type shows under a heading of its own
  (**vocals**).
- A name can't use `\ : * ? " < > |`, have an empty part (`a//b`), or be
  longer than 100 characters.
- As in Git, a branch can't be named like a group that's in use: with a
  branch called *idea*, there can't be an *idea/…* branch, and the other
  way round. The plugin says so under the box before you start it: pick
  another group, or another name.
- If you also share the song through R3V's own team sharing, give a branch
  you share there a name without a "/": R3V's sharing doesn't take one.

### Switch between branches

1. In the **Branches** tab, click **Switch** next to the branch you want,
   then **Continue**.
2. Answer Live: click **Save**. See
   [Answer Live when it closes your song](#answer-live-when-it-closes-your-song).

   You should see the song open again in Live, now as it is on that
   branch.

If you had changes you hadn't saved as a version, they're **parked** on the
branch you left, and come back when you switch back to it. You'll see them
under **Parked changes** in the **Changes** tab.

**If the idea doesn't work**, switch back to main and leave it. To take a
branch off the list, use its **⋯** → **Put it away**: its versions are
kept.

**You can now** try anything. Next: [keep the idea](#keep-the-idea-merge).

## Keep the idea (merge)

Merge a branch to bring its changes into your main song.

**Before you start:** switch to the branch you want to bring the idea
**into** (usually **main**), and be on its latest version.

1. In the **Branches** tab, click **Bring into main** next to your idea's
   branch.

   **If there's no Bring into main button**, that branch has nothing new.
   It's still under the branch's **⋯**.

2. You should see which versions come in. Click **Bring in**.

   Changes from both branches are combined, even on the same track: one
   branch can change a track's volume while the other changes an effect on
   it. Changes you hadn't saved as a version are combined too.

3. **If both branches changed the same setting** to different values, you
   choose. Each setting gets one row, grouped by track, with a button for
   each branch showing its value. Click the value you want.

   ![Bring faster chorus into main: Tempo is 126 BPM on main and 128 BPM on faster chorus, and the Bass track's Mixer Volume is -14.0 dB on main and -6.0 dB on faster chorus](images/merge-dialog.png)

   - To pick one branch for every setting at once, use
     **Take everything from** at the top.
   - If one branch **deleted** a track the other changed, you choose for
     the whole track, and a third button, **Keep both**, keeps both
     versions of the track side by side, so you can choose by ear.

4. Answer Live: click **Save**. See
   [Answer Live when it closes your song](#answer-live-when-it-closes-your-song).

   You should see the merged song open in Live, saved as a new version. In
   History, the branch's line joins back into main.

   ![History after the merge: the pink faster chorus line joins back into main at the merge version](images/merge-history.png)

A plugin keeps all its settings in one block, so two different changes to
the *same* plugin count as one setting changed on both branches.

**You can now** keep the best of every idea.

## Answer Live when it closes your song

**Go to this version**, **Undo this version**, **Switch**, **Bring in**,
**Discard** and bringing back parked changes rewrite your song's files.
While your song is open, Live closes it for a moment and opens it again.
[Why?](#why-live-closes-and-reopens-your-song)

1. Click the button, then **Continue**.

   ![Switching to faster chorus: Live closes Midnight Drive for a moment. Live's Save button is marked choose this; Continue is highlighted](images/handoff-ask.png)

2. Live asks **"Save changes to … before closing?"** Click the button the
   plugin highlights:
   - **Save** for Merge, Undo this version, Switch, Go to this version and
     bringing back parked changes. What you changed since your last save is
     kept: combined, or set aside until you come back.
   - **Don't Save** for Discard. You're throwing those changes away anyway.

   ![The blue bar while waiting for Live: When Live asks to save Midnight Drive, choose Save](images/handoff-bar.png)

   Live often asks even when you didn't change anything. Click the same
   button.

3. Wait. Live opens the song again a few seconds later, with the change
   done. Playback stops while this happens.
4. Click the wrench icon. The plugin window doesn't reopen by itself.

   You should see how it went in the plugin window.

**If the window warns "This window closes with the song"**, the
version or branch you're going to was saved before DAW Commit was on a
track. After Live reopens the song, add DAW Commit to any track
(**Plug-Ins** › **Creeky Nanerlings Productions**) and open it to carry
on.

**If Live says it can't save the song and offers Save As…**, the song was
last saved by an older Live. DAW Commit warns you about this before you
click **Continue**. If you haven't changed anything since the song opened,
click **Don't Save** in Live's first question. Otherwise click **Cancel**,
save the song in Live under the same name in the same folder (**File** ›
**Save Live Set As…**, then **Replace**), and try again.

**If you clicked Cancel in Live**, nothing changes: the song stays open,
and the plugin's blue bar goes away within a second or two. If it stays,
click **Stop** in it.

**If your song is in Google Drive, Dropbox or iCloud**, Live can take a few
seconds to save. DAW Commit waits for it before changing anything.

## Export your song's information

Export your song's versions, tags, notes, summaries and tasks to use in a
spreadsheet, a notes app or your own scripts.

1. Click **⋯** at the top right, then **Export…**.
2. Pick what to export:
   - **Versions** or **Tasks**: a table for a spreadsheet (Excel, Numbers,
     Google Sheets, Airtable).
   - **Everything as notes**: for Obsidian or any notes app.
   - **Everything as data**: for scripts and apps.

   You should see a new file in your **Downloads** folder. Each export is
   a new file, so older ones are kept. Nothing is sent anywhere.

### Tell another app when something happens

Under **Advanced** in the same window, DAW Commit can tell another app
whenever you save a version, tag a milestone, or add or tick off a task.

1. Pick the events.
2. Paste a web address (from Zapier, Make, Discord and so on), or choose a
   script of your own.
3. Click **Add**, then **Try it** to send a test.

   You should see the test arrive in the other app. **What happened
   lately** shows if anything went wrong.

These are kept on your computer, not in the song, so sharing a song never
shares them. What's in each file and event is in
[Your song's information](data-format.md).

## Connect Notion

Connect Notion to keep the song's tasks in step with your Notion
workspace. You don't need Notion for anything else. Nothing is sent to
Notion until you connect.

**Before you start:** have a Notion account, and know which workspace you
want to use.

1. Click **⋯** at the top right, then **Notion…**, then
   **Connect with Notion**.

   You should see Notion's sign-in open in your browser.

2. Choose the workspace, and click **Allow**. When the page says DAW
   Commit is connected, close the browser tab.
3. DAW Commit looks for **Music Projects** in that workspace. If it isn't
   there, click **Make Music Projects in Notion**. It makes a page with
   three databases: *Music Projects & Releases*, *Studio Tasks* and
   *Assets & Tools*. ([What's in it](notion-template.md).)
4. Link the song:
   - It suggests the song page with your project's name in capitals, like
     *MIDNIGHT DRIVE*. Click **Link to MIDNIGHT DRIVE**.
   - No page yet? Click **Create MIDNIGHT DRIVE…**. It asks before making
     one (Status *Idea*).

   You should see **Linked to Notion** at the top of the plugin.

Once linked:

- The song's **Studio Tasks** show up as its tasks. A task you add in the
  plugin is added in Notion (*Not started*). Ticking one off sets it to
  *Done*; unticking puts it back.
- A task you add or change in Notion comes back the next time the song is
  opened, or when you click **Sync now** at the top of the Tasks tab. If
  you changed the same task in both, Notion's wins.
- Each version you save adds a comment to the song's page, like *drop
  finally hits: Bass down 6 dB*. You can turn that off.
- If you turn it on, milestone tags move the song's card: **Mix** to
  *Mixing*, **Master** to *Mastering*, **Released** to *Released*.
- Offline? Changes wait, and go when you're back online.

**If the label at the top says "Notion: needs a look"**, click it: the
Notion window says what's wrong.

**To disconnect**, open **Notion…**, and under **Advanced** click
**Disconnect Notion**. This takes DAW Commit's key back from Notion. To
connect again, start from step 1.

What goes to Notion is in [Privacy](#privacy-what-it-sends-where).

**You can now** plan in Notion and work in Live.

## Use your own Notion template

Use your own Notion layout instead of Music Projects.

1. Open **⋯** → **Notion…**, then **Advanced** → **Make your own template**.
2. Click **Start from Music Projects**.
3. Change the database and property names to yours. To see a database's
   properties, type its name next to **Show**.
4. Save it with a new name, and pick it under **Template**.

You can share a template as a file with anyone: it holds names only,
nothing from your workspace.

**If you can't use the sign-in**, paste a *personal access token* from
Notion's developer settings under **Advanced** instead. With a token, make
or duplicate Music Projects yourself first: DAW Commit only makes it after
**Connect with Notion**.

## Switch between dark and light

1. Click **⋯** at the top right.
2. Under **Window**, click **Dark**, **Light**, or **Match my computer**
   (light or dark with your Mac's or PC's own setting).

   You should see the window change straight away. It's kept for every song
   on this computer.

![The ⋯ menu: Change song, Song check, Find when it broke, Export and Refresh; Milestones, Stages and Notion; Dark, Light, Match my computer and Reset tab order; About and help](images/more-menu.png)

![The Tasks tab in the light window](images/appearance-light.png)

## Get help and report a problem

1. Look up the message or problem in
   [Problems and messages](#problems-and-messages).
2. Still stuck? Click **⋯** → **About and help…**, then
   **Make a problem report**.

   You should see a short text: which DAW Commit, computer and Live you
   have, whether Notion is connected, and the end of the plugin's log. Your
   user name, keys and email addresses are taken out.

   ![About and help: the version, User guide, the new-version check, and a problem report with Copy](images/about-help.png)

3. Read it, then click **Copy**.
4. Click **Report a problem on GitHub**, and paste the report into the
   form, with what you did and what happened.

Nothing is sent until you post it. GitHub issues are public, so don't paste
keys, passwords or private song details.

**To hear about new versions**, tick **Tell me when a new version is out**
in the same window. A note then shows above the tabs when one is out.

## Remove DAW Commit

Removing the plugin doesn't delete your versions: they stay in each
project's `.r3v` folder.

- **Mac:** quit Live. In Finder, choose **Go** → **Go to Folder…**, type
  `/Library/Audio/Plug-Ins/VST3`, and move **DAW Commit.vst3** to the
  Trash.
- **Windows:** quit Live. Open **Settings** → **Apps** →
  **Installed apps**, find **DAW Commit**, and click **Uninstall**.

To use it again, [install it](#what-you-need): your versions are still
there.

---

# Part 3: Reference

## Words

| Word | What it means |
|---|---|
| **Version** | A snapshot of your whole song (the set, samples and all) at one moment, with your note. The command line calls saving one a **commit**. |
| **Note** | The short description you type for a version, like *new drum groove*. A version can also have a longer note, added in History. |
| **Tracked** | A song DAW Commit keeps versions of, after **Turn on versions**. |
| **Changes** | What you've changed and saved in Live since your last version. |
| **History** | The list of every version, newest at the top. |
| **You are here** | The version your song is on right now. |
| **Star** | A mark on a version you like, to find it again. |
| **Hide** | Leave a version out of History. Nothing is deleted. |
| **Milestone** | A step in a song's life marked on a version (⚑), like **Demo**, **Mix** or **Master**, from a list every song shares. |
| **Tag** | Any word on a version, like *mix v3*, to find it again. Each song has its own. |
| **Task** | Something to try or fix in the song. A song has one task list, the same on every branch and version. |
| **Stage** | What kind of work a task is: Recording, Editing, Mixing, Mastering or Admin. |
| **main** | Your main song: the everyday path your versions go on. |
| **Branch** | A separate path for trying an idea. Versions saved there don't touch main. |
| **Group (of a branch)** | What a branch is for, written in front of its name with a "/": *idea/…*, *mix/…*, *vocals/…*. Branches with the same group are listed together. |
| **Switch** | Move your song to another branch. |
| **Merge** | Bring the changes from one branch into another, usually into main. |
| **Both changed the same setting** | During a merge, both branches set the same knob or fader to different values, so you pick one. |
| **Parked** | Changes you hadn't saved as a version, put aside when you went somewhere else. They come back when you return. |
| **Discard** | Throw away changes you don't want. |
| **Go to this version** | Turn your whole song back into an older version. You can come back. |
| **Undo this version** | Take back what one version changed, and keep everything after it. |
| **Restore this file** | Bring back one file as it was in an older version. The rest of the song stays. |
| **Back up** | Save a version as a separate Live Set you can open any time. |
| **Engine** | The part of DAW Commit that runs in the background on your computer and does the work for the plugin window. |
| **R3V** | The version-control tool DAW Commit is built on. Its files are the `.r3v` folder and `.r3v.yaml`. |

## The window

**The help line** along the bottom of the window says what a button, box
or line does when you point at it, or reach it with **Tab**, like Live's
Info View. The window itself keeps to a few words; the rest is there.
Some warnings have a **How?** link, which opens this guide at the right
section.

**Tabs**, left to right at first:

- **Changes**: what changed since your last version, and the box to save
  one. **Saving on …** · **Switch…** above the note box opens Branches.
- **Tasks**: the song's to-do list. The number is how many are left.
- **Branches**: start, switch and merge branches. **See its versions**
  opens History at a branch's latest version.
- **History**: every version. The colored lines on the left show your
  branches: each branch has its own color (main is purple), a line splits
  off where a branch started and joins where it was merged. **This
  branch** shows only the versions that led to where you are; **All
  branches** shows them all.

Each tab keeps its place (filter, search, open version, scroll) when you
leave it and come back.

The plugin opens on the first tab. To put the tabs in your own order, drag
a tab left or right, or press **Alt+←** or **Alt+→** on it. The order is
kept for every song on this computer. ⋯ → **Reset tab order** puts it back
to Changes, Tasks, Branches, History.

**The ⋯ menu** at the top right:

- **Change song…**: show another song in this plugin. It looks for the
  song Live has open first, as in
  [step 4 of the tutorial](#add-the-plugin-to-the-song); **Not this song…**
  lets you choose its folder.
- **Song check**: the songs in the project, the Live that saved them,
  their plugins, and where the samples are. See
  [Check the project](#check-the-project-plugins-samples-which-live).
- **Find when it broke…** (with three or more versions): see
  [Find the version that broke it](#find-the-version-that-broke-it).
- **Export…**: see [Export your song's information](#export-your-songs-information).
- **Notion…**: see [Connect Notion](#connect-notion).
- **Milestones…** and **Stages…**: see
  [Make your own milestones and stages](#make-your-own-milestones-and-stages).
- **Refresh**: read the project again.
- **About and help…**: the version, the user guide, the new-version check
  and the problem report.
- **Window**: **Dark**, **Light** or **Match my computer**, and
  **Reset tab order**.

**Labels and bars at the top:**

- **on main** (or a branch's name): the branch you're on.
- **⚑ Mix, 3 days ago** (for example): the latest milestone on the way to
  where you are.
- **Open in Live**: your song is open in Live, so switching, going back or
  merging closes and reopens it. This is information, not an error.
- **Linked to Notion** or **Notion: needs a look**: the song's Notion link.
- **The amber bar**: you're on an older version, with **Back to latest**,
  and **Keep this one…** and **Start a branch from here…** in its **⋯**.
- **The blue bar**: DAW Commit is waiting for Live to close or open your
  song, and says which button to click in Live.
- **A backup's progress bar**, with **Stop**.
- **DAW Commit … is out**: a new version, if you turned on the check.

**In Changes**, each file has a word next to it: **New** (a new file, like
a sample you recorded), **Changed** (usually your song's `.als`),
**Removed** (deleted), or **Moved** (moved or renamed). Each track inside a
song says **New**, **Changed** or **Removed** the same way. Next to each
changed song, *saved with Live 12.4.17* says which Live saved it last.

Under each file, one line says what changed: for a song, the biggest
changes first (*"Tempo 120 → 124 BPM, Drums: Compressor tweaked"*); for a
sample, its length, sound and size, each with what it was before; for a
text file, how many lines were added and removed; for any other file, its
size before and after. Click the file for the details. What they say
about samples inside a song:

- *"Kick.wav was edited"*: the sample file itself changed, so the clip
  sounds different.
- *"sample swapped, Kick.wav → Kick 2.wav"*: the clip plays another
  sample.
- *"Kick.wav moved, Desktop → Samples/Imported (same sound)"*: Live finds
  the same sample in another folder (for example after **Collect All and
  Save**). Renamed samples say so the same way.
- *"Kick.wav now plays DAW Commit's kept copy (same sound)"*: DAW Commit
  pointed the song at its own copy of a sample from outside the project.
- *"Only Live's view changed"*: you zoomed, scrolled or selected
  something and saved. The music is the same.

Live also keeps notes of its own about each sample (when it last looked
at it, where you found it in the browser). DAW Commit doesn't show those.

## Settings

All of these are kept on this computer, for every song.

- **Window** (⋯ menu): Dark (the usual), Light, or Match my computer.
- **Milestones** and **Stages** (⋯ menu): the lists offered for tags and
  tasks, with their colours and order.
- **Tell me when a new version is out** (⋯ → About and help…): off unless
  you tick it.
- **Notion** (⋯ → Notion…): connected or not, the template, version
  comments on or off, and whether milestones move the song's card.
- **Actions** (⋯ → Export… → Advanced): the web addresses and scripts to
  tell about events.

## Problems and messages

First, try a [problem report](#get-help-and-report-a-problem): it shows
what DAW Commit sees.

### The plugin isn't in Live's list

1. In Live, open **Settings** (Mac: **Live** menu → **Settings…**;
   Windows: **Options** → **Settings…**).
2. Click **Plug-Ins**.
3. Turn on **Use VST3 Plug-In System Folders**.
4. Click **Rescan**.

![Live's Settings, Plug-Ins page: Rescan Plug-Ins and Use VST3 Plug-In System Folders set to On](images/live-settings-plugins.png)

**If it's still missing**, run the installer again, then quit and reopen
Live.

**If it's still missing on a Mac**, macOS may have marked the plugin as
downloaded from the internet, and Live then leaves it out. Open
**Terminal**, run this, then click **Rescan** in Live again:

```
xattr -dr com.apple.quarantine "/Library/Audio/Plug-Ins/VST3/DAW Commit.vst3"
```

### Windows: the plugin window says it needs WebView2

The plugin's window is shown by Microsoft Edge WebView2 Runtime, a free
part of Windows that most PCs already have.

1. Click **Get WebView2 from Microsoft**.
2. Download and install the **Evergreen** runtime.
3. Close the plugin window and open it again.

Your sound isn't affected while it's missing: audio passes through as
usual.

### "Starting DAW Commit again…"

The plugin is restarting its engine. Wait a few seconds. **If it stays**,
close the plugin window and open it again.

### "This project's history names a file outside the project"

You went back to a version, switched to it, or backed it up, and its
records name a file outside the song's folder. DAW Commit never saves
versions like that itself, so the project's hidden **.r3v** folder was
probably changed on purpose, for example in a project someone sent you.
Nothing was written. Don't go back to that project's versions, and ask the
person who sent it where it came from.

### "This version has files whose names differ only in upper and lower case"

You went back to a version, switched to it, or backed it up, and it has two
files whose names this drive treats as one, such as **Kick.wav** and
**kick.wav**. That can happen when the version was saved on a drive that
tells them apart (a Mac drive set up as case-sensitive). Writing both here
would lose one of them, so nothing was written. On the computer where the
version was saved, rename one of each pair the message lists, save a
version there, then try again.

### "A switch that stopped half-way was put back"

A switch to another branch or version was stopped before it finished, for
example because the computer crashed or lost power. DAW Commit put your files back
as they were before it started, so nothing is half-changed. Check that
you're on the branch and version you expect (the name at the top and
**you are here** in History), then do it again.

### Nothing shows up in Changes

Save in Live first (**⌘S** or **Ctrl+S**): the plugin only sees saved
changes. It updates within about 5 seconds, or click **⋯** → **Refresh**.

### Mac: it can't tell which song Live has open

1. Open **System Settings** → **Privacy & Security** → **Accessibility**.
2. Turn on **Ableton Live**.
3. Quit and reopen Live.

### "Some plug-ins are disabled" in Live

This is about other plugins your song uses that aren't installed on this
computer, not about DAW Commit.

### Check the project: plugins, samples, which Live

Click **⋯** → **Song check**. It lists each song in the project, the
Live that saved it, the plugins it uses, and where your samples are: in the
project folder, elsewhere on your computer, or from Live packs. **Missing**
samples are listed first, in red. To find them, use Live's **File** →
**Manage Files**. The check only reads: it changes nothing.

![Song check: 1 sample missing in red, then the set, its plugins, and where the samples are](images/project-check.png)

### "needs R3V … or later"

The project's `.r3v.yaml` rules file was written for a newer R3V than this
DAW Commit understands. Update DAW Commit.

### "Not in Notion" on a task

Notion left that task's stage out of its **Task Type** column, usually
because the stage's name has a comma. The task is still in Notion, with no
Task Type. To fix it, rename the stage without the comma.

## Limits

- **Discard:** only the last discard can be undone, and only until you save
  a version, switch, or change those files again.
- **Stop on a backup** removes the half-made copy. It can't be undone.
- **On an older version**, saving a version, merging, switching branches
  and undo wait until you go back to the latest, or make the old one the
  latest.
- **Live closes and reopens your song** for Go to this version, Undo this
  version, Switch, Merge, Discard and bringing back parked changes.
  Playback stops, and the plugin window doesn't reopen by itself.
- **Plugins in a merge:** two changes to the same plugin count as one
  setting changed on both branches.
- **Notion stages** can't have a comma in their name. Renaming a stage in
  DAW Commit adds the new name in Notion; the old option stays there until
  you delete it in Notion.
- **What isn't kept in versions:** Live's analysis files (`.asd`), Live's
  own **Backup** folder, the **vc-backups** folder, and the hidden files
  your computer adds on its own (`.DS_Store`, and the `._` files a Mac
  writes beside every file on an external drive formatted for both Mac and
  Windows, called exFAT).
- **Frozen tracks:** Live writes a frozen track's audio into the project
  folder (**Samples/Processed/Freeze**), so the next version keeps it. It
  can be large; freezing again makes it again.

## Where things are kept

- **Your versions**, tags, notes and tasks: a hidden folder called **.r3v**
  inside your project folder. Back up or move the whole project folder as
  usual, and they go with it. **Don't delete the `.r3v` folder**: that
  deletes all your versions, and can't be undone.
- **Backups:** the project's **vc-backups** folder, or a new project folder
  next to yours.
- **Exports:** your **Downloads** folder.
- **Settings and the Notion key:** `~/Library/Application Support/DAW Commit`
  (Mac) or `%APPDATA%\DAW Commit` (Windows).
- **The engine's log:** `~/Library/Logs/DAW Commit/engine.log` (Mac) or
  `%LOCALAPPDATA%\DAW Commit\engine.log` (Windows).

---

# Part 4: How it works

## Versions, in studio terms

You've probably done this:

```
Midnight Drive.als
Midnight Drive v2.als
Midnight Drive v3 NEW BASS.als
Midnight Drive FINAL final USE THIS.als
```

It works until you can't remember which file had the good chorus. DAW
Commit does the same job without the mess: you keep **one** song, and it
keeps the earlier versions for you, each with a note.

Think of a studio notebook that also keeps a copy of the session every time
you write in it:

| In the studio | In DAW Commit |
|---|---|
| Writing "Day 3: new bass line, chorus at 124 BPM" in the session notebook | **Saving a version** with a note |
| Flipping back through the notebook | The **History** tab |
| Pulling out last Tuesday's session to hear it again | **Go to this version** |
| Doing a remix or a second take on a copy, so the keeper stays safe | A **branch** |
| Comping: taking the best bits of the second take back into the keeper | A **merge** |
| Putting something on the shelf to deal with later | **Parked** changes |

Your song stays where it is, as a normal Live project you can open without
the plugin. DAW Commit adds one hidden folder, `.r3v`, inside your project
folder, and keeps the versions there.

## Live's Save and a version

- **Live's Save** (**⌘S** or **Ctrl+S**) writes your song to disk, over
  what was there. Keep doing it as often as you always do.
- **A version** is an extra snapshot you choose to keep, with a note. You
  can always go back to it, however many times you've pressed Save since.

The plugin only sees what Live has saved. So the order is always: **save
in Live first, then save a version.**

## Why Live closes and reopens your song

Live keeps the open song in memory. If DAW Commit changed the song's files
while Live had it open, Live would later save its own copy over them. So
for anything that rewrites the files, DAW Commit has Live close the song,
changes the files, and has Live open it again. Saving in Live first means
nothing you did since your last save is lost.
[How to answer Live](#answer-live-when-it-closes-your-song).

## Branches and merges

A branch is like a copy of the session for a remix or a second take,
except it isn't a copy: it's a separate path of versions that starts from
one version of your song. Saving on a branch never changes main.

A merge brings a branch's changes into another branch. DAW Commit compares
the song setting by setting, so two branches can change different things,
even on the same track, and both changes are kept. It only asks you when
both branches changed the **same** setting to different values.

## Milestones and stages

They mark different things:

- **A milestone is about a version.** It marks a moment in the song's
  history: *the version I sent to the label*, *the master*. It answers
  *which version was that?*
- **A stage is about a task.** It says what kind of work a to-do is:
  Recording, Mixing… It answers *what's left, and what kind of work is
  it?*

Some names overlap (**Mix** and **Mixing**) because they're the same step
seen from two sides: stages sort the work, milestones mark that a version
finished a step.

## Privacy: what it sends where

Your versions stay on your computer. DAW Commit has no account and no
analytics, and sends nothing to the people who make it. It only goes
online for things you turn on:

- **Notion**, if you connect it: the song's tasks, version titles and
  summaries, and the song's status if you ask. Never your sets or audio.
  The key Notion gives DAW Commit is in a private file in DAW Commit's
  settings, not in the song, so sharing a song never shares your Notion.
- **Actions** you add under Export… → Advanced: only to the addresses you
  give.
- **Tell me when a new version is out**: asks GitHub at most once a day,
  and says nothing about you or your songs.
- **A problem report** is never sent: you copy it and paste it yourself.

The details are in [What DAW Commit sends where](privacy.md).

## Good habits

- **Save a version before anything risky**: a big arrangement change, a new
  mix, letting someone else at the song.
- **Save a version at the end of every session.**
- **Save a version before you send the song to anyone**, with a note like
  *sent to Sam for vocals*. Then you know what they heard.
- **Mark the versions that matter** with a milestone: the demo, the mix, the master.
- **Before you stop for the day, add what to try next** as a task. It's on
  the **Tasks** tab when you come back.
- **Write notes you'll understand in six months**: what you changed and
  why, like *Chorus at 124, bass down 2 dB, it was muddy*.
- **Use a branch for "what if" ideas** instead of copies of the song.
- **Keep pressing ⌘S or Ctrl+S in Live.** Versions come on top of that,
  not instead of it.
- **Back up the whole project folder** (for example to an external drive)
  as you normally would. Your versions are inside it.

---

*DAW Commit is an independent project and isn't made by or affiliated
with Ableton.*
