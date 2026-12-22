"""Read-only inventory of an offline course model. Run with Blender --disable-autoexec."""
import bpy

print("VERSION", bpy.data.version)
print("LIBRARIES", [x.filepath for x in bpy.data.libraries])
print("SCRIPTS", [x.name for x in bpy.data.texts])
print("COLLECTIONS", [(c.name, c.hide_render) for c in bpy.data.collections])
print("IMAGES", [(i.name, bool(i.packed_file)) for i in bpy.data.images])
print("MATERIALS", [m.name for m in bpy.data.materials])
print("ACTIONS", [(a.name, tuple(a.frame_range)) for a in bpy.data.actions][:25])
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.hide_render:
        print("MESH", o.name, len(o.data.vertices), o.parent and o.parent.name,
              [m.name if m else '-' for m in o.data.materials],
              [(m.type, m.object and m.object.name if m.type == "ARMATURE" else m.name) for m in o.modifiers],
              "keys", [k.name for k in o.data.shape_keys.key_blocks][:40] if o.data.shape_keys else [])
    if o.type == 'ARMATURE':
        print("RIG", o.name, o.matrix_world, list(o.pose.bones.keys()))
        for b in o.pose.bones:
            if any(k in b.name.lower() for k in ('middle','thumb','upperarm','forearm','hand','wrist','shoulder','neck','head','spine','arm.l','arm_l','l_arm','clavicle','index','palm','finger','chest','elbow')):
                print("BONE", b.name, b.parent and b.parent.name, b.bone.use_deform,
                      tuple(round(n,4) for n in (o.matrix_world @ b.head)),
                      tuple(round(n,4) for n in (o.matrix_world @ b.tail)),
                      [c.type for c in b.constraints], list(b.keys()))

def vec(v):
    return tuple(round(x, 4) for x in v)


for o in bpy.context.scene.objects:
    if o.name.startswith('cs_'):
        continue
    print('OB', o.name, o.type, o.parent and o.parent.name, o.parent_bone,
          [c.name for c in o.users_collection], o.hide_render, o.visible_get(),
          [(c.type, getattr(c, 'subtarget', '')) for c in o.constraints],
          vec(o.matrix_world.translation), vec(o.dimensions))
    if o.type == 'MESH' and o.name.startswith("Object_"):
        print('GRP', o.name, [x.name for x in o.vertex_groups][:25])
    if o.type == 'ARMATURE':
        for b in o.pose.bones:
            if o.name.startswith('Object') or b.name in ('mixamorig:LeftArm', 'Ctrl_Hand_IK_Left') or b.name.startswith('Ctrl_Thumb'):
                print('REL', b.name, vec(o.matrix_world @ b.head), [(c.type, c.subtarget, c.influence) for c in b.constraints if hasattr(c, 'subtarget')], vec(b.matrix_basis.to_euler()))
for m in bpy.data.materials:
    if m.use_nodes and m.name in ('Thanos_Body','Thanos_Shader.002','Eyes','InfinityGauntlet_M','MindStone_M','MindStone_M.001'):
        print('MAT',m.name,[(n.name,n.type, getattr(getattr(n, 'image',None), 'name','')) for n in m.node_tree.nodes if n.type in ('TEX_IMAGE', 'GROUP', 'BSDF_PRINCIPLED','OUTPUT_MATERIAL','EMISSION')])

from mathutils import Vector
dg = bpy.context.evaluated_depsgraph_get()
for name in ['Body','Eye_L','Arm_L_Gauntlet','Object_18.002','Object_18.003'] + ['Object_%s.002' % n for n in range(21,37,3)]:
    o = bpy.data.objects[name].evaluated_get(dg)
    def bounds(owner, gname, pts):
        if not pts:
            return
        lo = Vector(list(map(min,zip(*pts))))
        hi = Vector(list(map(max,zip(*pts))))
        print('BOX', owner, gname, vec(lo), vec(hi), vec((lo+hi)/2), len(pts))
    bounds(name,'all', [o.matrix_world @ v.co for v in o.data.vertices])
    if name in ('Object_18.002','Arm_L_Gauntlet','Body','Eye_L'):
        for g in o.vertex_groups:
            bounds(name,g.name, [o.matrix_world @ v.co for v in o.data.vertices if any(a.group==g.index and a.weight>.40 for a in v.groups)])

import bmesh
for n in ['Body','Eye_L','Arm_L_Gauntlet','Object_18.002','Object_18.003']:
    ob=bpy.data.objects[n]
    me=ob.data
    bm=bmesh.new()
    bm.from_mesh(me)
    bm.transform(ob.matrix_world)
    print('TOPO',n,len(bm.verts),len(bm.faces),sum(f.smooth for f in bm.faces),
          sum(e.is_boundary for e in bm.edges),sum(not e.smooth for e in bm.edges),
          me.has_custom_normals, len(bmesh.ops.find_doubles(bm,verts=list(bm.verts),dist=.00001)['targetmap']))
    bm.free()
    if n in ['Body','Eye_L']:
        print('GROUP',n,[(g.name,len([v for v in me.vertices if any(a.group==g.index and a.weight>.2 for a in v.groups)])) for g in ob.vertex_groups if 'Head' in g.name or 'Eye' in g.name])
        for k in me.shape_keys.key_blocks:
            disp=[ob.matrix_world.to_3x3()@(v.co-b.co) for v,b in zip(k.data,me.shape_keys.key_blocks[0].data)]
            print('DELTA',n,k.name,k.value,round(max(d.length for d in disp),6),sum(d.length>.00001 for d in disp))
            if n=='Body' and k.name.startswith('L'):
                bounds(n,k.name,[ob.matrix_world @ v.co for v,d in zip(k.data,disp) if d.length>.0005])
for n in ['Thanos_Body','Eyes','InfinityGauntlet_M']:
    mat=bpy.data.materials[n]
    for node in mat.node_tree.nodes:
        if node.type in ('BSDF_PRINCIPLED','NORMAL_MAP'):
            print('LINK',n,node.type,[(i.name,i.links[0].from_node.name if i.is_linked else str(i.default_value)[:12]) for i in node.inputs if i.is_linked or i.name in ('Roughness','Metallic','Strength')])
