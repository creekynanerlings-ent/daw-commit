# Accessibility

DAW Commit is for musicians, and that includes musicians who use a screen
reader, only the keyboard, large text, or particular display settings. We
want every part of the plug-in's window to work for them. Our aim is
[WCAG 2.2](https://www.w3.org/TR/WCAG22/) level AA for the window.

## What works today

- **The keyboard does everything the mouse does.** The arrow keys move
  between the tabs and between choices (such as yours or theirs in a
  merge), Home and End go to the first and last, and Alt+↑/↓ moves a task.
  On a tab, Alt+←/→ moves the tab itself, and a screen reader hears where
  it went ("Changes moved to 2 of 4"), so the tab order can be changed
  without dragging.
  When a dialog opens, the keyboard goes into it and stays there, Esc
  closes it, and the keyboard goes back to where it was.
- **Messages are read out.** A screen reader announces what a step did
  ("Saved"), and errors are announced at once. Errors stay on screen until
  you close them, so you have time to read them.
- **Listening works without the mouse.** The player's play button, its
  position slider (which says "1:05 of 3:20") and A / B are ordinary
  controls, and Find when it broke says each step's question out loud.
- **Few words on screen, the rest on demand.** What a control does shows
  in the help line along the window's foot when you point at it or reach
  it with Tab, and a screen reader hears the same words as the control's
  description. A line of text with more to say is in the Tab order too,
  and a button that's turned off says why in a tooltip. Tests fail when a line goes over 15 words or a dialog over
  40 (`ui/src/test-words.ts`).
- **Text follows your computer's text size,** and the window rearranges
  itself when it's small or the text is large.
- **Colours are easy to read.** Text and controls meet WCAG AA contrast in
  both the dark and the light window, and the window can follow your
  computer's dark or light setting (**⋯ → Window**).
- **A typeface made to be read easily:** Atkinson Hyperlegible Next,
  from the Braille Institute, whose letters and numbers can't be mistaken
  for each other (l, I and 1; 0 and O). It's built in, so it works offline.
- **Row buttons are dimmed, never hidden:** a task's or a file's buttons
  are grey until you point at the row or Tab to it, and the grey still meets
  the contrast rule.
- **Less motion** when your computer asks for reduced motion.
- **The user guide's pictures** all have alt text that says what they show.
- **Checked automatically:** an accessibility check (axe) runs in the tests
  on every tab, the ⋯ menu, the dialogs, a version's tracks and the player.
  In real browsers (WebKit, which the Mac plug-in uses, and Chromium, which
  Windows' uses) it also checks colour contrast on each of those screens,
  in dark and in light, and that the smallest window, with text at 200%,
  cuts nothing off sideways (`ui/e2e/a11y.spec.ts`, on every change).

## What isn't there yet

We'd rather tell you than have you find out:

- **No one who uses a screen reader every day has tested it yet,** with
  VoiceOver on a Mac or NVDA on Windows. The checks above catch a lot, but
  not everything.
- **The player's waveform is only a picture.** A screen reader hears the
  position and the time, but not where the loud parts are.
- **Windows' high-contrast themes** aren't handled: the window keeps its
  own colours.
- **The first "Starting…" page** the plug-in shows, before the window
  loads, hasn't been checked.
- **Live's own windows**, such as the Plug-Ins list, the device's wrench
  and the "Save changes?" question, are Ableton's, not ours.
- **The help line's words reach a screen reader as a description**
  (`aria-description`). VoiceOver and NVDA read it, but some older screen
  readers don't: they hear only the control's name.
- **A few steps in the user guide** point at a picture. The words say what
  to do, but some say it more clearly with the picture.

## Tell us when something is hard to use

[Open an accessibility issue](https://github.com/creekynanerlings-ent/daw-commit/issues/new?template=accessibility.yml)
and say what you use (a screen reader, the keyboard only, zoom, a display
setting), what you tried, and what happened. We treat these as bugs, not
wishes, and you'll get an answer within two weeks.

If you'd rather not post in public, use the same form and leave out any
details you don't want to share: we'll ask for what we need.

## How we keep to it

- Each change to the window keeps the automatic accessibility check
  passing, and new screens get the same contrast check in dark and light.
- Each release checks the screens it changed, and the release notes say
  when accessibility gets better or a gap is closed.
