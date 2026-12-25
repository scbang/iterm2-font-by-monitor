#!/bin/sh
# install.sh               install or update
# install.sh --uninstall   remove the script; your settings file is kept
# Run from a checkout, or on its own to download the latest release.
set -eu
dir="$HOME/Library/Application Support/iTerm2/Scripts/AutoLaunch"
target="$dir/font_by_monitor.py"

case "${1:-}" in
    --uninstall)
        rm -f "$target" "$dir/font_by_monitor.log"
        echo "Removed. Restart iTerm2 to stop the running script."
        exit 0
        ;;
    "") ;;
    *) echo "usage: install.sh [--uninstall]" >&2; exit 2 ;;
esac

mkdir -p "$dir"
new=$(mktemp "$dir/.font_by_monitor.XXXXXX")
trap 'rm -f "$new"' EXIT
here=$(dirname "$0")
if [ -f "$here/font_by_monitor.py" ] && [ -f "$here/install.sh" ]; then
    cp "$here/font_by_monitor.py" "$new"
else
    curl -fsSL -o "$new" https://github.com/scbang/iterm2-font-by-monitor/releases/latest/download/font_by_monitor.py
fi
grep -q '^__version__ = ' "$new" || { echo "The downloaded file is not the script." >&2; exit 1; }
chmod 644 "$new"
mv "$new" "$target"
echo "Installed $(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$target")."

if [ "$(defaults read com.googlecode.iterm2 EnableAPIServer 2>/dev/null)" != 1 ]; then
    echo "Turn on iTerm2 > Settings > General > Magic > Enable Python API."
fi
echo "Restart iTerm2 to start it. If it was already running, it has reloaded itself."
