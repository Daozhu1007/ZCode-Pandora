#!/bin/sh
# Check whether a ZCode v4.0.0 install carries Pandora 1.4.4 Alpha.
#
#   ./scripts/verify.sh "/Applications/ZCode.app"
#   ./scripts/verify.sh "$HOME/.zcode/server"
set -eu

if [ $# -lt 1 ]; then
    echo "usage: $0 <ZCode.app | install-dir | runtime-root>" >&2
    exit 2
fi

arg=$1
engine=""
for candidate in \
    "$arg/Contents/Resources/glm/zcode.cjs" \
    "$arg/resources/glm/zcode.cjs" \
    "$arg/glm/zcode.cjs"
do
    if [ -f "$candidate" ]; then engine=$candidate; break; fi
done
if [ -z "$engine" ]; then
    engine=$(find "$arg" -maxdepth 7 -type f -name zcode.cjs -path "*/glm/*" 2>/dev/null | head -n 1)
fi
if [ -z "$engine" ]; then
    echo "missing engine under: $arg" >&2
    exit 3
fi

if command -v shasum >/dev/null 2>&1; then
    actual=$(shasum -a 256 "$engine" | awk '{print $1}')
else
    actual=$(sha256sum "$engine" | awk '{print $1}')
fi

pandora="7bbcdd185fd67df33a57a07a2bc7653c41bd0bd52e1db1af4584100c00884276"
vendor="0de95ddd65d7712a3beeccc8ee6de53ea0ce96338eb427e52b2717ba2f3afe19"

if [ "$actual" = "$pandora" ]; then
    echo "OK  $engine matches Pandora 1.4.4 Alpha"
    exit 0
fi
if [ "$actual" = "$vendor" ]; then
    echo "VENDOR  $engine is the stock v4.0.0 engine; Pandora is not applied"
    exit 1
fi

echo "OTHER  $engine sha256=$actual"
echo "       neither Pandora 1.4.4 ($pandora) nor the Windows vendor engine ($vendor)"
exit 2
