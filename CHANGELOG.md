# Changelog

Newest first.

## 0.5.0 - 2027-01-01

### For musicians
- **Less to read:** each line says what happens or what to do. Point at a control, or Tab to it, and the help line along the window's foot says more, as Live's Info View does. A warning's **How?** opens the user guide at the right place.
- **A new look** that sits in Live like one of its own devices: graphite, thin lines, purple only for what you click, and Atkinson Hyperlegible Next, a typeface made to be easy to read.
- **Changes says what changed in the song first** (tempo, tracks, devices, samples). The files are folded under it. A version in History does the same.
- **Saving is one line:** *What changed?* and **● Save version**. Details, the next task and a milestone fold out under it.
- **Branch groups:** a new branch has a **Group** box (like *idea* or *mix*) and a **Name** box. The next branch starts in the group you used last, and the **+** on a group's heading starts one in that group.
- **The song Live has open wins:** a copied song folder no longer shows another song's versions. **Change song…** looks for the song Live has open.
- **Find when it broke** keeps its place when Live closes and reopens the song, and asks about a version only once the song is there. If you click Cancel in Live, the window stops waiting and says so.
- **Warnings before Live closes the song**, such as when the window won't come back after a switch.
- A first version says "the song as it was then", not every sample as new. **▶ Listen** plays recorded and changed audio again.
- An older version is one amber line: **Back to latest**, with Keep this one and Start a branch from here in its ⋯.
- A turned-off button says why when you point at it.
- **Songs from someone else are safer:** a song folder made to harm your computer can no longer make DAW Commit write or delete files outside it, nor write through a folder that links somewhere else. DAW Commit says what it refused.
- Fixed: a sample's details no longer have a stray space before the comma.

### Added
- The help line (`use:help`, `ui/src/lib/hint.svelte.ts`) and the **How?** link (`HowLink`).
- A word budget in every window test: a line over 15 words or a dialog over 40 fails (`ui/src/test-words.ts`).

### Changed
- The Branches tab's new-branch form is Group / Name. Neither box takes a "/". The CLI still takes `kind/name`.
- The ⋯ menu is grouped: Song, Window and Help, with Milestones, Stages and Notion under More.

### Fixed
- A received project's `.r3v/config.json` with a branch or tip that can't be one (`../../x`) is refused when it opens. Version ids in the parked and kept-work records must be real ids. Nothing is written, moved or removed through a symlink or a Windows junction, and switching, discarding and restoring check for links before anything changes. Back up never writes through a link, and a linked `.r3v` is refused.
- Cancel in Live is read only from its exact log line.

### Compatibility
- Reads and writes R3V 0.3.0 projects and versions (unchanged).

### Privacy
- Nothing new is sent anywhere. The typeface is bundled, not fetched.

### Testing
- A test build (832078d) was tried in Ableton Live 12.4 on a Mac: the Group box and its suggestions, the +, the switch question and the live-test fixes. The security fixes since then change only the engine, and were tested by the automated tests, not in Live.

### Installing
Download **DAW Commit 0.5.0.pkg** (Mac, Apple Silicon or Intel, macOS 11 or later) or **DAW Commit 0.5.0 Setup.exe** (Windows) below, quit Live, and run it. It replaces the version you have, and your versions stay as they are. The installers aren't signed yet:
- Mac: if it "can't be opened", click Done, then go to System Settings > Privacy & Security and click **Open Anyway** next to DAW Commit.
- Windows: if it says "Windows protected your PC", click **More info**, then **Run anyway**.

Then in Live, open Settings > Plug-Ins and click **Rescan**.

## 0.4.0 - 2026-12-31

