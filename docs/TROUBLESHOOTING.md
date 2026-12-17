# Troubleshooting

**Start here:** `./km-radar doctor`. It checks Python, your files, Claude Code and its
sign-in, internet access, the schedule and failing sources. Each problem comes with a fix.

Other places to look:

- `./km-radar status`: last run and failing sources
- `./km-radar logs`: today's log (`logs/YYYY-MM-DD.log`)
- `logs/scheduler.log` (macOS) or `journalctl --user -u km-radar.service -n 50` (Linux):
  output from scheduled runs
- `logs/items-YYYY-MM-DD.json`: exactly what was fetched and sent to Claude

**Nothing is lost when a run fails.** Items are only marked as read after a digest is
written, so the next successful run picks them up, as long as they are newer than
`fetch.max_age_days`.

## Messages and fixes

### "Claude Code is not signed in, or its login expired"
Open a terminal, run `claude`, sign in if asked, then type `/exit`. Then run `./km-radar run`
to catch up, or wait for tomorrow.

### "Claude Code was not found"
- Check that it is installed: `command -v claude`.
- If it is installed but the schedule can't find it, put that path in `config.yaml`:
  `claude: { bin: /full/path/to/claude }`.
- Installed with npm? Node.js must be findable too. `./km-radar doctor` shows whether
  Claude Code starts.

### "Could not start Claude Code (... node ...)"
An npm-installed Claude Code needs `node`. KM Radar adds Homebrew, nvm, volta and fnm
locations to the search path. If your Node is somewhere else, set `claude.bin` to the
`claude` path. Its folder and its real target's folder are added to the search path too.
Or switch to Claude Code's native installer, which needs no Node.

### "This Claude Code is too old for KM Radar"
Run `claude update`.

### "Claude hit a usage or rate limit"
Nothing was lost, and the next run includes the items. If this happens often, use a
smaller model (`claude.model: haiku`) or fewer sources.

### "Claude Code did not finish within N minutes"
Usually a temporary slowdown. If it keeps happening, raise `claude.timeout_minutes`, or
lower `fetch.summary_chars` and `fetch.arxiv_max_results` so the input is smaller.

### "Claude Code could not reach its service (network or proxy problem)"
On a company network, Claude Code probably needs your proxy or CA settings. Scheduled
runs don't see your shell profile, so copy them into `claude.env`. See
[CONFIGURATION](CONFIGURATION.md#company-networks).

### "No network connection when the radar ran"
The computer was offline at run time, for example on Wi-Fi that wasn't connected yet
after waking up. It tries again at the next scheduled run, or you can run
`./km-radar run` now. Offline runs don't count against sources' health.

### "Every source failed (first error: ...)"
Something general is wrong, but it isn't a missing network. Run `./km-radar sources`. If
every source shows a certificate error, see the next section.

### "SSL certificate could not be verified"
Your network inspects HTTPS traffic with a company root certificate. Ask IT for the root
certificate as a `.pem` file and set `fetch.ca_bundle: /path/to/root.pem`. On a Mac you
can export it from **Keychain Access** (System Roots or your login keychain): select it,
then **File**, then **Export**, as `.pem`. On a personal Mac with python.org's Python, the
built-in certifi fallback normally handles this already.

### "<source> has failed N runs in a row ... The feed may have moved"
Run `./km-radar sources` to see the error, then:

| Error | Meaning | Fix |
|---|---|---|
| `HTTP 404: page not found` | The feed moved or was removed | Find the new feed URL on the site, or delete the source |
| `HTTP 403: refused the request` | The site blocks scripts, or now needs a login | Delete the source, or use a `watch:` entry on another page |
| `response was not a valid RSS/Atom feed` | The URL now returns a web page (redirect, login, cookie wall) | Find the real feed URL |
| `HTTP 406` / `429` on arXiv | arXiv is rate-limiting | Raise `fetch.arxiv_spacing_seconds`; it usually clears up the next day |
| `timed out` | The site is slow | Raise `fetch.request_timeout` if it keeps happening |

### "config.yaml has problems" / "sources.yaml is not valid YAML (line N)"
YAML is picky about indentation. Use spaces, never tabs, and put a space after every
colon. Every `- name:` in a list must line up. `./km-radar doctor` names the problem, and
`templates/` has known-good examples.

### "focus.md is missing" / "sources.yaml is missing"
Run `./install.sh`. It recreates missing files from `templates/` and leaves existing ones
alone.

### "The mail tool '...' is not available to Claude Code"
- Check that the connector is connected for the account Claude Code is signed in with
  (claude.ai, then **Settings**, then **Connectors**).
- Check the exact tool name: in `claude`, type `/mcp`.
- Connectors can need reauthorizing from time to time. Open claude.ai and check the
  connector's status.

### "WARNING: the email step addressed ... (expected only ...)" or "tried to use other tools"
KM Radar checks what Claude actually did during the email step. This warning means it did
something other than send one email to you. The likely cause is text in a fetched article
that was written to manipulate AI assistants. Check your Sent folder, and consider
`delivery.email.enabled: false` for a while. If you can, open an issue with the day's
`logs/items-YYYY-MM-DD.json`.

### "Another KM Radar run is already in progress"
Two runs overlapped, for example a manual `run` while the schedule fired. The second one
exits harmlessly.

## Schedule problems

### Works by hand, but the schedule never produces a digest
1. `./km-radar status`: is the schedule on, and does it point at **this** folder? Moved
   the folder? Run `./km-radar schedule on` again.
2. Read `logs/scheduler.log` (macOS) or `journalctl --user -u km-radar.service` (Linux).
3. **macOS "Operation not permitted":** the folder is in Documents, Desktop, Downloads or
   iCloud Drive. Move it to `~/km-radar` and run `./km-radar schedule on` again. The
   alternative is to give `/bin/bash` Full Disk Access in **System Settings**, then
   **Privacy & Security**, but moving the folder is simpler and safer.
4. **Works by hand, fails on schedule:** compare your shell's proxy, CA and Bedrock
   variables with `claude.env` (see above).
5. **Linux, logged out:** user timers only run while you're logged in, unless you run
   `loginctl enable-linger $USER`.

### The run happens at the wrong time
`schedule.time` is local time. After changing it, run `./km-radar schedule on`. A Mac that
was asleep runs the job when it wakes. One that was shut down skips that day.

### macOS: no notification appears
On the first run, macOS may ask whether "Script Editor" (which shows `osascript`
notifications) may send notifications. Allow it in **System Settings**, then
**Notifications**. Notifications don't appear while a Focus mode is on.

### Linux: no notification appears
Install `notify-send` (package `libnotify-bin` on Debian/Ubuntu). Scheduled runs show
notifications only when the systemd user session can reach your desktop session, which
is normal on GNOME and KDE.

## Starting fresh

- Forget everything seen and start over: delete `state/`. The next run is treated as a
  first run, within `fetch.max_age_days`.
- Reset one setting file: delete it and run `./install.sh`.
