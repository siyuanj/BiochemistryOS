#!/bin/bash
# Derive a new take without editing the staged, fully clothed original.
set -eo pipefail
module load blender/402
set -u
export XDG_CACHE_HOME="$PWD/tmp/cache-$SLURM_JOB_ID"
mkdir -p "$XDG_CACHE_HOME" "$2"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
blender -b --factory-startup --disable-autoexec "$1/Thanos-Snap.blend" -t "$OMP_NUM_THREADS" --python-exit-code 2 -P ../video/iw/arm_path.py -- "$2/Thanos-Snap.blend"
blender -b --factory-startup --disable-autoexec "$2/Thanos-Snap.blend" -t "$OMP_NUM_THREADS" --python-exit-code 3 -P ../video/iw/frames.py -- "$2/check" "${4:-37}" "${5:-4}" "$3"
