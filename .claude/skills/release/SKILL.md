---
name: release
description: Cuts a DAW Commit release end to end - checks main is green, suggests the next version from the commits, bumps it, writes CHANGELOG.md with release notes musicians can read, brings the user guide, its screenshots, README and CLAUDE.md up to date, opens and lands a release PR, tags it, waits for the release workflow to build the macOS and Windows installers into a draft GitHub Release, publishes it, and updates the wiki from the guide. Use when the user asks to release, cut or ship a version, publish installers, or bump the version for a release.
disable-model-invocation: true
---

# Release DAW Commit

A release is: a version number, notes in `CHANGELOG.md`, the user guide,
README and `CLAUDE.md` brought up to date, a tag `v<version>` on `main`, a GitHub Release
with the two installers, and the wiki made again from the guide. Pushing the tag
runs `.github/workflows/release.yml`, which builds the installers (through
`installers.yml`, the same build CI runs) and makes a **draft** release from
the version's `CHANGELOG.md` section. Nothing is public until step 8.

## Rules

- **Ask before every outward step**, each on its own: pushing the release
  branch and opening the PR (5), merging it (5), pushing the tag (6),
  publishing (8), and pushing the wiki (9). A yes covers that step only. Ask in a paragraph of its own
  that names the action and its target, e.g. "Push the tag v0.2.0 to GitHub?
  That starts the release build."
- The version is written in **one place**: `__version__` in
  `src/dawcommit/__init__.py`. pyproject, the plug-in's CMake and both
  installers read it from there. Never edit a version anywhere else
  (`ui/package.json`'s version isn't used: leave it).
- If any step fails, stop. Say which step, what failed (with the output),
  and how to go on. Never delete or move a tag, or delete a release,
  without a yes for that.
- The notes are for musicians first. They read them on the release page
  before downloading.

## 1. Preflight (read only)

Run these and stop at the first that fails, saying why:

```sh
git switch main && git fetch origin --tags
git status --porcelain            # must be empty
git rev-parse HEAD origin/main    # must be the same commit
gh auth status
gh run list --commit "$(git rev-parse HEAD)" --workflow ci --json conclusion,status,url
time uv run pytest -m release -n auto   # the slow stress tests: left out of CI, run before every release
uv run python scripts/guide_wiki.py --check   # the user guide's links and pictures, for the wiki (step 9)
```

If the guide check fails, the wiki couldn't be made after publishing: fix
`docs/user-guide.md` first (a link to a heading that isn't there, a missing
picture, a picture without alt text).

Offer a live test before going on: "Run /live-test new first, to try
what's changed since the last release in Live?" (it builds a test
installer and needs Live and the user). On a yes, run it, and come back
here when it passes; on a no, say in the notes' draft that it wasn't run.

The slow stress tests (marked `release`: a big song and a big Notion) run
only before a release: here, and again in the release workflow before it
builds the installers. Say how long they took. If one fails, stop: show the
failure, and don't release until it's fixed.

The latest `ci` run for `HEAD` must have `conclusion: success`. If it's still
running, offer to wait (`gh run watch <id>`). If it failed, see which jobs
and steps did:

```sh
gh run view <id> --json jobs --jq '.jobs[] | {name, conclusion, steps: [.steps[] | select(.conclusion != "success" and .conclusion != "skipped") | .name]}'
```

- Jobs **cancelled with no step run** (often all the macOS ones, at the
  15-minute mark) mean no runner picked them up: nothing is wrong with the
  code. Say so, and ask: "Re-run the jobs that didn't finish in the CI run
  for <commit>?" On a yes, `gh run rerun <id> --failed`, then
  `gh run watch <id> --exit-status`.
- A step that failed is a real failure: stop, show `gh run view <id>
  --log-failed`, and link the run. Don't release until it's fixed.

## 2. What changed

