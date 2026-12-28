#!/bin/sh
# Remove the doxxx engine that the browser extension uses.
set -eu
engine="$HOME/Library/Application Support/doxxx"

if [ ! -e "$engine/doxxx-bridge" ] && [ ! -d "$engine/python" ]; then
  echo "No doxxx engine found in $engine. Nothing was removed."
  exit 1
fi

# A damaged engine must still be removable. The entry it leaves behind points at
# nothing, so the browser just reports the engine as missing.
"$engine/doxxx-bridge" uninstall ||
  echo "The engine is damaged and couldn't disconnect from your browsers. Removing it anyway."
# ps escapes accented folder names outside a UTF-8 locale.
LC_ALL=en_US.UTF-8 /bin/ps -axo pid=,comm= | while read -r pid program; do
  case $program in
    "$engine"/python/*) kill "$pid" 2>/dev/null || true ;;
  esac
done
rm -rf "$engine/python" "$engine/doxxx-bridge"
# Leaves the folder in place if anything else is in it.
rmdir "$engine" 2>/dev/null || true
pkgutil --volume "$HOME" --forget xyz.legitbiz.doxxx.engine >/dev/null 2>&1 || true

echo
echo "doxxx is uninstalled. Your settings (~/.config/doxxx) and saved reports were kept."
echo "You can close this window."
rm -f "$0"
