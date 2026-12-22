"""Retime the armor cut: quicker gem landings, then one continuous push into the snapping fingers."""
from math import cos, exp, log
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion as Q, Vector as V

out = Path(sys.argv[-1]).resolve()
assert out.suffix == '.blend' and not out.exists()
sc = bpy.context.scene
FIRST, LAST = 36, 287
assert (sc.frame_start, sc.frame_end) == (FIRST, LAST) and sc.world.name == 'Nebula'
rig = bpy.data.objects['Titan • performance']
cam = sc.camera

# Output frame, armor-cut frame. The length and the snap at 270 stay where they were.
# Gems land every 6 frames (a third of a beat) instead of 9 and the kernel lights at 108
# instead of 144. The 36 frames saved go to the pinch and to a half-speed release.
LANDINGS = {'Time': 72, 'Space': 78, 'Reality': 84, 'Soul': 90, 'Power': 96, 'Mind': 108}
BEATS = ([(t, t) for t in range(36, 47)]            # dissolve from the flat icons: untouched
         + [(72, 90), (78, 99), (84, 108), (90, 117), (96, 126), (108, 144),
            (146, 185), (172, 214), (202, 246), (252, 260.8), (264, 265.2), (270, 270)]
         + [(t, t) for t in range(271, 288)])       # recoil and sparks: untouched


def pchip(knots):
    """Monotone cubic through the knots (Fritsch-Carlson), so speed never jumps or reverses."""
    x, y = (np.array(c, float) for c in zip(*knots))
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    assert (d > 0).all()
    m = np.empty_like(x)
    m[0], m[-1] = d[0], d[-1]
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    m[1:-1] = (w1 + w2) / (w1 / d[:-1] + w2 / d[1:])

    def f(t):
        i = int(np.clip(np.searchsorted(x, t, 'right') - 1, 0, len(h) - 1))
        s = (t - x[i]) / h[i]
        return ((1 + 2 * s) * (1 - s)**2 * y[i] + s * (1 - s)**2 * h[i] * m[i]
                + s * s * (3 - 2 * s) * y[i + 1] + s * s * (s - 1) * h[i] * m[i + 1])
    return f


source = pchip(BEATS)
frames = np.arange(FIRST, LAST + 1)
samples = np.array([source(t) for t in frames])
assert (np.diff(samples) > 0).all() and abs(samples[270 - FIRST] - 270) < 1e-9
i1 = np.clip(np.floor(samples).astype(int) - FIRST, 0, len(frames) - 2)
u = samples - FIRST - i1
i0, i2, i3 = np.maximum(i1 - 1, 0), i1 + 1, np.minimum(i1 + 2, len(frames) - 1)


def retime(v):
    """Catmull-Rom between the per-frame keys, limited to its two neighbors: no overshoot."""
    a, b, c, d = v[i0], v[i1], v[i2], v[i3]
    r = b + .5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))
    return np.clip(r, np.minimum(b, c), np.maximum(b, c))


def write(fc, values):
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(values))
    fc.keyframe_points.foreach_set('co', np.column_stack((frames, values)).astype(np.float32).ravel())
    for k in fc.keyframe_points:
        k.interpolation = 'LINEAR'
    fc.update()


count = 0
for action in bpy.data.actions:
    for fc in action.fcurves:
        if len(fc.keyframe_points):
            write(fc, retime(np.array([fc.evaluate(t) for t in frames])))
            count += 1


def smooth(t, a, b):
    s = min(1., max(0., (t - a) / (b - a)))
    return s**3 * (s * (6 * s - 15) + 10)


# The point where thumb and middle finger meet, averaged over the held pinch: the camera
# aims at a still point, so the fingers move in the picture and the picture does not.
def pads(t):
    sc.frame_set(t)
    return [rig.matrix_world @ rig.pose.bones[n].tail for n in ('thumb_CTRL_JNT3_04', 'middle_CTRL_JNT3_017')]


held = [p for t in range(214, 262, 4) for p in pads(t)]
contact = sum(held, V()) / len(held)
sc.frame_set(238)
wrist = rig.matrix_world @ rig.pose.bones['wrist_CTRL_JNT_01'].head

PUSH = (160, 250)       # starts as the pullback settles, ends before the fingers slip
WIDTH = .25             # scene units across the picture at the fingers; the wide shot shows .51
LENS = 66.
FSTOP = 2.8             # face and stars go soft, the fingers and palm stay readable
track = []
for t in range(FIRST, LAST + 1):
    sc.frame_set(t)
    pos, q, _ = cam.matrix_world.decompose()
    view = q @ V((0, 0, -1))
    data = cam.data
    depth0 = (contact - pos).dot(view)
    s = smooth(t, *PUSH)
    row = [*pos, *q, data.lens, data.dof.focus_distance, data.dof.aperture_fstop]
    if s > 0:
        right = q @ V((1, 0, 0))
        # Hand right of center, the blurred face kept as a presence on the left.
        aim = contact.lerp(wrist, .16) - .015 * right + V((0, 0, .006))
        aim = (pos + depth0 * view).lerp(aim, s)
        # A small kick back on the snap, gone in a few frames.
        k = max(0, t - 269)
        kick = 1 + (.075 * (1 - exp(-k / 2.2)) if k else 0)
        lens = data.lens + (LENS - data.lens) * s
        dist = exp(log(depth0) * (1 - s) + log(WIDTH * LENS / 36) * s) * kick
        swing = Q((0, 0, 1), -.10 * s)      # drift a little toward the open side of the pinch
        new = swing @ view
        pos = aim - dist * new
        if k:
            pos += V((0, 0, .0022 * exp(-k / 2.6) * cos(2.3 * k)))
        q2 = new.to_track_quat('-Z', 'Y')
        q2 = q.slerp(q2, min(1., s * 8))    # absorbs any trace of roll in the earlier path
        focus = data.dof.focus_distance * (1 - s) + (contact - pos).dot(q2 @ V((0, 0, -1))) * s
        row = [*pos, *q2, lens, focus, data.dof.aperture_fstop * (1 - s) + FSTOP * s]
    if track and Q(row[3:7]).dot(Q(track[-1][3:7])) < 0:
        row[3:7] = [-c for c in row[3:7]]
    track.append(row)
track = np.array(track)
for owner, path, cols in ((cam, 'location', (0, 1, 2)), (cam, 'rotation_quaternion', (3, 4, 5, 6)),
                          (cam.data, 'lens', (7,)), (cam.data, 'dof.focus_distance', (8,)),
                          (cam.data, 'dof.aperture_fstop', (9,))):
    for n, col in enumerate(cols):
        fc = owner.animation_data.action.fcurves.find(path, index=n)
        assert fc is not None, (path, n)
        write(fc, track[:, col])

step = np.linalg.norm(np.diff(track[:, :3], axis=0), axis=1)
print('RETIMED', count, 'curves; slowest', np.diff(samples).min().round(3), 'fastest', np.diff(samples).max().round(3))
print('CONTACT', tuple(round(c, 4) for c in contact), 'largest camera step', step.max().round(4), 'at', int(frames[step.argmax() + 1]))
sc['cut'] = 'closeup'
sc['landings'] = LANDINGS
sc.timeline_markers[0].name = 'Close-up • push in'
sc.frame_set(256)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
