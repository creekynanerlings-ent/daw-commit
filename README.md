# DAW Commit

**Version control for Ableton Live.** Save versions of your song with a
note, go back to any of them, try ideas on branches without touching your
main song, and merge the ones you keep, from a VST3 plug-in on your Main
track. Mac (Apple Silicon or Intel) and Windows.

![The DAW Commit plug-in window open in Ableton Live](docs/images/live-plugin-window.png)

## For musicians

- **Download** the installer from the
  [Releases page](https://github.com/creekynanerlings-ent/daw-commit/releases).
- **Read the [User Guide](docs/user-guide.md)**, in four parts:
  - [Start here](docs/user-guide.md#part-1-start-here): install it, then a
    ten-minute tutorial: save a version, go back to it, and come back.
  - [How to](docs/user-guide.md#part-2-how-to): one section for each thing
    you'll want to do, from saving a version to merging a branch.
  - [Reference](docs/user-guide.md#part-3-reference): words, the window,
    settings, problems and messages, limits.
  - [How it works](docs/user-guide.md#part-4-how-it-works): the ideas
    behind it, and good habits.
- **Privacy:** your versions stay on your computer. See
  [What DAW Commit sends where](docs/privacy.md).
- **Accessibility:** what works with a screen reader, the keyboard and
  large text, and what doesn't yet. See
  [Accessibility](.github/ACCESSIBILITY.md).
- **Something wrong?** See
  [Problems and messages](docs/user-guide.md#problems-and-messages), then
  [report a problem](docs/user-guide.md#get-help-and-report-a-problem).

## For developers

DAW Commit is a Python port of [R3V](https://github.com/nonlabhq/r3v) that
keeps R3V's on-disk format: R3V and DAW Commit read and write the same
`.r3v` folder. It has a command line (`dcm`), a Svelte app page, and a C++
VST3 plug-in around them. Work in progress: teams (sharing projects) are
next.

## Use

In an Ableton project folder (the one with `Ableton Project Info`):

```sh
dcm init                          # start tracking this project
dcm status                        # what changed: files, and in sets tracks, devices, clips
dcm commit -m "added drums"       # commit a version
dcm log                           # versions, newest first
dcm log --file Song.als           # the versions that changed one file (through moves)
dcm show HEAD~1                   # what a version changed, file by file
dcm diff                          # what changed in each file
dcm check                         # sets, the Live that saved them, plugins, where samples are

dcm tag HEAD "Sent to label"      # a milestone tag (kept beside the history: no version changes)
dcm log --tag Mix                 # only the versions with that tag
dcm goto Master                   # a tag names its newest version, anywhere a version goes
dcm note HEAD "kick too loud"     # a version's note (dcm note HEAD: show it)
dcm task add "new bridge"         # the song's tasks, the same on every branch: list, add, done N, undo N, remove N, edit N TEXT
dcm milestones add "Vocals done"  # the milestones and task stages offered in every song: dcm milestones | dcm stages
dcm stages rename Mixing "Mix down" #   add, rename (in every song too), remove, move, color NAME #ff8a3d, reset
dcm tag HEAD Mix --rename "Rough mix"  # rename a tag on one version
dcm data --format csv -o song.csv # the song's versions, tags, notes, summaries and tasks (json, csv, markdown)
dcm action add --on version.saved --webhook URL   # when this happens, run this (or --run SCRIPT); see docs/data-format.md
dcm notion connect                # optional: Connect with Notion, then: dcm notion link PAGE (or --create), dcm notion sync
dcm commit -m "mix 2" --next "tame the kick"   # what to try next: added to the song's tasks
dcm star HEAD~2                   # a star (dcm log --starred); dcm hide: out of the app's history
dcm log --search "reese bass"     # words, notes, tags, tasks ticked in it, summary, or track/device/sample names
dcm summaries                     # work out every version's summary now (what search reads)
dcm log --since 2026-12-01 --until 2026-12-24   # saved between those days
dcm restore HEAD~3 Samples/take2.wav   # one file back as it was (dcm discard --undo: back again)
dcm tracks HEAD~3 Song.als             # a set's tracks as they were in a version
dcm bring HEAD~3 Song.als Drums        # one track back as it was (--keep-both: as a copy)
dcm blame HEAD Song.als                # the version that last changed each track

dcm branch new idea/chorus        # try something on a branch (changes come along); a group in front is optional
dcm switch main                   # back to main: changes on the branch are parked
dcm merge idea/chorus             # merge it in: sets merged setting by setting
dcm merge idea/chorus --strategy both   # keep both where you both changed a track
dcm undo HEAD~1                   # a new version taking back what one version changed
dcm goto HEAD~2                   # the project as it was two versions ago
dcm goto latest                   # and back
dcm keep -m "the old mix was better"   # (on an older version) make it the latest again
dcm backup HEAD~2                 # that version's set, saved in vc-backups/
dcm backup main --collect         # main's latest as a project of its own, samples copied in
dcm export HEAD~2                 # the same as backup --collect
```

## The app

```sh
dcm serve --open                  # the app in your browser (it prints its address)
```

Your projects (each with its branch, when it was last saved, its newest
milestone and whether anything's unsaved; recent first, by name, or oldest
activity first), what changed in them (sets: tracks, devices, clips), a commit
box, the history (search it, star or hide versions, go back to a version, bring
back one file, or back it up as a set), branches and merges with a choice for
each setting both sides changed.

![The app's project list: Midnight Drive on main with its Mix milestone, Night Bus on faster chorus with unsaved changes](docs/images/projects-status.png)

## Inside Live: the plug-in

Install **DAW Commit** with its installer (`DAW Commit <version>.pkg`
on macOS, `DAW Commit Setup.exe` on Windows): it puts a VST3 plug-in in
the system's VST3 folder, with the engine inside it. No Python, no terminal.
The Mac installer is one file for Apple Silicon and Intel (macOS 11 or
later): a Universal plug-in with an engine for each chip.

In Live: Browser > Plug-Ins > DAW Commit, and drop it on any track (the
Main track is a good place). Audio passes through untouched. Open its window:
the first time it finds the song Live has open (from Live's own log) and asks
to turn on versions for it, or to show them if it has some already, and
remembers it in the set; then it shows four tabs: Changes (what changed since
your last version, and the box to save one), Tasks, Branches and History,
which you can drag into your own order. It starts the
engine itself and the engine stops on its own a while after Live closes.

Only the plug-in and the app's own page can use the engine. One engine runs
per user; it writes its port and a secret token to `engine.json` in the
app's settings folder (`~/Library/Application Support/DAW Commit`,
`%APPDATA%\DAW Commit`), readable by you alone, and answers its API only to
requests that carry the token (`X-DCM-Token`). The plug-in checks the engine
holds that token (`GET /api/hello`) before it shows its page, and gives the
page the token after `#` in its address. Other user accounts on the same
computer, and apps that can't read your files, can't use it.

Switching branches, going back to a version, merging, bringing back parked
changes and discarding work from the plug-in while Live runs: Live keeps the
open set in memory and would save it over the files, so after you confirm,
the engine moves Live to a blank set (Live asks whether to save unsaved
edits: Save keeps them, parked or brought along like any uncommitted change;
Cancel keeps the set, then press Stop), does it, and opens the set again.
Playback stops for those few seconds. Open the plug-in's window again to see
how it went. Live re-saves its internal ids even without edits; such a save
is put back rather than parked.

Live's VST3 system folders must be on (Preferences > Plug-Ins, the default).
The installers are unsigned for now: a downloaded one needs right-click >
Open on macOS, "Run anyway" on Windows.

Every command takes `--json` (one object on stdout, with R3V's fields and
error codes). Commands that rewrite files refuse while Live has one of the
project's sets open (`set_open_in_live`); on macOS telling which set is
open needs Accessibility permission for the terminal, otherwise any open
Live counts.

Branches are kept on this computer (`.r3v/branches`); R3V keeps them in a
team's storage, which DAW Commit doesn't connect to yet.

Backups saved with `dcm backup` go in the project's `vc-backups/` folder,
which DAW Commit leaves out of versions (as Live's `Backup/`); R3V itself
doesn't know that folder and would list its files as new.

## Development

DAW Commit is a solo project and isn't taking code contributions; see
[Contributing](.github/CONTRIBUTING.md) for issues, and for asking about
joining later.

```sh
git submodule update --init          # upstream/r3v: the Go original (spec + test oracle)
uv sync
uv run ruff check src tests          # lint
uv run mypy                          # type check (settings in pyproject.toml)
uv run pytest -n auto                # unit, golden and format tests
(cd upstream/r3v && go build -o ../../bin/r3v ./cmd/r3v) && uv run pytest -m oracle   # against Go R3V
```

The app's page is a Node project in `ui/` (Svelte, Vite, TypeScript):

```sh
cd ui && npm install
npm run dev        # with `dcm serve` running: live reload at http://localhost:5173/#t=<its token>
npm test && npm run check
npm run build      # into src/dawcommit/server/web (committed: dcm serve needs no Node)
npm run e2e        # Playwright: the built page against a real engine, in WebKit and Chromium
```

The engine's server is FastAPI on Uvicorn (`src/dawcommit/server/`: `app.py`
the routes, `models.py` their JSON bodies, `runner.py` running it). With
`DCM_DEV=1`, `dcm serve` also serves the API's docs at `/api/docs` and its
schema at `/api/openapi.json` (behind the token, like the rest of `/api/`).

The plug-in is C++ in `plugin/` (Steinberg's VST3 SDK and CHOC's web view,
fetched by CMake):

```sh
uv run python scripts/build_engine.py                # the engine, frozen (PyInstaller)
uv run python scripts/build_engine.py --arch x86_64  # macOS: the Intel engine too (Rosetta)
cmake -S plugin -B build/plugin -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build/plugin                           # -> build/plugin/VST3/Release/DAW Commit.vst3
ctest --test-dir build/plugin                        # unit tests + the SDK's validator
build/plugin/bin/Release/editorhost.app/Contents/MacOS/editorhost "build/plugin/VST3/Release/DAW Commit.vst3"
installer/macos/build_pkg.sh                         # -> dist/DAW Commit <version>.pkg
```

On a Mac the plug-in is built Universal (arm64 and x86_64) and the bundle
carries `engine/arm64/` and `engine/x86_64/`; the plug-in runs the one for
the Mac's chip. The installer needs both. For a quicker one-chip build, pass
`-DCMAKE_OSX_ARCHITECTURES=arm64` and build only that engine.

`tests/golden/formats.json` is generated by the Go original
(`cd upstream/r3v && go run ./tools/pyport`); never edit it by hand.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
