"""Rearticulate the left arm in the classroom take, preserving the previous camera-space insert."""
from math import radians, sin, cos, degrees
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector as V, Quaternion as Q

out = Path(sys.argv[-1]).resolve()
assert out.suffix == '.blend' and not out.exists()
sc = bpy.context.scene
obj = bpy.data.objects
rig = obj['Titan • performance']
camera = sc.camera
hand = obj['Object_18.002']
arm, fore, wrist = 'mixamorig:LeftArm', 'mixamorig:LeftForeArm', 'wrist_CTRL_JNT_01'
X, Y, Z = V((1,0,0)), V((0,1,0)), V((0,0,1))
S = rig.data.bones[arm].head_local.copy()
E = rig.data.bones[fore].head_local.copy()
# The supplied wrist_CTRL_JNT_01 pivot, in the evaluated source mesh coordinates.
W = V((.2328, .0284, .5855))
scale = rig.pose.bones[fore].scale.x

def frame(up, back):
    z = up.normalized()
    y = z.cross(back).normalized()
    return Matrix((y.cross(z), y, z)).transposed().to_quaternion()

def rot(axis, degrees):
    return Q(axis, radians(degrees))

def value(t, *knots):
    for (s,x),(e,y) in zip(knots,knots[1:]):
        if t <= e:
            a = max(0., (t-s)/(e-s))
            return x + (y-x)*a*a*(3-2*a)
    return knots[-1][1]

def read(o, field, t, size=3):
    data = o.id_data.animation_data.action.fcurves
    return [data.find(o.path_from_id(field) if o != o.id_data else field, index=k).evaluate(t)
            for k in range(size)]

previous = {}
def key(o, field, x, t):
    if field == 'rotation_quaternion':
        x.normalize()
        if o.name in previous and x.dot(previous[o.name]) < 0:
            x.negate()
        previous[o.name] = x.copy()
    setattr(o, field, x)
    o.keyframe_insert(data_path=field, frame=t)

def rotate(o, q, t):
    key(o, 'rotation_quaternion', q, t)

base = frame(W-E, X)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bones = rig.data.edit_bones
roots = list(bones[fore].children)
assert len(roots) == 5 and wrist not in bones
w = bones.new(wrist)
w.head, w.tail = W, W+Y*.021
w.parent = bones[fore]
for b in roots:
    b.parent = w
bpy.ops.object.mode_set(mode='OBJECT')
rig.select_set(False)
# Separate the articulated palm shell from the rigid bracer. The digits keep their own weights.
hand.vertex_groups[fore].name = wrist
pb = rig.pose.bones
pb[wrist].rotation_mode = 'QUATERNION'
# Gather the last sleeve rings into the elbow cup instead of pushing them through the metal.
sleeve = obj['Sleeve • 1'].data
keys = sleeve.shape_keys.key_blocks
for v in sleeve.vertices:
    p = keys[0].data[v.index].co.copy()
    r = value(-p.z,(-.797,0),(-.757,.38),(-.721,1))
    center = V((.115+.407*(.9214-p.z),.047+.044*(.9214-p.z),p.z))
    offset = (V((.010,.023,.011)) + (center-p)*.46)*r
    for shape in keys:
        shape.data[v.index].co += offset

thumb = pb['thumb_CTRL_JNT1_02']
thumb_root = thumb.bone.head_local.copy()
times = range(44,360)
source = {}
for t in times:
    a = Q(read(pb[arm], 'rotation_quaternion', t, 4)).normalized()
    b = a @ Q(read(pb[fore], 'rotation_quaternion', t, 4)).normalized()
    e = S + a @ (E-S + V(read(pb[fore], 'location', t)))
    source[t] = (e + b @ ((W-E)*scale), b)

