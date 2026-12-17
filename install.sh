#!/usr/bin/env bash
# KM Radar installer for macOS and Linux. Safe to run again at any time: it never
# overwrites your config.yaml, sources.yaml or focus.md.
#
#   ./install.sh                 interactive
#   ./install.sh --yes           also turn on the daily schedule without asking
#   ./install.sh --no-schedule   install only; turn the schedule on later
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"
SCHEDULE=ask
for arg in "$@"; do
  case "$arg" in
    --yes|-y) SCHEDULE=yes ;;
    --no-schedule) SCHEDULE=no ;;
    -h|--help) sed -n 2,8p "$0"; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 1 ;;
  esac
done

say()  { printf '\n==> %s\n' "$*"; }
die()  { printf '\nProblem: %s\n' "$*" >&2; exit 1; }

say "Checking Python"
PYTHON=""
for cand in python3.13 python3.12 python3.11 python3.10 python3.9 python3; do
  if command -v "$cand" >/dev/null 2>&1 && "$cand" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
    PYTHON="$(command -v "$cand")"; break
  fi
done
if [ -z "$PYTHON" ]; then
  if [ "$(uname -s)" = Darwin ]; then
    die "Python 3.9 or newer was not found. Run 'xcode-select --install' (installs Apple's python3),
or install Python from https://www.python.org/downloads/ or with Homebrew ('brew install python'),
then run ./install.sh again."
  fi
  die "Python 3.9 or newer was not found. Install it with your package manager (e.g. 'sudo apt install python3 python3-venv'), then run ./install.sh again."
fi
echo "Using $PYTHON ($("$PYTHON" --version 2>&1))"

say "Creating a private Python environment in .venv (does not touch your system Python)"
if [ ! -x .venv/bin/python ]; then
  "$PYTHON" -m venv .venv 2>/dev/null || die "Could not create a virtual environment.
On Debian/Ubuntu run 'sudo apt install python3-venv', then run ./install.sh again."
fi
if ! .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt; then
  die "Installing Python packages failed (see the message above).
On a company network you may need your internal package mirror, for example:
  PIP_INDEX_URL=https://your-mirror/simple ./install.sh
or a proxy:  HTTPS_PROXY=http://proxy.example.com:8080 ./install.sh"
fi
echo "Packages installed: $(tr '\n' ' ' < requirements.txt)"

say "Creating your personal files (existing ones are kept)"
copy_once() {
  if [ -e "$2" ]; then echo "  kept     $2"; else cp "$1" "$2"; echo "  created  $2"; fi
}
copy_once templates/config.example.yaml config.yaml
copy_once templates/sources.example.yaml sources.yaml
copy_once templates/focus.example.md focus.md
mkdir -p digests logs state

say "Looking for Claude Code"
CLAUDE_FOUND="$(.venv/bin/python -c 'import sys; sys.path.insert(0, "lib"); import radar; c, _ = radar.load_config(strict=False); print(radar.find_claude(c) or "")' 2>/dev/null || true)"
if [ -n "$CLAUDE_FOUND" ]; then
  echo "Found: $CLAUDE_FOUND"
else
  echo "Claude Code was not found. Install it first: https://docs.claude.com/en/docs/claude-code"
  echo "(then run 'claude' once to sign in). KM Radar will find it automatically afterwards."
fi

say "Checking the setup"
./km-radar doctor --no-claude || true

if [ "$SCHEDULE" = ask ]; then
  if [ -t 0 ]; then
    TIME="$(.venv/bin/python lib/radar.py get schedule.time 2>/dev/null || echo 06:30)"
    printf '\nTurn on the daily run at %s? (change the time in config.yaml) [Y/n] ' "$TIME"
    read -r answer || answer=n
    case "$answer" in [nN]*) SCHEDULE=no ;; *) SCHEDULE=yes ;; esac
  else
    SCHEDULE=no
  fi
fi
if [ "$SCHEDULE" = yes ]; then
  say "Turning on the daily schedule"
  ./km-radar schedule on
fi

cat <<NEXT

Installed in $DIR

Next steps:
  1. Tell it what matters to you: edit focus.md (replace the TODO lines),
     or ask Claude Code: "Interview me and rewrite focus.md for KM Radar".
  2. Make a test digest:      ./km-radar test
  3. Check everything:        ./km-radar doctor
$( [ "$SCHEDULE" = yes ] || echo "  4. Turn on the daily run:   ./km-radar schedule on" )

All commands: ./km-radar help      Docs: docs/
NEXT
