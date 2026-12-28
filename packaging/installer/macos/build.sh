#!/bin/bash
# build.sh BUNDLE_DIR arm64|x64 VERSION OUT_PKG
#
# Set APP_IDENTITY, INSTALLER_IDENTITY and NOTARY_PROFILE to sign, notarize and
# staple. With none of them the package is unsigned and must not be published.
set -euo pipefail
[[ $# == 4 ]] || { sed -n '2p' "$0" >&2; exit 2; }
bundle=$1 arch=$2 version=$3 out=$4
[[ $arch == arm64 || $arch == x64 ]] || { echo "unknown processor: $arch" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)

given=0
for name in APP_IDENTITY INSTALLER_IDENTITY NOTARY_PROFILE; do
  [[ -n ${!name:-} ]] && given=$((given + 1))
done
if [[ $given != 0 && $given != 3 ]]; then
  echo "set all of APP_IDENTITY, INSTALLER_IDENTITY and NOTARY_PROFILE, or none" >&2
  exit 2
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
engine="$work/root/Library/Application Support/doxxx"
mkdir -p "$engine" "$work/root/Applications" "$work/scripts"
ditto "$bundle" "$engine"
install -m 755 "$here/Uninstall doxxx.command" "$work/root/Applications/"
install -m 755 "$here"/scripts/* "$work/scripts/"

if [[ $given == 3 ]]; then
  # Libraries first, then programs, so nothing signed is changed afterwards.
  while IFS= read -r -d '' file; do
    [[ $(file -b "$file") == *Mach-O* ]] || continue
    if [[ $(file -b "$file") == *executable* ]]; then printf '1%s\0' "$file"; else printf '0%s\0' "$file"; fi
  done < <(find "$engine" -type f -print0) | sort -z | while IFS= read -r -d '' entry; do
    codesign --force --timestamp --options runtime --sign "$APP_IDENTITY" "${entry:1}"
  done
fi

pkgbuild --quiet --root "$work/root" --scripts "$work/scripts" --install-location / \
  --identifier xyz.legitbiz.doxxx.engine --version "$version" "$work/engine.pkg"
sed -e "s/@ARCH@/$arch/" -e "s/@VERSION@/$version/" "$here/distribution.xml" > "$work/distribution.xml"

sign=()
[[ $given == 3 ]] && sign=(--sign "$INSTALLER_IDENTITY" --timestamp)
mkdir -p "$(dirname "$out")"
productbuild --quiet --distribution "$work/distribution.xml" --resources "$here/resources" \
  --package-path "$work" ${sign[@]+"${sign[@]}"} "$out"

if [[ $given == 3 ]]; then
  xcrun notarytool submit "$out" --keychain-profile "$NOTARY_PROFILE" --wait
  xcrun stapler staple "$out"
fi
echo "$out"
