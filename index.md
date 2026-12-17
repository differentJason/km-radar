---
title: Home
nav_order: 1
permalink: /
---

<div class="kr-hero">
  <div>
    <div class="kr-eyebrow">// daily signal, not news</div>
    <h1>KM Radar</h1>
    <p class="kr-lede">A morning digest of knowledge-management, docs-tooling and context-engineering news, filtered for <em>your</em> work by Claude Code. It runs on your Mac or Linux machine and reads public sources only.</p>
    <div class="kr-actions">
      <a class="btn btn-primary" href="{{ '/docs/INSTALL.html' | relative_url }}">Get started →</a>
      <a class="btn btn-outline" href="https://github.com/differentJason/km-radar">View on GitHub</a>
    </div>
  </div>
  <div class="kr-scope" aria-hidden="true">
    <span class="kr-blip" style="top:30%;left:62%;animation-delay:.3s"></span>
    <span class="kr-blip amber" style="top:64%;left:70%;animation-delay:1.1s"></span>
    <span class="kr-blip" style="top:70%;left:28%;animation-delay:2.2s"></span>
    <span class="kr-blip" style="top:24%;left:30%;animation-delay:3.1s"></span>
  </div>
</div>

<div class="kr-cards">
  <div class="kr-card">
    <div class="kr-card-tag">01 / FETCH</div>
    <div class="kr-card-title">~30 public sources</div>
    <p>Blogs, release feeds, arXiv, feedless pages and watched pages. Anything already seen is dropped.</p>
  </div>
  <div class="kr-card">
    <div class="kr-card-tag">02 / TRIAGE</div>
    <div class="kr-card-title">Your focus lens</div>
    <p>Claude sorts each item against a short <code>focus.md</code> that you write once: <b>ACT</b>, <b>WATCH</b> or skip.</p>
  </div>
  <div class="kr-card">
    <div class="kr-card-tag">03 / DELIVER</div>
    <div class="kr-card-title">Every morning</div>
    <p>Saved as markdown, with a desktop notification and, optionally, an email from your own mailbox.</p>
  </div>
</div>

## What lands in your morning

<div class="kr-terminal">
  <div class="kr-terminal-bar"><i></i><i></i><i></i><span>digests/2026-12-17.md &nbsp;·&nbsp; example, shortened</span></div>
<pre class="kr-terminal-body"><span class="h"># KM Radar -- 2026-12-17</span>

<span class="h">## Deep-dive (15 min)</span>
<span class="h">How an AI assistant is taking the first pass at Backstage support questions</span>
<span class="link">https://backstage.io/blog/2026/12/15/ai-assistant-backstage-support</span>
<span class="dim">Why:</span> the one item this week about an assistant answering questions from
Backstage-ecosystem documentation. Read it for how answer quality is measured.

<span class="h">## Items</span>
<span class="h">### Backstage v1.58.0 -- </span><span class="watch">WATCH</span>
<span class="link">https://github.com/backstage/backstage/releases/tag/v1.58.0</span>
<span class="dim">For us:</span> backend plumbing only; check the full notes for TechDocs changes.

<span class="h">### Glean developer changelog changed -- </span><span class="act">ACT</span>
<span class="dim">Try:</span> re-run the retrieval golden set against the new search parameters.

<span class="dim">---
7 items skipped. Most were point releases with no docs angle.</span></pre>
</div>

## Quick start

```bash
git clone https://github.com/differentJason/km-radar.git ~/km-radar
cd ~/km-radar
./install.sh          # private Python env, your config files, optional daily schedule
./km-radar test       # a test digest now; nothing is marked as read
```

Then tell it what matters to you in `focus.md` ([Tuning](docs/TUNING.md)) and turn on
the daily run with `./km-radar schedule on`.

**Or let Claude Code do the setup.** Run `claude` and paste:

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

## Commands

| Command | What it does |
|---|---|
| `./km-radar test` | Make a test digest now. Nothing is marked as read, no email. |
| `./km-radar run` | Make today's real digest (what the schedule runs). |
| `./km-radar latest` | Show the newest digest (`--open` opens it). |
| `./km-radar doctor` | Check everything and explain how to fix each problem. |
| `./km-radar sources` | Test every source. |
| `./km-radar status` | Last run, schedule, failing sources. |
| `./km-radar schedule on` / `off` | Daily run on or off. |

## Requirements

- macOS or Linux
- [Claude Code](https://docs.claude.com/en/docs/claude-code), installed and signed in
- Python 3.9+

It needs no server, no cloud account and no API key. Each day with new items makes one
Claude call, and empty days cost nothing. See [How it works](docs/HOW-IT-WORKS.md) for what
leaves your computer, and how feed content is kept away from tools.
