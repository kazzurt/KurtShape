#!/bin/bash
# Install the pinned upstream bundle privately in this checkout.
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")" && pwd -P)
[[ $(uname -s) == Darwin ]] || { echo "Run this setup on macOS." >&2; exit 1; }
arch=$(uname -m)
case "$arch" in
    arm64) digest=071343b4abb70492b75c973f41eaf1d2528f9b9c7ea018d22a4f46ae14d27ac0 ;;
    x86_64) digest=e173d0dcf47a5166b59cbb33adccf54cd751eb9ceaa2c86486230d0d079648c1 ;;
    *) echo "Unsupported Mac architecture: $arch" >&2; exit 1 ;;
esac
engine="$root/runtime/freecad-1.1.4-macos-$arch"
mkdir -p "$engine" "$root/projects" "$root/runtime/installation-check"

install_bundle() (
    stage=$(mktemp -d "$engine/install.XXXXXX")
    mounted=false
    cleanup() {
        if $mounted && ! hdiutil detach "$stage/volume"; then
            # Spotlight can briefly hold the read-only image open after ditto.
            sleep 2
            hdiutil detach "$stage/volume" || hdiutil detach -force "$stage/volume" || return 1
        fi
        rm -rf "$stage"
    }
    trap cleanup EXIT
    asset="FreeCAD_1.1.4-macOS-$arch-py311.dmg"
    curl --fail --location --retry 3 --retry-all-errors --connect-timeout 30 --output "$stage/$asset" \
        "https://github.com/FreeCAD/FreeCAD/releases/download/1.1.4/$asset"
    (cd "$stage" && echo "$digest  $asset" | shasum -a 256 --check)
    mkdir "$stage/volume"
    # The pinned SHA-256 above already covers the entire image.
    hdiutil attach -readonly -noverify -nobrowse -noautoopen -mountpoint "$stage/volume" "$stage/$asset"
    mounted=true
    ditto "$stage/volume/FreeCAD.app" "$stage/FreeCAD.app"
    [[ -x "$stage/FreeCAD.app/Contents/Resources/bin/freecad" ]]
    [[ -x "$stage/FreeCAD.app/Contents/Resources/bin/python" ]]
    # The staging folder is on the destination filesystem. Publish the complete
    # bundle under its final name, including when two setup processes overlap.
    mv -n "$stage/FreeCAD.app" "$engine/" || [[ -x "$engine/FreeCAD.app/Contents/Resources/bin/freecad" ]]
)

if [[ ! -d "$engine/FreeCAD.app" ]]; then install_bundle; fi
session=$(mktemp -d "$root/runtime/installation-check/macos.XXXXXX")
KURTSHAPE_SESSION_DIR="$session" "$root/KurtShape.command" --python \
    "$root/tools/installation_smoke.py" --report "$session/evidence/installation.json"
echo "Setup passed. Open KurtShape.command to start the app."