### For musicians
- **It finds your song:** the first time you open the plugin's window, it finds the song Live has open and asks to turn on versions for it. A song that has versions already (copied, moved, or from another computer) offers **Show versions** instead, and nothing new is added to its folder.
- **Changes says exactly what changed**, in every file: a track's volume from and to, a device added or a setting turned, a sample edited, moved or pointed at another file. What Live adds on its own when a newer Live re-saves an older set no longer shows up as a change.
- **Bring back one track:** in History, a version's **Tracks** lists its tracks as they were; **Bring back…** puts one back into your song as it was, or **Keep both** adds it as a copy. Your other tracks stay as they are.
- **See when a track last changed:** each track in that list says which version last changed it, when, and who saved it.
- **Listen to a version** in the window, without opening Live: **▶ Listen** on a bounce, and open a second one to compare them (A/B) at the same point.
- **Find when it broke:** ⋯ → **Find when it broke…** goes to versions in between and asks you to play each one in Live, until the version that broke it is found.
- **Milestones and tags are apart:** **+ Milestone** marks a step in the song's life (Demo, Mix, Master…), **+ Tag** adds any word to find a version by.
- **Branches by kind:** a new branch can be an Idea, a Milestone (like *mix/*) or an Edit, as in *idea/louder chorus*, and the Branches tab groups them. You can also type your own kind with a "/".
- **Changes is the first tab**, and you can drag the tabs into your own order (⋯ → **Reset tab order** puts it back).
- **Songs on external drives:** backing up onto an exFAT drive works, a quick change soon after saving on a FAT32 drive is no longer missed, and a version with two files a drive would see as one (*Kick.wav* and *kick.wav*) is refused before switching to it or backing it up there, naming them, instead of keeping only one.
- Fixed: a song copied or synced after switching branches no longer shows its set as changed with nothing in it.
- Fixed at the plugin's size: Changes no longer runs wider than the window (hiding **Save version**), History no longer jumps while you click, and the player says **Ready to play** until it plays.

### Added
- `dcm tracks`, `dcm bring` (`--keep-both`) and `dcm blame`; `GET /api/current` (the song Live has open, from Live's log: `platform/livelog.py`).
- Branch names with a kind: stored as Git stores refs, `.r3v/branches/idea/louder chorus` in a folder; `idea` and `idea/x` can't both be branches.
- Browser tests with Playwright (`npm run e2e`: WebKit and Chromium against a real engine), and the `/live-test` skill with test builds (`build_engine.py --test-build`).

### Changed
- Changes' and History's details are said in plain words by `diff/explain.py`; R3V's own lines are unchanged (the oracle tests compare them).

### Fixed
- A set relinked by a switch counts as that version's set when only its project-relative samples' absolute paths differ.
- Live 12's bookkeeping when it re-saves an older set (empty automation wrappers, freeze notes, Core Library and preset locations, new device settings) is no longer said as a change.

### Internal
- CI runs the browser tests on Mac (WebKit) and Windows (Chromium).

### Compatibility
- Reads and writes R3V 0.3.0 projects and versions (unchanged). R3V never reads DAW Commit's branch files, so a branch with a kind (*idea/x*) works as before when R3V opens the project.

### Privacy
- Nothing new is sent anywhere. Finding the song reads Live's own log on this computer.

### Testing
- Tried in Ableton Live 12.4 on a Mac with a test build: finding the song, Show versions, Changes, History, the player and the tracks list. Switching branches, Find when it broke and Bring back were tested in the browser tests, not in Live.

### Installing
Download **DAW Commit 0.4.0.pkg** (Mac, Apple Silicon or Intel, macOS 11 or later) or **DAW Commit 0.4.0 Setup.exe** (Windows) below, quit Live, and run it. It replaces the version you have, and your versions stay as they are. The installers aren't signed yet:
- Mac: if it "can't be opened", click Done, then go to System Settings > Privacy & Security and click **Open Anyway** next to DAW Commit.
- Windows: if it says "Windows protected your PC", click **More info**, then **Run anyway**.

Then in Live, open Settings > Plug-Ins and click **Rescan**.

## 0.3.2 - 2026-12-31

### For musicians
- **Songs on an external drive now work:** on a drive formatted for both Mac and Windows (exFAT), a Mac adds hidden "._" files beside every file. DAW Commit tried to save them and read one as a Live Set, so saving a version failed ("Not a gzipped file"), and a song's history and details didn't show in the window. They're now left out, like `.DS_Store`, and saving and the history work.

### Fixed
- `._*` files are left out of versions (rules.core), are never read as sets (`is_set`), and are skipped wherever `.r3v`'s own folders are listed (branches, external sample copies, the settle check, the actions outbox). A branch head that isn't text is passed over.

### Internal
- Tests keep Live looking closed for the whole session (the crash stress tests failed with Live open on the Mac runner) and never ask GitHub for the latest release.

### Compatibility
- Reads and writes R3V 0.3.0 projects and versions (unchanged). R3V still keeps `._` files in its versions; DAW Commit reads those versions as before.

### Privacy
- Nothing new is sent anywhere.

### Installing
Download **DAW Commit 0.3.2.pkg** (Mac, Apple Silicon or Intel, macOS 11 or later) or **DAW Commit 0.3.2 Setup.exe** (Windows) below, quit Live, and run it. It replaces the version you have, and your versions stay as they are. The installers aren't signed yet:
- Mac: if it "can't be opened", click Done, then go to System Settings > Privacy & Security and click **Open Anyway** next to DAW Commit.
- Windows: if it says "Windows protected your PC", click **More info**, then **Run anyway**.

Then in Live, open Settings > Plug-Ins and click **Rescan**.

## 0.3.1 - 2026-12-30

A security fix. If you open projects that other people send you, please update.

### For musicians
- **Safer with songs from other people:** a project could be made on purpose so that going back to one of its versions, or backing it up, wrote files outside the song's folder. DAW Commit now refuses, writes nothing, and says why. Your own songs were never affected.

### Fixed
- A version's stored file paths are no longer trusted: names `.` and `..` are refused when reading its records, and every path is checked to stay inside the project (or the backup folder) before anything is written or deleted, with an `unsafe_path` error otherwise.

### Internal
- CI uses read-only tokens, pull requests from outside the team are closed with a pointer to Contributing, and the repo has an accessibility statement, contributing guide, code of conduct and pull request template.

### Compatibility
- Reads and writes R3V 0.3.0 projects and versions (unchanged). R3V never writes the paths that are now refused.

### Privacy
- Nothing new is sent anywhere.

### Installing
Download **DAW Commit 0.3.1.pkg** (Mac, Apple Silicon or Intel, macOS 11 or later) or **DAW Commit 0.3.1 Setup.exe** (Windows) below, quit Live, and run it. It replaces 0.3.0 if you have it, and your versions stay as they are. The installers aren't signed yet:
- Mac: if it "can't be opened", click Done, then go to System Settings > Privacy & Security and click **Open Anyway** next to DAW Commit.
- Windows: if it says "Windows protected your PC", click **More info**, then **Run anyway**.

Then in Live, open Settings > Plug-Ins and click **Rescan**.

## 0.3.0 - 2026-12-30

This release adds a to-do list for each song, milestones and notes, ways to find any version again, and an optional link to Notion. It also brings a new window and a user guide rewritten for musicians.

### For musicians
- **A Tasks tab for each song:** a to-do list that's the same on every branch and version, so going back or switching never hides a task. Give a task a stage (Recording, Mixing…), tick it off with Undo, and put tasks in order. What you type in **What to try next?** when you save a version is added here.
- **Milestones and notes:** tag the versions that matter (Demo, Mix, Master…), see only those with **Milestones only**, and write a note on any version. Make the lists of milestones and stages your own, in any colour, under **⋯ → Milestones…** and **Stages…**.
- **Find any version again:** search History for words in your notes, tags and tasks, and for the names of tracks, devices and samples. Pick dates, star the versions you like, and hide the ones you don't (nothing is deleted).
- **Bring back one file:** restore a lost take or a sample from an older version, while the rest of the song stays as it is.
- **Changes in plain words:** what changed reads the way Live says it, like "Bass (MIDI track): Volume 0 dB → −6 dB", and each version gets a one-line summary.
- **Notion (optional):** connect with one click and keep each song's tasks in step with your Notion workspace. DAW Commit can make the **Music Projects** template for you, add a comment for each version you save, and move the song's card when you tag a milestone. Nothing is sent to Notion until you connect.
- **Export:** save a song's versions, tags, notes and tasks for a spreadsheet or a notes app. You can also tell another app (Zapier, Discord, a script) when you save a version or tick off a task.
- **A new window:** tabs in the order Tasks, Changes, Branches, History, with links between them. Each tab keeps its place, and the window can be dark, light or match your computer (**⋯ → Appearance**).
- **About and help:** **⋯ → About and help…** shows the version, links to the user guide, and makes a problem report to copy into a bug report. Tick **Tell me when a new version is out** to hear about updates.
- **A new user guide:** a ten-minute tutorial to start, then one section for each thing you'll want to do, a reference, and how it works.
- **Fixed:** after an update, the plug-in no longer keeps talking to the old engine, so the window opens quickly and Project check works. Discard now has Undo instead of asking first, and a switch that stopped halfway is finished or put back.

### Added
- `dcm task`, `dcm tag`, `dcm note`, `dcm star`, `dcm hide`, `dcm restore`, `dcm milestones`, `dcm stages`, `dcm summaries`, `dcm data`, `dcm action` and `dcm notion`. `dcm log` gets `--search`, `--since`, `--until`, `--tag`, `--starred` and `--file`.
- Notion sync through Notion's MCP sign-in (or a personal access token), with the Music Projects template and your own templates.
- The song's data in one published format (`docs/data-format.md`), for exports and actions.
- `docs/privacy.md`, a bug report template, `SECURITY.md`, and `scripts/guide_wiki.py` (the wiki's guide pages are made from the user guide).

### Changed
- Tags, notes, stars and tasks are kept beside the history. Adding or changing one never changes a version.
- To-dos on versions move into the song's tasks the first time you open the song.
- The window's text sizes follow the system's text size, its colours meet WCAG AA in both themes, and every dialog works from the keyboard.

### Fixed
- After an update, the engine stops once its program is replaced, so the plug-in starts the new one.
- The Notion key is kept in a private file, so there's no keychain password prompt after an update.
- Crash safety: files are synced before they're renamed, and a switch stopped by a crash is finished or undone.
- In Notion: a task or comment whose answer was lost isn't made twice, a task removed here no longer comes back, and a stage Notion refuses no longer holds back the others.

### Compatibility
- Reads and writes R3V 0.3.0 projects and versions (unchanged). Tags, notes, stars and tasks are DAW Commit's own, kept beside R3V's files.

### Privacy
- New, and off until you turn it on: **Notion** (the song's tasks, version titles and summaries, and the song's status if you ask, sent only to Notion), **actions** (only to the addresses you add), and the **new-version check** (asks GitHub once a day, saying nothing about you or your songs). The problem report is never sent: you copy it yourself. See `docs/privacy.md`.

### Installing
Download **DAW Commit 0.3.0.pkg** (Mac, Apple Silicon or Intel, macOS 11 or later) or **DAW Commit 0.3.0 Setup.exe** (Windows) below, quit Live, and run it. It replaces 0.2.0 if you have it, and your versions stay as they are. The installers aren't signed yet:
- Mac: if it "can't be opened", click Done, then go to System Settings > Privacy & Security and click **Open Anyway** next to DAW Commit.
- Windows: if it says "Windows protected your PC", click **More info**, then **Run anyway**.

Then in Live, open Settings > Plug-Ins and click **Rescan**.

## 0.2.0 - 2026-12-23

DAW Commit now runs on Intel Macs too, and this release makes it safer to use and more careful with your project.

### For musicians
- **Intel Macs:** the Mac installer now works on Intel Macs as well as Apple Silicon ones (macOS 11 or later). It's one file for both. Before, it installed on an Intel Mac but DAW Commit never showed up in Live.
- **Saving while Live saves:** if you click Save version just as Live is saving your set, DAW Commit now waits for Live to finish, instead of failing with a confusing error.
- **Backups check for space first:** a backup now makes sure your disk has room before it starts, and says how much it needs, instead of stopping halfway.
- **Backups of Max for Live devices:** a backup with every sample collected now also points devices such as Convolution Reverb Pro at their own copies of their files, so the backup stands on its own.
- **A smoother plug-in window:** opening the window never makes Live wait while DAW Commit starts. You see the starting page at once, and it tells you if something's wrong.
- **Windows:** if your PC is missing Microsoft's WebView2, which the window needs, the plug-in now says so and gives you a button to get it, instead of showing a blank window. The installer offers it too.
- **Safer on a shared computer:** only the DAW Commit plug-in on your account can use its engine.

### Added
- Intel Mac support: a Universal plug-in carrying an engine for each chip, and `scripts/build_engine.py --arch`.
- A secret token for the engine's API, and an `/api/hello` check that the plug-in is talking to its own engine. One engine per user.
- `DCM_DEV=1` serves the API's docs at `/api/docs`, behind the token.

### Changed
- The engine's server is FastAPI on Uvicorn, with typed routes. The same paths and JSON as before.
- The plug-in starts its engine on a free port rather than always 8765.
- "Open" opens only Live Sets and folders, and "Add project" accepts only Live projects.
- The Mac installer is now 45 MB (it was 16 MB), because it carries two engines.

### Fixed
- A version saved while Live was writing a set could fail ("Compressed file ended before the end-of-stream marker was reached").
- Backups didn't check for free disk space, and didn't repoint Max for Live device files.
- The plug-in checked for its engine on Live's own thread, which could pause the window.
- The Mac plug-in's Info.plist was blank (no bundle id or version).

### Compatibility
- Reads and writes R3V 0.3.0 projects and versions (unchanged).

### Installing
Download **DAW Commit 0.2.0.pkg** (Mac, Apple Silicon or Intel, macOS 11 or later) or **DAW Commit 0.2.0 Setup.exe** (Windows) below, quit Live, and run it. It replaces 0.1.0 if you have it. The installers aren't signed yet:
- Mac: if it "can't be opened", click Done, then go to System Settings > Privacy & Security and click **Open Anyway** next to DAW Commit.
- Windows: if it says "Windows protected your PC", click **More info**, then **Run anyway**.

Then open Live, find DAW Commit under Plug-Ins in the browser, and drag it onto your Main track. The [user guide](https://github.com/creekynanerlings-ent/daw-commit/blob/main/docs/user-guide.md) walks you through it, with pictures.

## 0.1.0 - 2026-12-22

The first release of DAW Commit: version control for Ableton Live projects, as a plug-in on your Main track.

### For musicians
- Save versions of your song with a note ("faster chorus", "new bass"), and go back to any of them, samples included.
- Try ideas on a branch without touching the main song, then bring them back in with a merge. When both versions changed the same setting (say, the bass volume), you choose which one to keep, setting by setting.
- Take back what one version changed while keeping everything after it (Undo in History).
- Switch branches or go back in time while Live is open: the plug-in has Live close and reopen the set for you, and tells you which button to press when Live asks to save.
- Unsaved changes are parked when you switch and come back when you return.
- Back up a version as a set, or as a project of its own with every sample collected.
- A project check shows your sets, their plug-ins, and any missing samples.

### Added
- The `dcm` command line, the app (`dcm serve`) and the VST3 plug-in with its engine inside.
- Track-by-track and value-by-value merges of Live Sets; line-by-line merges of text files.
- `dcm undo`, `dcm keep`, `dcm backup [--collect]`, `dcm check`, `dcm verify`, `dcm log --file`.
- Installers for macOS (.pkg) and Windows (Setup.exe).

### Compatibility
- Reads and writes R3V 0.3.0 projects and versions; a project whose `.r3v.yaml` needs a newer R3V is refused.

### Installing
Download **DAW Commit 0.1.0.pkg** (Mac) or **DAW Commit 0.1.0 Setup.exe** (Windows) below, quit Live, and run it. The installers aren't signed yet:
- Mac: if it "can't be opened", click Done, then go to System Settings > Privacy & Security and click **Open Anyway** next to DAW Commit.
- Windows: if it says "Windows protected your PC", click **More info**, then **Run anyway**.

Then open Live, find DAW Commit under Plug-Ins in the browser, and drag it onto your Main track. The [user guide](https://github.com/creekynanerlings-ent/daw-commit/blob/main/docs/user-guide.md) walks you through it, with pictures.
