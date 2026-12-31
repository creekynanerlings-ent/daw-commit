<!--
DAW Commit is a solo project and isn't taking code contributions right now:
a pull request from outside the team is closed with a link to
.github/CONTRIBUTING.md. To report a problem, open an issue instead.
-->

## What this changes

<!-- What a musician would notice, in plain words. Then, briefly, how. -->

## How it was checked

<!-- Tests added or run, and anything checked by hand (in Live, on Windows, in a browser). -->

## Checklist

Tick what applies, and leave out what doesn't.

- [ ] Tests pass: `uv run pytest -n auto`, `uv run ruff check src tests scripts`, `uv run mypy`
- [ ] A change to `ui/`: `npm test` and `npm run check` pass, and the built page is rebuilt and committed (`npm run build`)
- [ ] A change to what the window or the engine does: the browser tests pass (`npm run e2e`), with a test for a new flow
- [ ] Anything stored is still byte for byte what R3V writes (`gojson.py`, `goconv.py`), and `tests/golden/formats.json` isn't edited by hand
- [ ] The version is changed only in `__version__`, and only in a release
- [ ] Words musicians read (the window, the user guide, the release notes) are plain and use the usual terms; button names in the guide match the window
- [ ] The user guide and its screenshots are updated for any change to the window
- [ ] Accessibility: the axe tests pass, and `.github/ACCESSIBILITY.md` is updated if a gap opens or closes
- [ ] Privacy: nothing new is sent anywhere unless the musician turns it on, and `docs/privacy.md` says what goes where
- [ ] `CLAUDE.md` is updated if a command, module or rule changed
