# Configuration

All settings are in `config.yaml`. The installer creates it from
`templates/config.example.yaml`, with every setting commented. Every setting is
optional: delete a line, or the whole file, and the default below applies.

After editing, run `./km-radar doctor`. It catches typos ("unknown setting
'claude.modle'"), wrong types ("'digest.max_items' should be a whole number") and YAML
syntax errors, with the line number.

## All settings

| Setting | Default | What it does |
|---|---|---|
| `claude.bin` | `auto` | Path to Claude Code. `auto` searches PATH plus the usual install locations (`~/.local/bin`, `~/.claude/local`, Homebrew, npm-global, nvm, volta), so it also works under the scheduler's bare PATH. |
| `claude.model` | `sonnet` | Model for the digest and email steps: `sonnet`, `opus` (more nuanced, slower, costs more) or `haiku` (cheapest; weaker triage). A full model ID works too. |
| `claude.timeout_minutes` | `10` | Stop a Claude call that runs longer than this. Nothing is lost; the next run retries. |
| `claude.env` | `{}` | Extra environment variables for Claude Code. See [company networks](#company-networks). |
| `schedule.time` | `"06:30"` | Daily run time, 24-hour, local time. Run `./km-radar schedule on` after changing it. |
| `files.focus` | `focus.md` | Your focus lens. You can keep several and switch between them here. |
| `files.sources` | `sources.yaml` | Your source list. |
| `fetch.max_age_days` | `3` | Skip feed items older than this. This also limits what the very first run shows. |
| `fetch.summary_chars` | `700` | How much of each item's summary Claude reads. More is more context and more tokens. |
| `fetch.arxiv_spacing_seconds` | `8` | Pause between arXiv queries. arXiv rejects fast bursts with HTTP 406. Don't go below 5. |
| `fetch.arxiv_max_results` | `15` | Newest papers per arXiv query. |
| `fetch.request_timeout` | `20` | Seconds before giving up on a slow site, for this run only. |
| `fetch.warn_after_failures` | `3` | After this many failed runs in a row, the digest says a source needs attention. |
| `fetch.proxy` | `""` | HTTP(S) proxy for fetching feeds, e.g. `http://proxy.example.com:8080`. |
| `fetch.ca_bundle` | `""` | Path to a `.pem` root certificate, for networks that inspect HTTPS. |
| `digest.max_items` | `8` | The most items in one digest. |
| `digest.deep_dive` | `true` | Start with one "worth reading in full" pick. |
| `digest.skip_empty_days` | `true` | On days with nothing new: no Claude call, no notification, no email. A one-line file is still written. |
| `delivery.notify` | `true` | Desktop notification when the digest is ready or something needs attention (macOS Notification Center; `notify-send` on Linux). |
| `delivery.open` | `false` | Open the digest file after each run. |
| `delivery.email.enabled` | `false` | Email the digest. See [Email](#email). |
| `delivery.email.to` | `""` | One address. |
| `delivery.email.tool` | `""` | The mail connector's send tool name. |
| `delivery.email.format` | `html` | `html` (formatted) or `text` (plain; markdown symbols show as-is). |
| `delivery.email.subject` | `KM Radar {date}` | `{date}` becomes today's date. |
| `retention.logs_days` | `30` | Delete run logs older than this. `0` keeps them forever. Digests are never deleted. |

Environment variable for one-off debugging: `KM_RADAR_CLAUDE_BIN=/path/to/claude ./km-radar test`.

## Email

KM Radar has no mail server of its own. It asks Claude Code to send the digest through a
**mail connector on your Claude account**, so the email comes from your own mailbox.

1. Connect a mail connector to your Claude account. For Gmail: claude.ai, then
   **Settings**, then **Connectors**, then **Gmail**. Your organization may offer others,
   such as Microsoft 365.
2. Find the exact name of its send tool. In a terminal, run `claude`, type `/mcp`, and
   open the connector to see its tools. Or ask: *"What is the exact tool name you would
   use to send an email?"* For the claude.ai Gmail connector it is
   `mcp__claude_ai_Gmail__send_message`.
3. In `config.yaml`:

   ```yaml
   delivery:
     email:
       enabled: true
       to: you@example.com
       tool: mcp__claude_ai_Gmail__send_message
   ```

4. Test it: `./km-radar run`. This is a real run, so today's items get marked as read. To
   repeat the run without sending email, use `./km-radar run --no-email`.

**Safety checks.** The email step gets only that one tool. KM Radar checks what Claude
*actually did*: which tool calls it made and to whom. It does not rely on what Claude
says. If any address other than `to` appears, or any other tool is used, you get a
warning notification. Details are in [HOW-IT-WORKS](HOW-IT-WORKS.md#security).

If email fails, the digest is still saved in `digests/`, and you get a notification that
says why.

No mail connector? Leave email off and use `delivery.notify` and `delivery.open`. You can
also point a mail rule or a synced folder (Dropbox, OneDrive) at `digests/`.

## Company networks

Scheduled runs **don't see the environment variables set in your shell profile**
(`.zshrc`, `.bashrc`). If something works when you run `./km-radar test` yourself but fails
on schedule, this is the usual cause. `./km-radar doctor` lists the relevant variables your
shell sets.

**Fetching feeds** (Python):

```yaml
fetch:
  proxy: http://proxy.example.com:8080
  ca_bundle: ~/certs/company-root.pem   # only if HTTPS is inspected ("certificate verify failed")
```

**Claude Code** (Node.js) uses its own variables. Copy what your shell sets into `claude.env`:

```yaml
claude:
  env:
    HTTPS_PROXY: http://proxy.example.com:8080
    NODE_EXTRA_CA_CERTS: ~/certs/company-root.pem
    # Claude Code through Amazon Bedrock or Google Vertex:
    CLAUDE_CODE_USE_BEDROCK: "1"
    AWS_PROFILE: my-profile
    AWS_REGION: us-east-1
```

Don't put API keys or tokens in `config.yaml`, because it is a plain text file. Claude
Code's normal sign-in, or an AWS profile, is the safer route.

## Several lenses

Point `files.focus` at a different file to switch lenses, for example `focus-evals.md`.
To run two different digests, clone the repo into two folders. Each needs its own
schedule: launchd and systemd use one job name per user, so give the second clone its own
cron line instead (see INSTALL.md).
