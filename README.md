# KM Radar

**Docs site: https://differentjason.github.io/km-radar/**

A daily digest of what's new in knowledge management, docs tooling and context engineering,
filtered for **you** by Claude.

Every morning KM Radar reads about 30 public sources (blogs, release feeds, arXiv, pages
with no feed) and drops everything you've already seen. Claude Code then sorts what's left
against a short description of your work that you write once (`focus.md`). You get back a
handful of items, each marked:

- **ACT**: you could try something about this in about 30 minutes; the experiment is included.
- **WATCH**: likely to matter soon; nothing to do yet.

Everything else is skipped and only counted.

The digest is saved as a markdown file. You can also get a desktop notification, an email,
or both.

- Runs on **macOS and Linux**, on your own computer, on a schedule.
- Needs **Claude Code** (signed in) and **Python 3.9+**. No server, no cloud account, no API key.
- Reads **public sources only**. Nothing from your computer or your employer is sent anywhere.

## What a digest looks like

```markdown
# KM Radar -- 2026-12-17

## Deep-dive (15 min)
**How an AI assistant is taking the first pass at Backstage support questions**
https://backstage.io/blog/2026/12/15/ai-assistant-backstage-support
**Why:** The only item this week about an AI assistant answering questions from
Backstage-ecosystem documentation. ...

## Items
### Backstage v1.58.0 -- WATCH
https://github.com/backstage/backstage/releases/tag/v1.58.0
Breaking backend logging change ...
**For us:** No TechDocs or search changes in the visible notes; ...

---
7 items skipped. Most were point releases and general agent papers with no docs angle.
```

## Quick start

```bash
git clone https://github.com/differentJason/km-radar.git ~/km-radar
cd ~/km-radar
./install.sh
```

Then:

1. **Tell it what matters to you.** Edit `focus.md` and replace the TODO lines. This is the
   most important step. To start from a worked example, copy
   `examples/focus-techdocs-glean.md` over it.
2. **Make a test digest:** `./km-radar test`. It takes a minute or two and marks nothing
   as read, so you can run it as often as you like.
3. **Turn on the daily run**, if the installer didn't already: `./km-radar schedule on`
   (06:30 by default).

On a Mac, clone into your home folder (for example `~/km-radar`), **not** into Documents,
Desktop or iCloud Drive. macOS blocks scheduled jobs from reading those folders.

Full instructions: [docs/INSTALL.md](docs/INSTALL.md)

### Or let Claude Code set it up

Open a terminal, run `claude`, and paste this:

```text
Install KM Radar for me from https://github.com/differentJason/km-radar:
1. Clone it to ~/km-radar (not inside Documents/Desktop/iCloud) and run ./install.sh --no-schedule.
2. Read docs/TUNING.md, then interview me (5-8 short questions) about my role, the tools
   my content lives in, what I want to hear about, what to ignore, and where I can run
   small experiments. Rewrite focus.md from my answers. Keep it under 60 lines.
3. Run ./km-radar test and show me the digest. Ask if it looks right, and adjust
   focus.md or sources.yaml if I want changes.
4. Run ./km-radar doctor and fix anything it flags.
5. Ask me what time I want it to run, set schedule.time in config.yaml, then run
   ./km-radar schedule on.
```

## Everyday commands

| Command | What it does |
|---|---|
| `./km-radar test` | Make a test digest now. Nothing is marked as read, no email. |
| `./km-radar run` | Make today's real digest now (what the schedule runs). |
| `./km-radar latest` | Show the newest digest. Add `--open` to open it in your default app. |
| `./km-radar doctor` | Check everything and explain how to fix each problem. |
| `./km-radar sources` | Test every source and show which ones are failing. |
| `./km-radar status` | Last run, schedule, failing sources. |
| `./km-radar logs` | Today's log. |
| `./km-radar schedule on` / `off` | Turn the daily run on or off. Run `on` again after changing the time. |

## Your three files

| File | What it is | Guide |
|---|---|---|
| `focus.md` | What matters to you, what to ignore, what experiments you can run. **The main tuning knob.** | [TUNING](docs/TUNING.md) |
| `sources.yaml` | What to read: feeds, arXiv queries, blogs with no feed, watched pages. | [TUNING](docs/TUNING.md#sources) |
| `config.yaml` | Schedule, model, email, limits. Every setting is commented. | [CONFIGURATION](docs/CONFIGURATION.md) |

All three are yours. `git pull` never overwrites them, because they are created from
`templates/` once and ignored by git.

## Docs

- [INSTALL](docs/INSTALL.md): install, update, move and uninstall on macOS and Linux
- [CONFIGURATION](docs/CONFIGURATION.md): every setting, plus email and company-network setup
- [TUNING](docs/TUNING.md): getting a useful digest (focus lens and sources)
- [TROUBLESHOOTING](docs/TROUBLESHOOTING.md): every message KM Radar can show, and the fix
- [HOW IT WORKS](docs/HOW-IT-WORKS.md): the pipeline, the files it keeps, cost, and security

## Cost

Each day with new items makes **one** Claude call with a few thousand tokens of input on
the default model (Sonnet), plus one more if email is on. Days with nothing new make no
call at all. It counts against your normal Claude Code plan or API usage.

## Status

Used daily on Linux since September 2026. On macOS, CI runs the installer, every test,
a full run against the real feeds (with a stand-in for Claude), and turning the launchd
schedule on and off. What CI can't show is a real signed-in Claude Code on a Mac, the
06:30 job firing on its own, or a notification appearing on screen. If something is off
there, `./km-radar doctor` and [TROUBLESHOOTING](docs/TROUBLESHOOTING.md) should point
at it.
Issues and pull requests are welcome.

MIT license.
