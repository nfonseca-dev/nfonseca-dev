#!/usr/bin/env bash
# Re-record assets/hunter-world.webp from docs/ (needs Chrome, ffmpeg with libwebp, and the playwright npm package).
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
frames="$(mktemp -d)"
port="${PORT:-8765}"

python3 -m http.server "$port" --directory "$root/docs" >/dev/null 2>&1 &
server=$!
trap 'kill $server 2>/dev/null; rm -rf "$frames"' EXIT
sleep 1

node "$root/scripts/hxh-map/capture-preview.mjs" "http://localhost:$port/?capture" "$frames" 180
ffmpeg -loglevel error -y -framerate 20 -i "$frames/f%03d.png" -c:v libwebp_anim -lossless 1 -loop 0 "$root/assets/hunter-world.webp"
echo "wrote assets/hunter-world.webp"
