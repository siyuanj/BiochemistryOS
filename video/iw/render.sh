#!/bin/bash
# Use zero-based contiguous array indices, or pass a frame list for a targeted rerun.
set -eo pipefail
module load blender/402
set -u
dir=$1
scale=$2
samples=$3
export XDG_CACHE_HOME="$PWD/tmp/cache-$SLURM_JOB_ID"
mkdir -p "$XDG_CACHE_HOME"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
if [ "$#" -ge 4 ] && [ "$4" != armor ]; then
    frames=$4
else
    count=$SLURM_ARRAY_TASK_COUNT
    task=$SLURM_ARRAY_TASK_ID
    test "$SLURM_ARRAY_TASK_MIN" = 0
    test "$((SLURM_ARRAY_TASK_MAX+1))" = "$count"
    first=44
    total=316
    if [ "${4:-}" = armor ]; then first=36; total=252; fi
    lo=$((first+total*task/count))
    hi=$((first-1+total*(task+1)/count))
    test "$lo" -le "$hi"
    frames=$(seq -s, "$lo" "$hi")
fi
echo "Rendering $frames on $(hostname) with $OMP_NUM_THREADS threads"
blender -b --factory-startup --disable-autoexec "$dir/Thanos-Snap.blend" -t "$OMP_NUM_THREADS" --python-exit-code 3 -P ../video/iw/frames.py -- "$dir/final" "$scale" "$samples" "$frames"
for i in ${frames//,/ }; do
    test -s "$dir/final/$(printf '%04d' "$i").png"
done
