# Install

## What you need

| | macOS | Linux |
|---|---|---|
| **Claude Code**, installed and signed in | [install guide](https://docs.claude.com/en/docs/claude-code). After installing, run `claude` once and sign in. | same |
| **Python 3.9 or newer** | Usually present. If not, `xcode-select --install`, `brew install python`, or python.org | `sudo apt install python3 python3-venv` (or your distro's equivalent) |
| **git** | Comes with the Xcode command line tools | `sudo apt install git` |

To check: `claude --version`, `python3 --version`, `git --version`.

## Install

```bash
git clone https://github.com/differentJason/km-radar.git ~/km-radar
cd ~/km-radar
./install.sh
```

The installer:

1. Finds a Python 3.9+ and creates a private environment in `.venv`. It installs four
   small packages there (PyYAML, defusedxml, certifi, Markdown) and does not touch your
   system Python.
2. Creates your personal files from `templates/`: `config.yaml`, `sources.yaml` and
   `focus.md`. It never overwrites existing ones.
3. Finds Claude Code, including the npm, Homebrew, native and nvm install locations.
4. Runs `./km-radar doctor`.
5. Asks whether to turn on the daily run.

Options: `./install.sh --yes` turns the schedule on without asking, and
`./install.sh --no-schedule` skips it. You can run the installer again at any time. It
also repairs a broken `.venv`.

### macOS: where to put the folder

Clone into your **home folder**, for example `~/km-radar`. macOS privacy protection stops
scheduled background jobs from reading **Documents**, **Desktop**, **Downloads** and
**iCloud Drive**. The schedule would fail with "Operation not permitted", even though
`./km-radar test` works when you run it yourself. `./km-radar schedule on` warns you if
the folder is in one of those places.

### Company networks

If `./install.sh` fails while installing packages, point pip at your company's package
mirror or proxy for the install:

```bash
PIP_INDEX_URL=https://your-internal-mirror/simple ./install.sh
# or
HTTPS_PROXY=http://proxy.example.com:8080 ./install.sh
```

For fetching feeds and running Claude through a proxy, see
[CONFIGURATION: company networks](CONFIGURATION.md#company-networks).

Check that a tool like this is allowed under your company's AI and software policies before
you use it on a work computer. KM Radar only reads public websites and sends nothing from
your computer anywhere. It does use Claude Code, and it installs Python packages from PyPI.

## First run

```bash
# 1. Describe what matters to you (see TUNING.md), or start from the example:
cp examples/focus-techdocs-glean.md focus.md
# 2. Make a test digest:
./km-radar test
```

The first run records the links already on each feedless blog and the current state of
each watched page, without reporting them. From the second run on, you only see what's new.

## The schedule

`./km-radar schedule on` installs a daily job at `schedule.time` from `config.yaml`
(default 06:30).

- **macOS:** a launchd agent, `~/Library/LaunchAgents/com.km-radar.digest.plist`. If the
  Mac is asleep at that time, the job runs when it wakes. If the Mac is shut down, the run
  is skipped until the next day. Output goes to `logs/scheduler.log`.
- **Linux:** a systemd user timer, `~/.config/systemd/user/km-radar.timer`, with
  `Persistent=true`, so a missed run happens after the next boot or login. Check it with
  `systemctl --user list-timers km-radar.timer`. A user timer only runs while you are
  logged in. To run while logged out, use `loginctl enable-linger $USER`.
- **No systemd** (some containers or WSL setups): `schedule on` prints a `crontab` line to
  add yourself.

To change the time: edit `schedule.time` in `config.yaml`, then run `./km-radar schedule on`
again. To stop it: `./km-radar schedule off`.

## Update

```bash
cd ~/km-radar
git pull
./install.sh --no-schedule   # picks up any new Python packages
./km-radar schedule on       # only if the update notes mention scheduler changes
```

Your `config.yaml`, `sources.yaml`, `focus.md`, digests and state are not tracked by git,
so a pull never touches them. New settings get sensible defaults. To see what's new, compare
your file with the template: `diff config.yaml templates/config.example.yaml`.

## Move the folder

The schedule points at the folder's full path. After moving the folder, run
`./km-radar schedule on` from the new location. `./km-radar doctor` flags a schedule that
points at an old location.

## Uninstall

```bash
cd ~/km-radar
./km-radar uninstall          # turns the schedule off
cd ~ && rm -rf ~/km-radar     # deletes everything, digests included. Copy digests/ first if you want them.
```
