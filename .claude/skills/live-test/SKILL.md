---
name: live-test
description: Tries DAW Commit's features for real in Ableton Live 12 on this Mac - builds a test installer from the current branch (marked as a test build), has the user install it, then drives Live and the plug-in window with computer use on a demo song, feature by feature from features.md, and ends with a pass / fail / skipped table, fixing what fails on a branch with a test. Use when the user asks for a live test, to try the features in Live, to check a branch works in Ableton, or before a release. `/live-test` runs every feature; `/live-test new` only what changed since the last release (or since main, on a branch); `/live-test <area>` one area of features.md.
disable-model-invocation: true
---

# Live test: DAW Commit in Ableton Live

The unit and browser tests can't open Live. This skill does: it installs a
test build of the plug-in, opens a demo song in Live 12, and tries each
feature as a musician would, checking what Live and the window show.

`features.md` (next to this file) is the checklist, by area. Each feature
has its steps and what you should see. A new feature gets a line there in
the same change (CLAUDE.md says so).

## Rules

- **Ask before each step that touches the computer**, each on its own:
  building (it needs about 2 GB), opening the installer, using Live and
  the plug-in window with computer use, and anything on the external
  drive or in Notion. Ask in a paragraph of its own that names the action.
- **Never install anything yourself.** Open the installer; the user clicks
  through it. Never type a password or answer a macOS permission prompt.
- **Only the demo song.** Use `~/Music/DAW Commit Live Test Project`
  (made by this skill, step 3). Never open, change or save the user's own
  songs.
- **The user's settings come back as they were.** The plug-in in Live uses
  the real config dir (`~/Library/Application Support/DAW Commit`), so
  copy `settings.json` and `projects.json` first, and put them back at the
  end. Notion steps run only if the user says so; never read or show the
  Notion key file.
- Live must be quit before installing: check with `pgrep -x Live`.
- Stop only processes this run started, by their id.
- Mask paths with the user's name and any `#t=` token in what you show
  from logs.

## 1. What to test

- `/live-test`: every feature in `features.md`.
- `/live-test <area>`: that area's features (its `##` heading, e.g.
  `branches`, `listen`).
- `/live-test new`: only what changed. Find the base: on `main`, the last
  release tag (`git describe --tags --abbrev=0 --match 'v*'`); on a
  branch, `git merge-base HEAD origin/main`. Then
  `git log --no-merges --format='%h %s' <base>..HEAD` and
  `git diff --stat <base>..HEAD`, and pick the features those touch
  (match by area, file and commit subject). A change with no feature in
  `features.md` is a gap: add its line there first.

Show the list (area, feature, why it's in) and ask the user to OK it, or
to add or drop features, before going on.

## 2. Build the test installer

1. `df -h /` must show at least 2 GB free. If not, stop and say what's
   using space (`du -sh build dist .venv-x86_64 ui/node_modules`), and
   ask before deleting anything.
2. The tree should be clean (`git status --porcelain`): a build from
   uncommitted files is labelled with a `+` and is harder to trace. Say
   so if it isn't.
3. Build, with the test label (About shows "test <commit>"):

   ```sh
   (cd ui && npm run build)
   uv run python scripts/build_engine.py --arch arm64 --test-build --check
   uv run python scripts/build_engine.py --arch x86_64 --test-build --check
   cmake -S plugin -B build/plugin -DCMAKE_BUILD_TYPE=Release && cmake --build build/plugin --config Release
   ctest --test-dir build/plugin -C Release --output-on-failure
   installer/macos/build_pkg.sh
   ```

   On Windows: `scripts/build_engine.py --test-build --check`, the CMake
   build, then `iscc installer/windows/dcm.iss`.
4. Ask: "Quit Live, then I'll open the test installer DAW Commit
   <version>.pkg for you to click through?" Check `pgrep -x Live` shows
   nothing, then `open "dist/DAW Commit <version>.pkg"`, and wait for the
   user to say it's installed.
5. Check it's this build, before going on:

   ```sh
   P="/Library/Audio/Plug-Ins/VST3/DAW Commit.vst3"
   lipo -archs "$P/Contents/MacOS/DAW Commit"               # x86_64 arm64
   "$P/Contents/Resources/engine/arm64/dcm/dcm" version --json   # "build": "test <commit>"
   ```

   An engine left running from the old build keeps answering: stop it if
   `pgrep -fl "engine/.*/dcm serve"` shows one older than the install
   (ask first), and the plug-in starts the new one.

## 3. The demo song

- Make it if it's missing, from `upstream/r3v/testdata/live` (a set with
  audio and MIDI tracks, a group and returns), with `dcm`: a few versions,
  a branch, a WAV and an AIFF bounce in `Bounces/`, a milestone, a tag and
  two tasks. Keep it in `~/Music/DAW Commit Live Test Project`.
- Copy the user's `settings.json` and `projects.json` from the config dir
  to the scratchpad.
- Ask: "Open Live with the demo song and use Live and the DAW Commit
  window with computer use? You'd keep your hands off the mouse while it
  runs." Then `request_access` for Ableton Live 12 (and Finder if a step
  needs it).

## 4. Run each feature

For each feature, in `features.md`'s order:

1. Do its steps in Live and the window (app_* tools first; full-screen
   control only when a step needs it).
2. Check what it says you should see: on screen (a screenshot), and in the
   project where it can be (`dcm status --json`, `dcm log --json`, the
   files).
3. Mark it **pass**, **fail** (what happened instead, with a screenshot)
   or **skipped** (why: it needs the user, an Intel Mac, Windows…).

On a fail: say so at once, then go on with the others. Afterwards, fix
each fail on its branch with a test that catches it (unit, browser or
stress), rebuild (step 2), and try that feature again in Live.

## 5. Finish

- Put the user's `settings.json` and `projects.json` back, and check the
  song list is as it was.
- Close the demo song in Live without saving changes to the user's songs
  (there should be none), and release computer use.
- Delete the build files (`build`, `dist`, `.venv-x86_64`) after saying
  how much space they take. Leave the installed test build in place, and
  say so: a release installer replaces it.
- Report a table: area, feature, pass / fail / skipped, and a note; then
  what was fixed (commits) and what's left. Ask before pushing anything.
