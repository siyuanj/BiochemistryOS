"""Dress the corrected one-take rig in the uploaded armor and map its timing to four bars."""
from pathlib import Path
import sys
import bpy

out = Path(sys.argv[-1]).resolve()
assert out.suffix == '.blend' and not out.exists()
sc = bpy.context.scene
obj = bpy.data.objects
assert (sc.frame_start, sc.frame_end) == (44,359)
assert 'wrist_CTRL_JNT_01' in obj['Titan • performance'].pose.bones

# Restore the original textured surfaces in place. Keep the face shapes and arm animation.
body, left, right = (obj[k] for k in ('Body','Arm_L_Gauntlet','Arm_R'))
body.modifiers.remove(body.modifiers['Under jacket'])
right.modifiers.remove(right.modifiers['Inside sleeve'])
right.location = (0,0,0)
right.scale = (1,1,1)
left.hide_render = left.hide_viewport = False
dust = bpy.data.collections['05 • Embers']
dust.hide_render = dust.hide_viewport = False
dust.objects.link(obj['Snap • fragments'])
bpy.data.collections['07 • Classroom'].objects.unlink(obj['Snap • fragments'])
for group in ('06 • School tracksuit','07 • Classroom'):
    col = bpy.data.collections[group]
    for part in list(col.objects):
        bpy.data.objects.remove(part, do_unlink=True)
    bpy.data.collections.remove(col)
if 'Nebula' not in bpy.data.worlds:
    with bpy.data.libraries.load(str(Path('v7/Thanos-Snap.blend').resolve()),link=False) as (src, target):
        assert 'Nebula' in src.worlds
        target.worlds = ['Nebula']
sc.world = bpy.data.worlds['Nebula']
for name, energy in [('Key • amber',11),('Fill • sky',3.4),('Rim • ice',16),('Rim • fire',9),('Return',1.1)]:
    obj[name].data.energy = energy
obj['Rim • ice'].data.color = (.22,.58,1)
obj['Rim • fire'].data.color = (1,.35,.08)
sc.view_settings.exposure = 0
bpy.ops.outliner.orphans_purge(do_recursive=True)

# Output frame, original frame. Preserve nine-frame steps at each socket, then let
# the actual release run at native speed. The gaps between beats absorb the cut.
beats = [(36,44),(45,55),(90,117),(99,126),(108,135),(117,144),(126,153),(144,171),
         (185,224),(216,266),(246,310),(264,336),(270,342),(287,359)]
def source(t):
    for (a,x),(b,y) in zip(beats,beats[1:]):
        if a <= t <= b:
            return x + (t-a)*(y-x)/(b-a)
    raise ValueError(t)

frames = range(36,288)
samples = [source(t) for t in frames]
count = 0
for action in list(bpy.data.actions):
    for fc in action.fcurves:
        if not fc.keyframe_points:
            continue
        values = [fc.evaluate(x) for x in samples]
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(values))
        fc.keyframe_points.foreach_set('co',[p for pair in zip(frames, values) for p in pair])
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
        fc.update()
        count += 1
sc.frame_start, sc.frame_end = 36,287
sc.timeline_markers[0].frame = 36
sc.timeline_markers[0].name = 'Armor • pull back'
sc.frame_set(216)
print('ARMOR',sc.world.name,sc.frame_start,sc.frame_end,sc.camera.name,count,len(bpy.data.actions),flush=True)
print('COSTUME',[(ob.name,ob.hide_render,[md.name for md in ob.modifiers]) for ob in (body,left,right)],flush=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
