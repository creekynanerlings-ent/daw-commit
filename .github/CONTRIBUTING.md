# Contributing

Thanks for wanting to help with DAW Commit.

## Reporting a problem or an idea

Anyone can open an issue, and these are always welcome:

- [Something isn't working](https://github.com/creekynanerlings-ent/daw-commit/issues/new?template=bug_report.yml):
  a bug in the plug-in, its engine or an installer.
- [Something is hard to use](https://github.com/creekynanerlings-ent/daw-commit/issues/new?template=accessibility.yml)
  with a screen reader, the keyboard or a display setting. See
  [Accessibility](ACCESSIBILITY.md).
- An idea, or a question about how to do something: [open a blank
  issue](https://github.com/creekynanerlings-ent/daw-commit/issues/new).
  The [User Guide](../docs/user-guide.md) may already answer it.

Security problems go privately, not in an issue: see the
[security policy](../SECURITY.md).

Everyone taking part, in issues or on the team, follows the
[code of conduct](CODE_OF_CONDUCT.md).

## Changing the code

DAW Commit is a solo project: it isn't taking contributions to the code
right now, and pull requests from outside will be closed with a link to
this page. That isn't a judgement on the work. It keeps one clear idea of
how DAW Commit is built, and keeps it compatible with R3V.

There may be room for team members later. If you'd like to be considered,
**email [creekynanerlings@gmail.com](mailto:creekynanerlings@gmail.com)**
with a little about yourself, what you'd like to work on, and your GitHub
username. There's no promise of a place, but every email is read.

## If you join the team

- **Set up and test** as in the README's
  [Development](../README.md#development) section. `CLAUDE.md` lists every
  command and the rules that aren't obvious, such as matching Go's JSON
  byte for byte, the one place the version lives, and committing the built
  page after a change to `ui/`.
- **Work on a branch** from `main`, and open a pull request. Its template
  has a checklist of what to check. Every pull
  request that changes code runs the full CI (the Mac and Windows tests,
  R3V's own tests, both plug-in builds and pluginval). A pull request that
  changes only documents runs CodeQL only.
- **Write for musicians** in anything they read (the window, the user
  guide, the release notes): plain words, and the same terms everywhere
  (version, branch, park, milestone, stage, project check). Button names in
  the guide match the window's word for word.
- **Keep it accessible:** a change to the window keeps the accessibility
  tests passing, and updates [ACCESSIBILITY.md](ACCESSIBILITY.md) if it
  closes a gap or opens one.
- **Keep it private:** nothing is sent anywhere unless the musician turns
  it on. A new connection is added to [the privacy note](../docs/privacy.md).

By contributing, you agree your work is released under the project's
[Apache 2.0 license](../LICENSE).
