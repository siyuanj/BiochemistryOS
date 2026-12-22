#!/bin/bash
# Build from the corrected take without changing either source scene.
set -eo pipefail
module load blender/402
set -u
export XDG_CACHE_HOME="$PWD/tmp/cache-$SLURM_JOB_ID"
mkdir -p "$XDG_CACHE_HOME" "$1"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
run=(blender -b --factory-startup --disable-autoexec)
"${run[@]}" s13/Thanos-Snap.blend -t "$OMP_NUM_THREADS" --python-exit-code 2 -P ../video/iw/armor.py -- "$1/Thanos-Snap.blend"
"${run[@]}" "$1/Thanos-Snap.blend" -t "$OMP_NUM_THREADS" --python-exit-code 3 -P ../video/iw/frames.py -- "$1/check" "${3:-38}" "${4:-4}" "${2:-216,259,185,270,36,90,144,161,239,274,76,124}"
