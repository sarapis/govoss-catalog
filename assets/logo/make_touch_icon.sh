#!/bin/bash
# Render apple-touch-icon.png (180x180) from govoss-mark.svg with headless Chrome.
# iOS fills a transparent touch icon with black, so the mark sits on white.
# Usage: bash assets/logo/make_touch_icon.sh   (writes assets/logo/apple-touch-icon.png)
set -euo pipefail
cd "$(dirname "$0")"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
cp govoss-mark.svg "$TMP/"
cat > "$TMP/icon.html" <<'HTML'
<!doctype html><html><body style="margin:0;background:#fff">
<img src="govoss-mark.svg" width="180" height="180" style="display:block"></body></html>
HTML
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
  --window-size=180,180 --screenshot="$PWD/apple-touch-icon.png" "file://$TMP/icon.html" 2>/dev/null
sips -g pixelWidth -g pixelHeight apple-touch-icon.png | tail -2
