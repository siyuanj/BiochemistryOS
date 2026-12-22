"""Render selected frames atomically, using the CPU count assigned by Slurm."""
import os
from pathlib import Path
import sys
import time

import bpy

dest, scale, samples, indices = sys.argv[sys.argv.index('--') + 1:]
root = Path(dest).resolve()
root.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
sc.cycles.device = 'CPU'
sc.cycles.samples = int(samples)
sc.render.resolution_percentage = int(scale)
sc.render.threads_mode = 'FIXED'
sc.render.threads = int(os.environ['SLURM_CPUS_PER_TASK'])
for f in map(int, indices.split(',')):
    if not sc.frame_start <= f <= sc.frame_end:
        raise ValueError(f)
    target = root / f'{f:04}.png'
    if target.is_file():
        continue
    start = time.monotonic()
    sc.frame_set(f)
    sc.camera = max((m for m in sc.timeline_markers if m.camera and m.frame<=f),key=lambda m:m.frame).camera
    tmp = target.with_suffix('.tmp.png')
    sc.render.filepath = str(tmp)
    bpy.ops.render.render(write_still=True)
    tmp.replace(target)
    print(f'DONE {f} {time.monotonic()-start:.2f}s', flush=True)