```sh
last=$(git describe --tags --abbrev=0 --match 'v*' 2>/dev/null)   # empty: first release
git log --no-merges --format='%h %s%n%b' ${last:+$last..}HEAD
git diff --stat ${last:+$last..}HEAD
```

Sort the changes, reading the diffs where a message is unclear:

- **For musicians**: what someone using the plug-in in Live can now do,
  or no longer runs into.
- **Added / Changed / Fixed**: the same, for developers.
- **Compatibility**: a change to `R3V_COMPATIBLE` (in `__init__.py`) or to
  `FORMAT` (`src/dawcommit/store/manifest.py`) means projects or versions
  read or write differently. Always call that out.
- **Internal** (tests, CI, refactors, docs for developers): one line in
  total, or leave it out.

## 3. Pick the version

Semver, while the version is 0.x:

- **minor** (0.1.0 -> 0.2.0): any new feature, or a compatibility change.
- **patch** (0.1.0 -> 0.1.1): only fixes.
- **major**: only when the user asks for it.

On the first release (no `v*` tag yet), suggest the current `__version__`
as is. Check that `git tag -l v<version>` is empty.

Ask with AskUserQuestion: the suggested version first, marked
(Recommended), with the reason in one line ("new features: Undo, Backup");
the other bump second. The user can type another.

## 4. Write the release (local only)

```sh
git switch -c release/v<version>
```

1. Set `__version__ = "<version>"` in `src/dawcommit/__init__.py` (skip if
   it already is).
2. Add the section at the **top** of `CHANGELOG.md`, below the title. Make
   the file if it's missing, starting with `# Changelog` and one line saying
   newest first. The heading must be exactly `## <version> - <YYYY-MM-DD>`
   (today): `scripts/release_notes.py` and the release workflow find the
   notes by it.

   ```markdown
   ## 0.2.0 - 2026-12-22

   ### For musicians
   - You can now take back what one version changed, without losing what came after (Undo in History).
   - Fixed: the plug-in no longer asks you to save twice when you switch branches.

   ### Added
   - `dcm undo` and the History tab's Undo button (with a preview).

   ### Changed
   - ...

   ### Fixed
   - ...

   ### Compatibility
   - Reads and writes R3V 0.3.0 projects (unchanged).

   ### Privacy
   - Nothing new is sent anywhere. (Or, when a release adds a connection:
     what goes where, and that it's off until turned on. Keep
     `docs/privacy.md` in step.)

   ### Installing
   Download **DAW Commit 0.2.0.pkg** (Mac, Apple Silicon or Intel, macOS 11
   or later) or **DAW Commit 0.2.0 Setup.exe** (Windows) below, quit Live,
   and run it. The installers aren't signed
   yet: on a Mac, right-click the file and choose Open; on Windows, choose
   More info, then Run anyway. Then in Live, Settings > Plug-Ins > Rescan.
   ```

   - **For musicians** comes first: plain words, no code names or command
     flags, what it means in Live. Use the words the user guide uses
     (version, branch, park, project check).
   - Leave out a heading that would be empty. Keep **Compatibility**,
     **Privacy** and **Installing** always.
