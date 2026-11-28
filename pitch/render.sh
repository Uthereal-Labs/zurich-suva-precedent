#!/usr/bin/env bash
# Render pitch/deck.html to KnowledgeObjects_Pitch.pdf (repository root) and to one PNG for each slide (pitch/out/).
# Needs Google Chrome or Chromium. Set CHROME to the binary if the script does not find it.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
root="$(dirname "$here")"
slides=10

chrome="${CHROME:-}"
for candidate in \
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  "$(command -v google-chrome || true)" \
  "$(command -v chromium || true)" \
  "$(command -v chromium-browser || true)"; do
  if [ -z "$chrome" ] && [ -n "$candidate" ] && [ -x "$candidate" ]; then chrome="$candidate"; fi
done
if [ -z "$chrome" ]; then echo "Chrome not found. Set CHROME=/path/to/chrome." >&2; exit 1; fi

profile="$(mktemp -d)"
trap 'rm -rf "$profile"' EXIT
url="file://$here/deck.html"
run() { "$chrome" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$profile" --virtual-time-budget=4000 "$@" >/dev/null 2>&1; }

run --no-pdf-header-footer --print-to-pdf="$root/KnowledgeObjects_Pitch.pdf" "$url"
mkdir -p "$here/out"
for n in $(seq 1 "$slides"); do
  run --window-size=1920,1080 --screenshot="$here/out/slide-$(printf '%02d' "$n").png" "$url#$n"
done
echo "Wrote KnowledgeObjects_Pitch.pdf and pitch/out/slide-01.png to slide-$(printf '%02d' "$slides").png"
