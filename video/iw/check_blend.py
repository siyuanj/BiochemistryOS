"""Read the saved product without auto-execution. No render is needed here."""
import bpy
sc=bpy.context.scene
print('BUILD',bpy.app.version_string,'SOURCE',bpy.data.version)
print('FRAMES',sc.frame_start,sc.frame_end,sc.render.fps,sc.frame_current,sc.camera.name)
print('CAMERAS',sorted((m.frame,m.camera.name) for m in sc.timeline_markers if m.camera))
print('PACKED',[(im.name,im.size[:]) for im in bpy.data.images if im.packed_file])
missing=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file]
print('NOT PACKED',missing)
assert not missing and not bpy.data.libraries and not bpy.data.texts
armor=sc.frame_start==36
assert (sc.frame_start,sc.frame_end,sc.render.fps)==((36,287,30) if armor else (44,359,30))
school='Track jacket • color block' in bpy.data.objects
assert len([m for m in sc.timeline_markers if m.camera])==(1 if school or armor else 4)
if armor:
    assert not school and sc.world.name=='Nebula' and '07 • Classroom' not in bpy.data.collections
    for name in ('Body','Arm_L_Gauntlet','Arm_R'):
        ob=bpy.data.objects[name]
        assert not ob.hide_render and not ob.hide_viewport and not any(m.type=='MASK' for m in ob.modifiers)
if school:
    print('WARDROBE',[(name, len(bpy.data.objects[name].data.polygons)) for name in ('Track jacket • color block','Sleeve • -1','Sleeve • 1')])
print('ANIMATION',len(bpy.data.actions),len(bpy.data.objects['Titan • performance'].pose.bones))
face=bpy.data.objects['Body']
print('MORPHS',list(face.data.shape_keys.key_blocks.keys()))
for m in (face,bpy.data.objects['Object_18.002']):
    print('DETAIL',m.name,[a.type for a in m.modifiers],len(m.data.polygons),
          len(m.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons))
for t in ((36,90,144,161,185,216,239,259,264,270,274,287) if armor
          else (44,190,191,215,231,241,245,270,281,282,318,342,359)):
    sc.frame_set(t)
    print('KEY',t,sc.camera.name,*(round(face.data.shape_keys.key_blocks[k].value,3) for k in ['LMad1','LSmi','LBlink']))
    assert sc.camera==max((m for m in sc.timeline_markers if m.camera and m.frame<=t),key=lambda m:m.frame).camera
print('INSPECTED')