3. **Bring the user guide up to date** (`docs/user-guide.md`). It's for
   musicians, and the wiki is made from it in step 9.
   - Change every installer name with a version (e.g.
     `DAW Commit 0.1.0.pkg`) to the new version.
   - For each **For musicians** line in the notes, find where the guide
     covers it, and update it. If nothing covers it, add it:
     - A new thing to do gets a section in **Part 2: How to**, with its
       entry in the Contents list. Use the pattern the other sections use:
       one sentence on when you'd do it, what you need before starting,
       numbered steps with one action each, "You should see…" after the
       key steps, "If…" next to the step where it can go wrong, and
       "**You can now**…".
     - A new button, menu item, label, setting, message or limit also goes
       in **Part 3: Reference** (The window, Settings, Problems and
       messages, Limits).
     - A new idea gets a few lines in **Part 4: How it works**.
     - Anything that can't be undone is flagged before the step.
   - Check button, menu and message names against the UI's code
     (`ui/src/lib/*.svelte`), word for word. If something can't be
     checked, mark it `[CHECK: question]` and tell the user.
   - A changed screen gets a new screenshot in the next step. Every
     picture has alt text that says what it shows.
   - Fixes that change what the guide says (a step that's no longer
     needed, a message that's gone) are updated too. Remove anything the
     release takes away.
   - Keep the guide's words: version, branch, park, milestone, stage,
     project check. Don't use "simply", "just", "easy" or "obviously".
4. **Retake the screenshots the release changed** (`docs/images/`).
   - **Find them:** list the files the release changed under `ui/src/`
     (`git diff --stat <last>..HEAD -- ui/src`), and for each picture the
     guide or README uses (`grep -o "images/[^)]*" docs/user-guide.md
     README.md`), decide whether its screen changed: a button, a word, a
     tab, a layout. Also check each picture's alt text still says what's on
     screen. When unsure, retake it.
   - **The window's screenshots** (every picture but `live-*.png`) are taken
     from the built page in a headless browser, by a script you write in
     the scratchpad (screenshot scripts aren't kept in the repo):
     - Rebuild the page first (`cd ui && npm run build`).
     - Make demo songs in the scratchpad: Live projects named like the
       guide's (*Midnight Drive*, *Night Bus*), from the sets in
       `upstream/r3v/testdata/live`, with a few versions, tags, tasks and a
       branch saved with `dcm`, as each picture needs. Never use the
       user's own songs.
     - Run `dcm serve` with `DCM_CONFIG_DIR` and `R3V_AUTHOR=Sam` pointing
       at the scratchpad, so it never touches the user's settings, Notion
       key or project list. Stop it when done.
     - Open the page with Playwright (`uv run --with playwright python …`)
       as the plug-in shows it: `?view=plugin`, a 900 × 620 window at 2×
       (so the files are 1800 × 1240, like the others), dark unless the
       picture is of the light window. Stub what needs Live or the
       internet (`/api/live`, the problem report, Notion) with made-up
       data, never this computer's own.
     - Mark what the reader should find with the same red box as the
       other pictures (2 px, `#ff2e63`, rounded), and nothing else.
     - Save over the old file under the same name, so links keep working,
       then look at each new picture before using it.
   - **Pictures of Live itself** (`live-*.png`) need Live on screen, so
     they need computer use and the user's OK. Ask: "Open Live with a demo
     song and retake <names>? You'd keep your hands off the mouse for a few
     minutes." Without a yes, leave the old picture and put
     `[Screenshot: what it should show]` under it.
   - Each picture that couldn't be retaken gets a `[Screenshot: …]` note,
     listed for the user at the end of this step.
5. **Bring the README up to date** (`README.md`).
   - **For musicians** at the top: what it does, the platforms (Mac
     Apple Silicon or Intel, Windows), and the links to the guide's four
     parts. Change it if the release changes any of these, or if the
     guide's part headings change.
   - **For developers**: add new `dcm` commands and options to **Use**,
     and update what **The app** and **Inside Live** say the window has
     (its tabs and ⋯ menu), and **Development** if building or testing
     changed.
   - Check every link in it to the guide still finds its heading
     (`docs/user-guide.md#...`).
6. **Bring `CLAUDE.md` up to date.** It's read at the start of every
   Claude Code session in this repo, so a wrong command or rule there
   misleads every later session. Read it against what the release changed:
   - **Commands:** a new or renamed script, test marker, build step or
     option (compare `scripts/`, `pyproject.toml`'s pytest markers,
     `ui/package.json`'s scripts, and the CI workflows). Run any command
     you change to check it works.
   - **Architecture:** a new module or package in `src/dawcommit`, a new
     part of the server, the page or the plug-in, or a change in how they
     talk to each other.
   - **Rules that aren't obvious:** a new compatibility rule, setting,
     connection (keep the Privacy line in step with `docs/privacy.md`),
     test helper, CI runner constraint or skill.
   - Remove anything the release took away. Keep it short: only what a
     reader can't quickly find in the code. If nothing changed, leave it.
7. Check the notes, the guide and the README come out right, and run the
   checks:

   ```sh
   uv run python scripts/release_notes.py <version>
   uv run python scripts/guide_wiki.py --check   # the guide's links and pictures
   uv run ruff check src tests scripts
   uv run mypy
   uv run pytest -n auto
   ```

Show the user the diff (`git diff --stat`, then the guide's, the README's
and CLAUDE.md's changes in full), the retaken pictures, and the notes, and list any `[CHECK]` and
`[Screenshot]` items left in the guide.

## 5. Release PR (ask first)

Ask: "Commit this, push the branch release/v<version> to GitHub, and open a
pull request for it?"

```sh
git add -A && git commit -m "Release <version>"   # plus this session's attribution lines
git push -u origin release/v<version>
gh pr create --base main --title "Release <version>" --body-file <(uv run python scripts/release_notes.py <version>)
gh pr checks --watch
```

When the checks pass, ask the user to merge the PR, or offer to: "Merge the
pull request Release <version> into main (squash)?" Only on a yes:
`gh pr merge --squash --delete-branch`. If checks fail, stop and show which.

## 6. Tag (ask first)

```sh
git switch main && git pull --ff-only
grep -n '__version__' src/dawcommit/__init__.py   # must show <version>
```

Ask: "Push the tag v<version> to GitHub? That starts the release build
(about 15 minutes) and makes a draft release, not a public one."

```sh
git tag -a v<version> -m "DAW Commit <version>"
git push origin v<version>
```

## 7. Wait for the draft

```sh
gh run list --workflow release --branch v<version> --limit 1 --json databaseId,url
gh run watch <id> --exit-status
gh release view v<version> --json isDraft,assets,body,url
```

The draft must have both `DAW Commit <version>.pkg` and `DAW Commit
<version> Setup.exe`, and the notes. Give the user the draft's URL so they
can look (and, if they like, download and try the installers first).

If the run fails: show the failing job's log (`gh run view <id>
--log-failed`). A fix means a new commit on main; then the tag must point at
it. Ask before deleting the tag (`git push origin :refs/tags/v<version>` and
`git tag -d v<version>`), then tag again (step 6). A partly made draft
release is deleted only with a yes (`gh release delete v<version>`).

## 8. Publish (ask first)

Ask: "Publish the release DAW Commit <version>? It becomes public on
GitHub and people can download the installers."

```sh
gh release edit v<version> --draft=false --latest
gh release view v<version> --json url
```

Report the release's URL.

## 9. Update the wiki (ask first)

The wiki's user guide pages are made from `docs/user-guide.md`, as
released (their pictures come from `docs/images` on main).

```sh
w=<scratchpad>/wiki-v<version>
git clone -q https://github.com/creekynanerlings-ent/daw-commit.wiki.git "$w"
git switch main && git pull --ff-only
uv run python scripts/guide_wiki.py "$w"   # says what it added, changed and removed
git -C "$w" status --short && git -C "$w" diff --stat
```

- Nothing changed? Say so and skip the push.
- The script makes only the user guide's pages and the sidebar's
  "For musicians" list. Look for other pages (Home, FAQ, the developer
  pages) that link to a page it removed:
  `grep -l "](<removed page>" "$w"/*.md`, and fix them by hand.
- Show the user the list of added, changed and removed pages.

Ask: "Push the updated wiki pages to GitHub? The wiki is public."

```sh
git -C "$w" add -A
git -C "$w" commit -m "User guide for <version>"   # plus this session's attribution lines
git -C "$w" push
```

Report the wiki's URL (https://github.com/creekynanerlings-ent/daw-commit/wiki),
and what's left (e.g. delete the local `release/v<version>` branch if it's
still there).
