"""Audit the evaluated arm chain and gemstone attachment throughout the saved performance."""
from math import degrees, acos, atan2
import bpy
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view

sc = bpy.context.scene
rig = bpy.data.objects['Titan • performance']
upper, fore, wrist, thumb = (rig.pose.bones[k] for k in
    ('mixamorig:LeftArm','mixamorig:LeftForeArm','wrist_CTRL_JNT_01','thumb_CTRL_JNT1_02'))
assert wrist.parent == fore and thumb.parent == wrist and len(wrist.children) == 5
assert bpy.data.objects['Object_18.002'].vertex_groups.get(wrist.name)
assert bpy.data.objects['Object_18.003'].vertex_groups.get(fore.name)
# Centers in the original, evaluated source mesh, rounded to 0.1 mm.
seats = {
    'Time':    (117, thumb, (.1986,-.0310,.5781)),
    'Space':   (126, wrist, (.2764,-.0003,.5153)),
    'Reality': (135, wrist, (.2768,.0315,.5078)),
    'Soul':    (144, wrist, (.2683,.0568,.5061)),
    'Power':   (153, wrist, (.2693,-.0240,.5229)),
    'Mind':    (171, wrist, (.2715,.0215,.5529)),
}
armor = sc.frame_start == 36
if armor:
    seats = {name:(t-27,bone,center) for name,(t,bone,center) in seats.items()}
closeup = sc.get('cut') == 'closeup'
if closeup:
    seats = {name:(sc['landings'][name],bone,center) for name,(_,bone,center) in seats.items()}

def angle(a, b):
    return degrees(2*acos(min(1., abs(a.normalized().dot(b.normalized())))))

metrics = {}
def sample(name, x):
    metrics.setdefault(name,[]).append((x,t))

last = {}
for t in range(sc.frame_start, sc.frame_end+1):
    sc.frame_set(t)
    camera = sc.camera
    u = (fore.head-upper.head).normalized()
    axis = (wrist.head-fore.head).normalized()
    neutral = axis.cross(u).normalized()
    back = fore.matrix.to_quaternion() @ V((1,0,0))
    back = (back - back.dot(axis)*axis).normalized()
    twist = degrees(atan2(axis.dot(neutral.cross(back)),neutral.dot(back)))
    sample('roll',twist)
    sample('wrist',angle(fore.matrix.to_quaternion(),wrist.matrix.to_quaternion()))
    sample('flexion',degrees(u.angle(axis)))
    sample('forearm_length',(wrist.head-fore.head).length)
    nodes = [(b.name,b.matrix) for b in (upper,fore,wrist)] + [('camera',camera.matrix_world)]
    for name,m in nodes:
        q = m.to_quaternion()
        if name in last:
            sample(name+' step',angle(q,last[name]))
        last[name] = q
    if t >= (140 if closeup else 178 if armor else 214):
        for b in wrist.children:
            pt = world_to_camera_view(sc,camera,rig.matrix_world @ b.head)
            assert pt.z > 0 and .04 < pt.x < .96 and .04 < pt.y < .96, (t, b.name, pt)
    for name, (landing, bone, rest) in seats.items():
        if t >= landing:
            socket = rig.matrix_world @ bone.matrix @ bone.bone.matrix_local.inverted() @ V(rest)
            sample(name,1000*(socket-bpy.data.objects[name].matrix_world.translation).length)

for name, series in metrics.items():
    print(name,'min',min(series),'max',max(series),flush=True)
def high(name):
    return max(metrics[name])[0]

# Shot-specific limits catch reversed roll, sudden jumps, wrist detachment and sliding jewels.
assert min(metrics['roll'])[0] >= -81 and high('roll') < 40 and high('wrist') < 12
assert high('forearm_length')-min(metrics['forearm_length'])[0] < .00001
assert all(high(name+' step') < 9 for name in last)
assert all(high(name) < .8 for name in seats)
print('VERIFIED ARM',sc.frame_end-sc.frame_start+1)
