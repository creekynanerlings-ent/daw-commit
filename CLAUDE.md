# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

DAW Commit is version control for Ableton Live projects: a Python port of
[R3V](https://github.com/nonlabhq/r3v) (the Go original is the submodule
`upstream/r3v`, used as the spec and as a test oracle), with a Svelte app
page and a C++ VST3 plug-in around it. Its users are musicians, not
programmers.

## Commands

```sh
uv sync
uv run ruff check src tests scripts       # lint (also requires Google-style docstrings in src/: D1)
uv run mypy                               # type check (src/dawcommit; also run with --platform win32)
uv run pytest -n auto                     # unit, golden, stress tests (release-only tests are left out)
uv run pytest tests/unit/store/test_store.py::test_name   # one test
uv run pytest -m release -n auto          # slow stress tests: run before a release, not in CI
(cd upstream/r3v && go build -o ../../bin/r3v ./cmd/r3v) && uv run pytest -m oracle   # against Go R3V

cd ui && npm install
npm test                                  # vitest; one file: npx vitest run src/lib/help.svelte.test.ts
npm run check                             # svelte-check
npm run build                             # writes src/dawcommit/server/web: commit it with UI changes
npm run e2e                               # Playwright: builds, then WebKit + Chromium (--project=webkit for one)
npx playwright install webkit chromium    # once, for npm run e2e

uv run python scripts/build_engine.py [--arch arm64|x86_64] [--check]   # frozen engine (PyInstaller)
cmake -S plugin -B build/plugin -DCMAKE_BUILD_TYPE=Release && cmake --build build/plugin --config Release
ctest --test-dir build/plugin -C Release  # plug-in unit tests + Steinberg's validator
installer/macos/build_pkg.sh              # dist/DAW Commit <version>.pkg (needs both Mac engines)
uv run python scripts/guide_wiki.py --check   # the user guide's links and pictures
```

A one-chip Mac plug-in build: `-DCMAKE_OSX_ARCHITECTURES=arm64`, and build
only that engine.

## Architecture

Three layers, each driving the one below:

