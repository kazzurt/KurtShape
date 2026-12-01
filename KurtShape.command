#!/bin/bash
# Finder and Terminal entry point; --python runs scripts with the same native modules.
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")" && pwd -P)
bundle="$root/runtime/freecad-1.1.4-macos-$(uname -m)/FreeCAD.app"
prefix="$bundle/Contents/Resources"
[[ -x "$prefix/bin/python" && -x "$prefix/bin/freecad" ]] || {
    echo "Install the Mac runtime first: $root/setup-macos.sh" >&2; exit 1;
}
export KURTSHAPE_ROOT="$root"
export KURTSHAPE_SESSION_DIR="${KURTSHAPE_SESSION_DIR:-$root/runtime}"
export FREECAD_USER_HOME="$KURTSHAPE_SESSION_DIR/user-data"
unset FREECAD_USER_DATA FREECAD_USER_TEMP
export APPDATA="$KURTSHAPE_SESSION_DIR/appdata" LOCALAPPDATA="$KURTSHAPE_SESSION_DIR/localappdata"
export TEMP="$KURTSHAPE_SESSION_DIR/temporary" TMP="$KURTSHAPE_SESSION_DIR/temporary"
mkdir -p "$FREECAD_USER_HOME" "$TEMP" "$APPDATA" "$LOCALAPPDATA"
# The official .app contains a relocated conda prefix. Use its interpreter, Qt plugins,
# and FreeCAD modules for the interface and every Python worker it spawns.
export PREFIX="$prefix" PYTHONHOME="$prefix"
export PYTHONPATH="$prefix/lib:$prefix/Mod:$root/src"
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
export QT_PLUGIN_PATH="$prefix/lib/qt6/plugins"
export SSL_CERT_FILE="$prefix/ssl/cacert.pem"

if [[ ${1:-} == --python ]]; then
    shift
    # Python prefers TMPDIR over TEMP. Allow each isolated modeling session to
    # select TEMP before native modules import; GUI sockets use the macOS temp dir.
    unset TMPDIR
    exec "$prefix/bin/python" -B "$@"
fi
if (( $# > 1 )); then echo "Usage: KurtShape.command [project.FCStd]" >&2; exit 2; fi
exec "$prefix/bin/python" -B "$root/tools/launch_macos.py" "$@"
