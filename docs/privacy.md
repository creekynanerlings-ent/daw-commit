# What DAW Commit sends where

DAW Commit keeps your versions on your own computer, in a hidden `.r3v`
folder inside each song's project folder. It has no account, no
analytics, and sends nothing to the people who make it.

It only connects to the internet for the things below, and each of them
is off until you turn it on.

## Notion (only if you connect it)

When a song is linked to Notion, DAW Commit sends Notion:

- the song's name, when it makes the song's page (it asks first);
- the song's tasks: their text, stage, and whether they're done;
- for each version you save, its title and its one-line summary, as a
  comment on the song's page (you can turn this off);
- if you turn it on, the song's Status, when you tag a milestone.

It never sends your sets, samples, audio, or the rest of your project
folder. It goes straight from your computer to Notion (`mcp.notion.com`,
or `api.notion.com` with a personal access token). The key Notion gives
DAW Commit is kept in `notion-key.json` in DAW Commit's settings folder,
which only your user can read. **Disconnect Notion** deletes it and takes
the key back from Notion. Notion's own privacy policy covers what Notion
does with it.

## Actions (only the ones you add)

Under **Export… → Advanced**, you can have DAW Commit send what happens in
a song (a version saved, a milestone, a task) to a web address you give,
or run a script of yours. It sends to that address only, and only what
[docs/data-format.md](data-format.md) describes for that event. The
actions are kept in your settings on your computer, not in the song.

## New-version check (only if you tick it)

With **Tell me when a new version is out** ticked (⋯ → **About and
help…**), DAW Commit asks GitHub for the latest release at most once a
day. That request says nothing about you or your songs; GitHub sees your
computer's internet address, as with any web page.

## Problem reports (only when you paste one)

**Make a problem report** (⋯ → **About and help…**) shows a short text:
which DAW Commit, which computer and which Live, whether Notion is
connected, whether Live's log could be read (to find your song), and the
end of the engine's log. Your home folder, user name,
keys, tokens and email addresses are taken out first. Nothing is sent:
you copy it, read it, and paste it where you choose, such as a GitHub
issue, which is public.

## On your computer

- Settings: `~/Library/Application Support/DAW Commit` (Mac),
  `%APPDATA%\DAW Commit` (Windows).
- The engine's log: `~/Library/Logs/DAW Commit/engine.log` (Mac),
  `%LOCALAPPDATA%\DAW Commit\engine.log` (Windows).
- To find the song you add the plug-in to, DAW Commit reads the end of
  Live's own log (`Log.txt` in Live's preferences folder), which says where
  the songs Live opened are. It's read only on your computer; nothing from
  it is kept or sent, and the problem report says only whether it was found.
- The engine answers only on your own computer (`127.0.0.1`), and only to
  the plug-in and windows that have its secret.
