#!/bin/bash
set -eo pipefail
module load blender/402
set -u
export XDG_CACHE_HOME="$PWD/tmp/cache-$SLURM_JOB_ID"
mkdir -p "$XDG_CACHE_HOME" "$1"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
blender -b --factory-startup --disable-autoexec v7/Thanos-Snap.blend -t "$OMP_NUM_THREADS" --python-exit-code 2 -P ../video/iw/school.py -- "$1/Thanos-Snap.blend"
blender -b --factory-startup --disable-autoexec "$1/Thanos-Snap.blend" -t "$OMP_NUM_THREADS" --python-exit-code 3 -P ../video/iw/frames.py -- "$1/check" "${3:-37}" "${4:-4}" "$2"