stats = []
for t in times:
    old_w, old_q = source[t]
    # Move the elbow out of the midline as the character lifts his hand.
    az = radians(value(t, (44,-16),(106,-18),(172,-12),(211,9),(236,14),(267,17),
                       (311,26),(337,25),(348,28),(359,27)))
    pitch = radians(value(t, (44,-53),(69,-51),(116,-39),(182,-37),(211,-42),
                          (236,-32),(267,-21),(307,-16),(334,-15),(346,-19),(359,-17)))
    u = V((sin(az)*cos(pitch), -cos(az)*cos(pitch), sin(pitch)))
    a = (E-S).rotation_difference(u)
    e = S + a @ (E-S)
    along = V((value(t,(44,.14),(167,.145),(216,.10),(255,.035),(296,-.123),(337,-.16),(345,-.07),(359,-.11)),
               value(t,(44,-.38),(68,-.38),(112,-.13),(179,-.13),(224,-.29),(275,-.17),
                     (327,-.10),(337,-.10),(346,.085),(359,-.04)), 1.)).normalized()
    # In neutral rotation the back of the left hand faces away from the torso.
    # Its zero comes from the plane of the elbow, never from the camera.
    neutral = along.cross(u).normalized()
    twist = value(t,(44,-79),(98,-78),(131,-77),(168,-74),(218,-69),(248,-68),
                  (264,-67),(293,-12),(319,16),(336,21),(344,34),(352,28),(359,25))
    bend = value(t,(44,0),(173,0),(215,3),(244,6),(284,1),(319,-2),
                 (337,-3),(344,9),(351,1),(359,4))
    deviation = value(t,(44,0),(170,0),(230,3),(270,1),(315,-3),(337,-2),
                      (344,5),(353,1),(359,0))
    basis = frame(along,rot(along,twist) @ neutral)
    f = basis @ base.inverted()
    h = basis @ rot(Y,bend) @ rot(X,deviation) @ base.inverted()
    w = e + f @ ((W-E)*scale)
    rotate(pb[arm], a, t)
    rotate(pb[fore], a.inverted() @ f, t)
    key(pb[fore], 'location', V(), t)
    rotate(pb[wrist], f.inverted() @ h, t)
    delta = h @ old_q.inverted()
    def place(p):
        return w + delta @ (p - old_w)
    pos = V(read(camera,'location',t))
    q = Q(read(camera,'rotation_quaternion',t,4))
    view = delta @ q
    # Hold the horizon level and stay to the right of the face until the pullback.
    aim = place(pos) + view @ V((0,0,-.262))
    orbit = value(t,(44,-53),(65,-50),(90,-28),(117,-8),(166,-4),(189,0))
    direction = rot(Z,orbit) @ view @ (-Z)
    front = direction.to_track_quat('-Z','Y')
    adjust = (front @ view.inverted()).slerp(Q(),value(t,(44,0),(98,0),(169,1)))
    def track(p):
        return aim + adjust @ (p - aim)
    for i,stone in enumerate(('Time','Space','Reality','Soul','Power','Mind')):
        jewel, light = obj[stone], obj[stone+' • aura']
        landing = 117 + i*9
        lock = value(t,(44,0),(landing-44,0),(landing,1)) if i<5 else 1.
        # The 80 closest vertices to the green socket all carry the first thumb joint.
        swivel = Q()
        if stone == 'Time':
            spin = Q(read(thumb,'rotation_quaternion',t,4)).normalized()
            swivel = Q().slerp(h @ spin @ h.inverted(), lock)
            socket = w + h @ ((thumb_root-W)*scale)
        for node in (jewel,light):
            spot = place(V(read(node,'location',t)))
            if stone == 'Time':
                spot = socket + swivel @ (spot-socket)
            key(node, 'location', track(spot).lerp(spot,lock), t)
        rotate(jewel, adjust.slerp(Q(),lock) @ swivel @ delta @ Q(read(jewel,'rotation_quaternion',t,4)), t)
    if t == 338:
        flash = obj['Discharge']
        flash.location = place(flash.location.copy())
        obj['Snap • fragments'].location = flash.location + V((0,-.026,0))
    # Orbit around the hand during assembly to keep the animated app centers registered.
    # Blend back to the classroom dolly in the exact same continuous shot.
    reveal = value(t,(44,0),(174,0),(223,1))
    dest = pos + V((.008,-.004,-.003))
    key(camera,'location',track(place(pos)).lerp(dest,reveal),t)
    rotate(camera,(adjust @ view).slerp(q,reveal),t)
    stats.append((degrees(u.angle(along)),twist,degrees(f.rotation_difference(h).angle)))
    if t in (44,100,170,200,225,256,267,289,306,332,338,342,345,359):
        print('LEFT', t, 'elbow',e,'wrist',w,'dorsal',h @ base @ X,'angles',stats[-1],flush=True)
print('ANGLE RANGES', [(min(k),max(k)) for k in zip(*stats)],flush=True)
sc.frame_set(265)
sc.camera = camera
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
