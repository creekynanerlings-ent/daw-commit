# Security

## Reporting a problem

Please don't report security problems in a public issue. Use GitHub's
private reporting instead: on this repository's **Security** tab, choose
**Report a vulnerability**. Only the maintainer sees the report.

Say what's affected (the plug-in, the engine, an installer, the Notion
connection), how to make it happen, and what someone could do with it.
You'll get an answer within a week.

## What counts

- Anything that lets another program or web page use the engine (it
  listens on `127.0.0.1` and needs a secret for every call).
- Anything that reads the Notion key, or sends song data somewhere the user
  didn't choose.
- Anything that lets a song's files run code, or write outside the project
  folder.

## Supported versions

Only the latest release gets fixes.
