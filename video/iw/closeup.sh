#!/bin/bash
# Build the close-up cut from the finished armor scene; a1 is only read. Then render stills.
set -eo pipefail
module load blender/402
set -u
export XDG_CACHE_HOME="$PWD/tmp/cache-$SLURM_JOB_ID"
mkdir -p "$XDG_CACHE_HOME" "$1"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
run=(blender -b --factory-startup --disable-autoexec)
if [ ! -s "$1/Thanos-Snap.blend" ]; then
    "${run[@]}" a1/Thanos-Snap.blend -t "$OMP_NUM_THREADS" --python-exit-code 2 -P ../video/iw/closeup.py -- "$1/Thanos-Snap.blend"
fi
if [ -n "${2:-}" ]; then
    "${run[@]}" "$1/Thanos-Snap.blend" -t "$OMP_NUM_THREADS" --python-exit-code 3 -P ../video/iw/frames.py -- "$1/check" "${3:-50}" "${4:-8}" "$2"
fi
