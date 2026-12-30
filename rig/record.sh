#!/usr/bin/env bash
# record.sh OUT.mkv [seconds=75] [device="USB3.0 UHD"]
# Records the console picture from the capture card. Keeps the card's own timestamps (passthrough), so lost frames stay visible.
# macOS asks for camera permission the first time. Only the named device is opened.
set -euo pipefail
OUT=${1:?output file}; SEC=${2:-75}; DEV=${3:-USB3.0 UHD}
mkdir -p "$(dirname "$OUT")"
# The limit stops ffmpeg from waiting forever when the permission window is never answered or no signal arrives.
LIMIT=(); T=$(command -v timeout || command -v gtimeout || true); [ -n "$T" ] && LIMIT=("$T" -k 5 "$((SEC + 60))")
exec ${LIMIT[@]+"${LIMIT[@]}"} ffmpeg -hide_banner -nostdin -y -f avfoundation -thread_queue_size 512 -framerate 60 -video_size 1920x1080 -i "$DEV" \
  -t "$SEC" -fps_mode passthrough -c:v libx264 -preset ultrafast -crf 10 -pix_fmt yuv420p "$OUT"
