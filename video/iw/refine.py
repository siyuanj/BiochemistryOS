"""Preserve native facial poses and refine the topology of a split, triangulated game mesh."""
from math import cos, sin, pi, exp, radians
import bpy
import numpy as np
from mathutils import Vector as V, Quaternion as Q

def expressions(src,dg):
    keys=src.data.shape_keys
    keys.animation_data_clear()
    def sample():
        bpy.context.view_layer.update()
        ev=src.evaluated_get(dg)
        return [ev.matrix_world@v.co for v in ev.data.vertices]
    neutral=sample()
    samples={}
    for name in ['Blink','Mad1','Mad2','Smi','Sup','Var']:
        for side in ('L','R'):
            k=keys.key_blocks[side+name]
            v=k.value
            k.value=1
            samples[k.name]=[a-b for a,b in zip(sample(),neutral)]
            k.value=v
            print('MORPH',k.name,round(max(d.length for d in samples[k.name]),6))
    sample()
    return samples

def clear_normals(ob):
    bpy.context.view_layer.objects.active=ob
    if ob.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    for p in ob.data.polygons:
        p.use_smooth=True

def weld(ob):
    md=ob.modifiers.new('Seal split seams','WELD')
    md.merge_threshold=.000012

def subdivide(ob,n):
    md=ob.modifiers.new('Surface • Catmull-Clark','SUBSURF')
    md.levels=1
    md.render_levels=n
    md.use_limit_surface=True
    md.uv_smooth='PRESERVE_BOUNDARIES'

def face(cast,shapes,curve,key):
    ob=cast['Body']
    clear_normals(ob)
    ob.shape_key_add(name='Basis')
    for name,deltas in shapes.items():
        k=ob.shape_key_add(name=name,from_mix=False)
        for v,d in zip(k.data,deltas):
            v.co+=d
    # Shield the cuirass from smoothing without freezing the lower jaw.
    me=ob.data
    crease=me.attributes.get('crease_edge') or me.attributes.new('crease_edge','FLOAT','EDGE')
    for edge in me.edges:
        a,b=(me.vertices[i].co for i in edge.vertices)
        if min(a.z,b.z)<.975:
            crease.data[edge.index].value=.92
    weld(ob)
    subdivide(ob,3)
    keys=ob.data.shape_keys.key_blocks
    half=ob.shape_key_add(name='Resolve • lip corner',from_mix=False)
    for v in half.data:
        x,y,z=v.co
        # Lift the screen-right commissure together with the adjacent cheek.
        mix=exp(-((x-.022)/.013)**2-((z-1.041)/.012)**2-((y+.048)/.024)**2)
        v.co+=V((.0011,.0006,.0027))*mix
    for t in range(44,360,1):
        blink=curve(t,(44,0),(156,0),(159,1),(160,1),(164,0),(211,0),(214,1),(215,1),(219,0))
        set_brow=curve(t,(44,.36),(136,.23),(184,.08),(220,.29),(245,.51),(265,.24),(292,.30),(334,.46),(345,.08))
        tighten=curve(t,(44,.08),(185,.04),(230,.11),(248,.19),(264,.03),(329,.01),(341,.13),(356,.06))
        smirk=curve(t,(44,0),(239,0),(248,.07),(270,.97),(286,.80),(322,.72),(340,.33),(352,.59))
        lift=curve(t,(44,0),(137,.03),(165,.26),(190,.08),(226,0),(252,.02),(270,.135),(288,0))
        key(half,'value',smirk,t)
        for side,ratio in [('L',1),('R',.49)]:
            values={'Blink':blink,'Mad1':set_brow*(1-.74*blink),'Mad2':tighten,'Smi':smirk*ratio,
                    'Sup':lift*(.46 if side=='L' else 1),'Var':.0}
            for label,weight in values.items():
                key(keys[side+label],'value',weight,t)
    for name in ('Eye_L','Eye_R'):
        eye=cast[name]
        clear_normals(eye)
        weld(eye)
        subdivide(eye,2)
        ctr=V((.0182 if name=='Eye_L' else -.0184,-.0335,1.085))
        for p in eye.data.vertices:
            p.co=ctr+(p.co-ctr)*1.048
        eye.shape_key_add(name='Basis')
        for label,axis in [('Aim • hand',(0,0,1)),('Aim • down',(1,0,0))]:
            k=eye.shape_key_add(name=label,from_mix=False)
            k.slider_min=-1
            transform=Q(axis,radians(19))
            for p in k.data:
                p.co=ctr+transform@(p.co-ctr)
            for t in range(44,360,2):
                if label.endswith('hand'):
                    gaze=curve(t,(44,.54),(124,.75),(163,.66),(179,.82),(199,.67),(204,.12),(220,.07),(242,-.02),(250,.03),(277,-.04),(292,.08))
                else:
                    gaze=curve(t,(44,.67),(134,.47),(151,.27),(176,.32),(199,.22),(204,-.13),(230,-.08),(248,-.18),(257,-.12),(284,-.08))
                key(k,'value',gaze,t)
    for name in ('Arm_R','Arm_L_Gauntlet'):
        part=cast[name]
        clear_normals(part)
        weld(part)
        subdivide(part,2)
    eye=bpy.data.materials['Eyes'].node_tree.nodes
    pupil=eye.get('Principled BSDF')
    pupil.inputs['Coat Weight'].default_value=.58
    pupil.inputs['Coat Roughness'].default_value=.092
    pupil.inputs['Roughness'].default_value=.18
    eye.get('Normal Map').inputs['Strength'].default_value=.23
    skin=bpy.data.materials['Thanos_Body']
    for node in skin.node_tree.nodes:
        if node.type=='NORMAL_MAP':
            node.inputs['Strength'].default_value=.78
    print('FACE KEYS',list(keys.keys()))

