#!/bin/bash
set -eo pipefail
module load ffmpeg/n6.1
export PATH=/apps/nodejs/22.12.0/bin:$PATH
export LD_LIBRARY_PATH=/apps/nodejs/22.12.0/lib:${LD_LIBRARY_PATH:-}
set -u
ffmpeg -version | head -3
ffmpeg -hide_banner -encoders 2>&1 | grep -E '264|aac' || true
node --version
folder=sound
if [ -n "${1:-}" ]; then folder=sound-$1; fi
node video/iw/score.mjs "$folder" "${1:-}"
ffprobe -v error -show_entries stream=channels,sample_rate,duration "$folder/public/bgm.wav"
