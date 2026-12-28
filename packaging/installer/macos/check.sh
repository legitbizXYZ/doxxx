#!/bin/bash
# check.sh PKG VERSION: install for the current user, use it, upgrade, uninstall.
# For CI runners: it replaces this account's bridge registration.
set -euo pipefail
[[ ${CI:-} == true ]] || { echo "runs only on CI: it changes this account's browser setup" >&2; exit 2; }
pkg=$1 version=$2
here=$(cd "$(dirname "$0")" && pwd)
support="$HOME/Library/Application Support"
engine="$support/doxxx"
manifest="$support/Google/Chrome/NativeMessagingHosts/com.doxxx.bridge.json"
mkdir -p "$support/Google/Chrome" "$HOME/.config/doxxx"
echo keep > "$HOME/.config/doxxx/keep"

installer -pkg "$pkg" -target CurrentUserHomeDirectory
grep -qF "$engine/doxxx-bridge" "$manifest"
python3 "$here/../smoke.py" "$engine/doxxx-bridge" --version "$version"

touch "$engine/python/stale"
installer -pkg "$pkg" -target CurrentUserHomeDirectory
[[ ! -e "$engine/python/stale" ]] || { echo "upgrade left old files" >&2; exit 1; }

"$HOME/Applications/Uninstall doxxx.command"
for gone in "$engine" "$manifest" "$HOME/Applications/Uninstall doxxx.command"; do
  [[ ! -e $gone ]] || { echo "uninstall left $gone" >&2; exit 1; }
done
[[ -e "$HOME/.config/doxxx/keep" ]]
echo "ok: install, upgrade and uninstall"
