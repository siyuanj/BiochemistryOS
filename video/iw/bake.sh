#!/bin/bash
set -eo pipefail
module load blender/402
set -u
export XDG_CACHE_HOME="$PWD/tmp/cache-$SLURM_JOB_ID"
mkdir -p "$XDG_CACHE_HOME"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
out=$1
mkdir -p "$out"
blender -b --factory-startup --disable-autoexec source/ThanosIW_Rig_V_T.blend -t "$OMP_NUM_THREADS" --python-exit-code 2 -P ../video/iw/direct.py -- "$out/Thanos-Snap.blend"
if [ "$#" -gt 1 ]; then
    blender -b --factory-startup --disable-autoexec "$out/Thanos-Snap.blend" -t "$OMP_NUM_THREADS" --python-exit-code 3 -P ../video/iw/frames.py -- "$out/check" "${3:-34}" "${4:-3}" "$2"
fi
