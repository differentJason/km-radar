# How it works

```
sources.yaml ──► fetch ──► new items ──► claude -p (focus.md + lib/prompt.md) ──► digests/DATE.md
                   │                                                                   │
                   └── state/ (seen links, page baselines,                             ├─► notification
                       watched-page fingerprints, source health)                       ├─► open file
                                                                                       └─► email (optional)
```

1. **Fetch** (`lib/fetch.py`). Every source is read with plain HTTPS requests. Items
   already in `state/seen.json`, or older than `fetch.max_age_days`, are dropped, and
   `keywords:` filters are applied. Failures are recorded per source and never stop the run.
2. **Triage** (`lib/radar.py`). The fixed instructions (`lib/prompt.md`), your focus lens
   and the new items, as JSON, go to `claude -p` as one prompt. Claude returns the digest
   as markdown.
3. **Archive.** The digest is written to `digests/YYYY-MM-DD.md`, with a footer listing any
   failing sources. KM Radar adds that footer itself; Claude doesn't write it. Only now is
   the state saved, which is why a failed run loses nothing.
4. **Deliver.** A notification, optionally opening the file, and optionally an email,
   which is a second, separate `claude -p` call.

Days with no new items skip step 2 entirely.

## Files

| Path | In git? | What |
|---|---|---|
| `km-radar` | yes | The command. A small bash wrapper around `lib/radar.py`. |
| `install.sh` | yes | Installer. |
| `lib/fetch.py` | yes | Fetching, parsing, state. |
| `lib/radar.py` | yes | Config, Claude calls, delivery, doctor. |
| `lib/prompt.md` | yes | Output format and rules given to Claude. Change this only if you want a different digest format. |
| `templates/` | yes | Starting copies of your three files. |
| `scheduler/` | yes | launchd and systemd templates, filled in by `schedule on`. |
| `config.yaml`, `sources.yaml`, `focus.md` | **no** | Yours. |
| `digests/` | **no** | Every digest. `grep -ri "zensical" digests/` searches them all. |
| `state/seen.json` | **no** | Links already shown. |
| `state/baselines.json` | **no** | Feedless pages already recorded. |
| `state/watch.json` | **no** | Fingerprints of watched pages and issues. |
| `state/source-health.json` | **no** | Failures in a row per source. |
| `logs/` | **no** | Run logs and fetched items, pruned after `retention.logs_days`. |

## What leaves your computer

- **HTTPS requests to the sources** in `sources.yaml`, with the user agent
  `km-radar/1.0 (+https://github.com/differentJason/km-radar)`.
- **One prompt to Claude** (through Claude Code) on days with new items: `lib/prompt.md`,
  your `focus.md`, and the fetched public items. No other files are read or sent.
- **Optionally, one email** through your own mail connector, to the address you set.

## Security

Feed content is untrusted. Any web page could contain text written to manipulate an AI
assistant ("prompt injection"). KM Radar is built so that such text can at most affect
the wording of your own digest:

- **The triage call has no tools.** `claude -p --tools "" --strict-mcp-config` means no
  file access, shell, web access or MCP servers. It runs in an empty temporary folder, and
  the prompt marks the items as untrusted data.
- **The email call has exactly one tool**, the configured mail tool, and no built-in
  tools. KM Radar reads Claude's actual tool calls from its `stream-json` output. If it
  used any other tool, sent more than one email, or put any address other than yours in
  any field except the subject and body, the run is flagged and you get a warning
  notification.
- **HTML email is defanged.** Raw HTML from feeds is escaped, so it shows as text. Only
  `http(s)` and `mailto` links are kept, and images are removed, so there are no tracking
  pixels.
- **Feed XML is parsed with defusedxml**, which blocks XML bomb and external-entity attacks.
  Links that aren't `http(s)` are dropped at fetch time.

## Cost

Each digest is one Claude call. A typical day is 10-30 new items, about 4-10k tokens in
and 1k out. Email adds a call about the size of the digest. Empty days cost nothing. The
model is set with `claude.model`.

## Design choices

- **Python for logic, bash only for the wrapper.** Real timeouts, the same behaviour on
  macOS and Linux, and no dependence on GNU tools or on macOS's bash 3.2 quirks.
- **The focus lens is separate from the output format.** Users tune what matters without
  being able to break the format.
- **Deterministic footer.** Failing sources are reported by the program, not by Claude, so
  they are never dropped or misreported.
- **State is saved after the digest is written,** atomically, so a crash never corrupts it.
