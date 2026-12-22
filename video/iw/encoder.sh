#!/bin/bash
# The system FFmpeg is built without libx264. Keep a private, pinned encoder.
set -eo pipefail
module load python/3.11 ffmpeg/n6.1
set -u
mkdir -p env
python3 -m pip install --disable-pip-version-check --no-deps --only-binary=:all: --target env imageio-ffmpeg==0.6.0 zxing-cpp==2.3.0
export PYTHONPATH="$PWD/env"
encoder=$(python3 -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')
"$encoder" -v error -y -f lavfi -i color=size=160x90 -frames:v 2 -c:v libx264 env/probe.mp4
ffprobe -v error -show_entries stream=codec_name env/probe.mp4
python3 -c 'import zxingcpp, numpy, PIL.Image; print(zxingcpp.read_barcode(PIL.Image.open("docs/media/qr.png")).text)'
