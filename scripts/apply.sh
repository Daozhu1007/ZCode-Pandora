#!/bin/sh
# Apply ZCode Pandora 1.4.4 Alpha to a ZCode v4.0.0 install (macOS / Linux / Git Bash).
#
#   ./scripts/apply.sh "/Applications/ZCode.app"
#   ./scripts/apply.sh "$HOME/Applications/ZCode.app"
#   ./scripts/apply.sh /opt/ZCode
#   ./scripts/apply.sh "$HOME/.zcode/server"      # remote-asset layout
#
# Accepts an app bundle, a directory containing `resources/`, or a runtime root
# that holds `glm/<platform>/zcode.cjs`.
set -eu

repo_root=$(cd "$(dirname "$0")/.." && pwd)
expected="7bbcdd185fd67df33a57a07a2bc7653c41bd0bd52e1db1af4584100c00884276"

if [ $# -lt 1 ]; then
    echo "usage: $0 <ZCode.app | install-dir | runtime-root>" >&2
    exit 2
fi

arg=$1

if command -v shasum >/dev/null 2>&1; then
    sha() { shasum -a 256 "$1" | awk '{print $1}'; }
else
    sha() { sha256sum "$1" | awk '{print $1}'; }
fi

repo_engine="$repo_root/engine/zcode.cjs"
if [ "$(sha "$repo_engine")" != "$expected" ]; then
    echo "repo engine hash mismatch" >&2
    exit 4
fi

# Locate the engine. Order: bundle/dir layout first, then the platform-scoped
# remote-asset mount the app can fall back to (~/.zcode/server/glm/<platform>).
engine_target=""
for candidate in \
    "$arg/Contents/Resources/glm/zcode.cjs" \
    "$arg/resources/glm/zcode.cjs" \
    "$arg/glm/zcode.cjs"
do
    if [ -f "$candidate" ]; then engine_target=$candidate; break; fi
done

if [ -z "$engine_target" ]; then
    engine_target=$(find "$arg" -maxdepth 7 -type f -name zcode.cjs -path "*/glm/*" 2>/dev/null | head -n 1)
fi

if [ -z "$engine_target" ]; then
    echo "not a ZCode install: no */glm/zcode.cjs under $arg" >&2
    echo "on macOS try: find \"\$HOME/.zcode/server\" -name zcode.cjs" >&2
    exit 3
fi

res_root=$(dirname "$(dirname "$engine_target")")
branding_target=""
if [ -f "$arg/Contents/Resources/branding.json" ]; then
    branding_target="$arg/Contents/Resources/branding.json"
elif [ -f "$arg/resources/branding.json" ]; then
    branding_target="$arg/resources/branding.json"
fi

stamp=$(date +%Y%m%d-%H%M%S)
cp -p "$engine_target" "$engine_target.pre-pandora-$stamp"
cp -f "$repo_engine" "$engine_target"
if [ -n "$branding_target" ]; then
    cp -f "$repo_root/overlay/resources/branding.json" "$branding_target"
else
    echo "note: no branding.json next to resources; skipped display name"
fi

installed=$(sha "$engine_target")
if [ "$installed" != "$expected" ]; then
    echo "installed engine hash mismatch: $installed" >&2
    exit 5
fi

echo "Pandora 1.4.4 Alpha applied to $engine_target"
echo "engine sha256 = $installed"
echo "restart ZCode to load the new engine."