def plate(cast):
    for k in ['Object_18.002','Object_18.003']:
        ob=cast[k]
        weld(ob)
        bevel=ob.modifiers.new('Burnished edges','BEVEL')
        bevel.width=.00017
        bevel.segments=2
        bevel.limit_method='ANGLE'
        bevel.angle_limit=radians(37)
        bevel.harden_normals=True
        ob.data.use_auto_smooth=True
        ob.data.auto_smooth_angle=radians(58)
    nt=bpy.data.materials['InfinityGauntlet_M'].node_tree
    shader=nt.nodes.get('Principled BSDF')
    shader.inputs['Coat Weight'].default_value=.22
    shader.inputs['Coat Roughness'].default_value=.23
    for n in nt.nodes:
        if n.type=='NORMAL_MAP':
            n.inputs['Strength'].default_value=1.18
    # Fine tooling catches the long strip light without modifying the old UV atlas.
    tex=nt.nodes.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value=3120
    tex.inputs['Detail'].default_value=2
    tex.inputs['Roughness'].default_value=.56
    bump=nt.nodes.new('ShaderNodeBump')
    uv=nt.nodes.new('ShaderNodeTexCoord')
    bump.inputs['Strength'].default_value=.21
    bump.inputs['Distance'].default_value=.000034
    nt.links.new(uv.outputs['Object'],tex.inputs['Vector'])
    nt.links.new(tex.outputs['Fac'],bump.inputs['Height'])
    nt.links.new(shader.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    nt.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    uv.location=(-920,-830)
    tex.location=(-690,-830)
    bump.location=(-420,-720)

def cut(stone,i,col,material,new,coll):
    # Fit an oval brilliant crown and a raised gold bezel to each original socket.
    pts=np.array([tuple(v.co) for v in stone.data.vertices])
    _,basis=np.linalg.eigh(np.cov(pts.T))
    n,side,longitudinal=[V(v) for v in basis.T]
    hint=V((-.28,-1,.02)) if i==0 else V((1,.11,.11))
    if n.dot(hint)<0:
        n.negate()
    if side.cross(longitudinal).dot(n)<0:
        side.negate()
    proj=pts@basis
    radii=np.ptp(proj,axis=0)*.5
    d,w,h=[float(x) for x in radii]
    verts,faces,slots=[],[],[]
    count=12
    def ring(r,z,offset=0):
        start=len(verts)
        for j in range(count):
            a=(j+offset)*2*pi/count
            verts.append(side*(r*w*cos(a))+longitudinal*(r*h*sin(a))+n*(z*d))
        return list(range(start,start+count))
    def bridge(a,b,slot,tri=False):
        for j in range(count):
            j2=(j+1)%count
            if tri:
                faces.extend([(a[j],a[j2],b[j]),(a[j2],b[j2],b[j])])
                slots.extend([slot+(j%3==0),slot+1+(j%4==1)])
            else:
                faces.append((a[j],a[j2],b[j2],b[j]))
                slots.append(slot)
    outer=ring(1.04,.13)
    crown=ring(.83,.82,.5)
    table=ring(.48,1.15)
    bridge(outer,crown,0,True)
    bridge(crown,table,0,True)
    faces.append(tuple(table))
    slots.append(1)
    if i!=0:
        edge=ring(1.18,-.27)
        for r,z,j in [(1.18,.03,4),(1.1,.24,3),(1.05,.24,3),(1.01,.07,4)]:
            inner=ring(r,z)
            bridge(edge,inner,j)
            edge=inner
    me=bpy.data.meshes.new(stone.name+' • crown')
    me.from_pydata(verts,[],faces)
    for j,(bright,metal) in enumerate([(.18,.51),(.50,.37),(.93,.55)]):
        mat,_=material(stone.name+' • cut '+str(j),col,bright,metal)
        p=mat.node_tree.nodes.get('Principled BSDF')
        p.inputs['Roughness'].default_value=.116
        p.inputs['Coat Weight'].default_value=.45
        p.inputs['Coat Roughness'].default_value=.08
        me.materials.append(mat)
    for m,c in [('Polished electrum',(.84,.55,.18)),('Antique gold',(.26,.096,.02))]:
        mat=bpy.data.materials.get(m) or material(m,c,0,.89)[0]
        me.materials.append(mat)
    for poly,idx in zip(me.polygons,slots):
        poly.material_index=idx
    obj=new(stone.name+' • facets',me,coll)
    obj.parent=stone
    print('STONE',i,n,d,w,h,len(faces))
    return obj