1. **The engine** (`src/dawcommit`, CLI `dcm`). `cli/main.py` dispatches
   subcommands. Every command has a `--json` form that returns an envelope
   with `ok`, plus `result` or an `error` with a code.
   - `store/` is a content-addressed blob store (SHA-256), with chunking
     and manifests.
   - `project/` holds the repo in `.r3v/` (commit, status, log, checkout,
     branches, parking, undo, labels, tasks). `project/rules.py` reads
     `.r3v.yaml` and its presets.
   - `als/` parses Live Sets (gzipped XML).
   - `diff/` gives setting-level diffs and the plain-words summaries.
   - `merge/` does a track-level three-way merge of sets.
   - `notion/` is the optional Notion sync (MCP OAuth or REST token).
   - `platform/` checks whether Live is running and has a set open
     (`livelog.py` finds the song from Live's own log), plus file locks.
2. **The server** (`src/dawcommit/server`): FastAPI on Uvicorn on 127.0.0.1.
   - Each route runs the matching `dcm … --json` command in-process
     (`run_cli` in `app.py`), so the API answers exactly what the CLI does.
     Error codes map to HTTP statuses. `models.py` holds the request bodies.
   - Every `/api/` call needs the engine's token (`X-DCM-Token`), written
     to `engine.json` in the config dir (`enginefile.py`).
   - `livehandoff.py` asks Live to close the set and reopen it around
     anything that rewrites files.
   - The server also serves the built page from `server/web`.
3. **The page and the plug-in.**
   - `ui/` is Svelte 5 + TypeScript. `lib/state.svelte.ts` is the app
     state, and `lib/api.ts` is the API client. The same page runs in a
     browser (`dcm serve`) and inside the plug-in, where `?view=plugin`
     shows `PluginView`.
   - `plugin/` is C++ (VST3 SDK and CHOC web view, fetched by CMake). It
     passes audio through, and the plug-in state remembers the project.
     `engine.cpp` finds and starts the bundled engine (on a Mac,
     `engine/<chip>/dcm`, chosen by the Mac's hardware) and restarts it
     after an update.

Settings, the project registry, the Notion key file and `engine.json` live
in the config dir. Set `DCM_CONFIG_DIR` to point it elsewhere: tests and any
scratch engine must do this, so they never touch the user's real settings
or Notion key. The engine log is `~/Library/Logs/DAW Commit/engine.log` on a
Mac, and `%LOCALAPPDATA%\DAW Commit\engine.log` on Windows.

## Rules that aren't obvious

- **R3V compatibility.** DAW Commit reads and writes the same `.r3v` folder
  as R3V. Version ids are SHA-256 hashes of records, so JSON must match
  Go's byte for byte: use `gojson.py` and `goconv.py`, never `json.dumps`,
  for anything stored. `R3V_COMPATIBLE` (in `__init__.py`) and `FORMAT`
  (in `store/manifest.py`) are compatibility changes. Don't edit
  `upstream/`. Never hand-edit `tests/golden/formats.json`: it's generated
  by `cd upstream/r3v && go run ./tools/pyport`. Modules ported from R3V
  name their Go source files in the module docstring.
- **Git's way, where R3V doesn't decide.** DAW Commit is a version-control
  tool, and follows Git's well-tried behaviour unless R3V's format or a
  musician-facing rule says otherwise:
  - History is never rewritten: a saved version doesn't change. Undo, Keep
    and bringing a track back make a new version; hiding only hides.
  - Branch names work like Git's refs: a kind in front with "/"
    (`idea/louder chorus`) is a file in a folder, and as in Git a name
    can't be a branch and a kind at once (`idea` and `idea/x`).
  - Nothing the user hasn't saved is lost without asking: switching parks
    changes, discarding can be undone, and every write is atomic
    (`write_atomic`), surviving a crash or a full disk.
  - Merges are three-way from the common ancestor, and a conflict is shown,
    never guessed.
  - When adding something Git already has (blame, bisect, cherry-picking a
    part), match how Git behaves, then put it in musicians' words: the UI
    still says version, branch and park, never commit or ref.
- **The version** is written only in `__version__` in
  `src/dawcommit/__init__.py`. pyproject, CMake and both installers read it
  from there.
- **The built page** (`src/dawcommit/server/web`) is committed. CI checks
  that it's current, so run `npm run build` after any `ui/` change.
- **Tests:**
  - An autouse fixture in `tests/conftest.py` makes Live look not running,
    so tests on a machine with Live open behave like CI.
  - The browser tests (`ui/e2e`) run the built page against a real engine
    started by `tests/e2e/serve.py`: a demo song in a scratch
    `DCM_CONFIG_DIR`, and `DCM_FAKE_LIVE=closed` so Live looks closed. Each
    test copies the song. Settings such as dark/light and the tab order are
    the computer's, so a test that changes one puts it back. axe there checks
    colour contrast too, which jsdom can't.
  - The fake Notion is `tests/unit/notion/fake.py`. It refuses what real
    Notion refuses, so keep it in step when a live test finds a difference.
  - Stress tests (`tests/stress`) cover crashes, power cuts, a full disk
    and concurrency.
  - Markers: `oracle`, `windows`, `macos`, `slow`, `release`.
- **CI:** the macOS jobs run on a self-hosted runner, which is the
  maintainer's own Mac, short of disk space.
  - The installers workflow cleans up `build`, `dist` and `.venv-x86_64`
    afterwards.
  - Don't add steps that open windows on its screen, which is why
    pluginval runs with `--skip-gui-tests`.
  - Fork pull requests run on Windows only.
  - `outside-prs.yml` comments on and closes pull requests from anyone who
    isn't the owner, a member or a collaborator (a solo project; see
    `.github/CONTRIBUTING.md`).
- **User-facing text** (the UI, `docs/user-guide.md`, the release notes) is
  for musicians:
  - Use plain words, and the same terms everywhere: version, branch, park,
    milestone, stage, song check.
  - **Little to read in the window.** Show only what the next step needs;
    the why, options and edge cases go in the help line (`use:help`, from
    `lib/hint.svelte.ts`: shown along the window's foot, like Live's Info
    View), a tooltip for a short name or value, a fold, or a **How?**
    (`HowLink`) to the guide. A message is one line; one main button per
    dialog. Every window test fails when a line goes over 15 words or a
    dialog over 40 (`ui/src/test-words.ts`).
  - Don't use "commit", which only the CLI says.
  - The guide is in four parts (Start here, How to, Reference, How it
    works). Each How-to section follows one pattern: when you'd do it,
    before you start, numbered steps, "You should see…", "If…", and
    "You can now…".
  - Button names in the guide must match `ui/src/lib/*.svelte` word for
    word.
  - The wiki's guide pages are generated by `scripts/guide_wiki.py`; don't
    edit them in the wiki.
- **Accessibility:** `.github/ACCESSIBILITY.md` says what the window does
  for screen readers, the keyboard and large text, and its known gaps. A
  window change keeps the axe tests (`a11y.svelte.test.ts`) passing, and
  updates that file when it closes a gap or adds one.
- **Privacy:** nothing is sent anywhere unless the user turns it on
  (Notion, actions, the update check). Keep `docs/privacy.md` in step with
  any new connection. The problem report (`server/report.py`) scrubs the
  home folder, user name, tokens and emails.
- **Skills:** `/release` (`.claude/skills/release`) cuts a release. It
  covers the changelog, the guide, the README and this file, the tag, the draft release,
  publishing and the wiki, and asks before each outward step. `/tech-debt`
  audits and fixes debt. `/live-test` builds a test installer
  (`build_engine.py --test-build`: About says "test <commit>") and tries
  the features in Live 12 with computer use: all, `new` (since the last
  release), or one area.
- **A new feature gets a line in `.claude/skills/live-test/features.md`**
  (its steps in Live and what you should see), in the same change.
- **Before a UI change is built, check the design with `/frontend-design`:**
  a new screen, dialog, control or layout, or a change to how one looks or
  works, goes through it first, to see that it's viable for musicians and
  fits the window (low to read, one main button). Say what it suggested
  and what you're taking from it. Fixing a word or a bug in the UI doesn't
  need it.
- **After any code change, review it before it's done:** run
  `/security-review` and `/code-review` on the branch, fix what they find
  (or say why not), and say what they found. Docs-only changes (the guide,
  the README, skills) don't need them.
