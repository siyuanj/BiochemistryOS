"""Parametric tracksuit, ribbing, embroidered crest, and two articulated sleeves."""
import bpy
import drape
from math import pi, sin, cos, exp, sqrt
from mathutils import Vector as V

def add(sc):
    col=bpy.data.collections.new('06 • School tracksuit')
    sc.collection.children.link(col)
    def textile(name,color):
        m=bpy.data.materials.new(name)
        m.diffuse_color=(*color,1)
        m.use_nodes=True
        nt=m.node_tree
        p=nt.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value=(*color,1)
        p.inputs['Roughness'].default_value=.61
        p.inputs['Sheen Weight'].default_value=.18
        uv=nt.nodes.new('ShaderNodeTexCoord')
        t=nt.nodes.new('ShaderNodeTexNoise')
        t.inputs['Scale'].default_value=1890
        t.inputs['Detail'].default_value=2.4
        b=nt.nodes.new('ShaderNodeBump')
        b.inputs['Distance'].default_value=.0001
        b.inputs['Strength'].default_value=.32
        nt.links.new(uv.outputs['Object'],t.inputs['Vector'])
        nt.links.new(t.outputs[0],b.inputs['Height'])
        nt.links.new(b.outputs[0],p.inputs['Normal'])
        uv.location=(-920,0)
        t.location=(-710,0)
        b.location=(-415,0)
        return m
    blue=textile('Varsity • cobalt',(.006,.034,.135))
    white=textile('Varsity • white',(.83,.86,.91))
    deep=textile('Varsity • navy',(.005,.018,.082))
    red=textile("School red",(.60,.014,.027))
    silver=textile('Zipper metal',(.56,.64,.7))
    bsdf=silver.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value=.25
    bsdf.inputs['Metallic'].default_value=.9
    def obj(name,me):
        o=bpy.data.objects.new(name,me)
        col.objects.link(o)
        return o
    def loft(name,rows,mat,lookup=None,sub=1):
        if name.startswith(('Track jacket','Sleeve')):
            rows,index=drape.refine(rows,.0044)
            color=lookup
            lookup=lambda j,i:color(index[j],i)
            sub=1
        n=len(rows[0])
        m=bpy.data.meshes.new(name)
        m.from_pydata([tuple(p) for row in rows for p in row],[],
                      [(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
                       for j in range(len(rows)-1) for i in range(n)])
        for q in mat:
            m.materials.append(q)
        for i,p in enumerate(m.polygons):
            p.use_smooth=True
            p.material_index=lookup(i//n,i%n) if lookup else 0
        ob=obj(name,m)
        if sub:
            mod=ob.modifiers.new('Knit','SUBSURF')
            mod.levels=sub
            mod.render_levels=sub
        return ob
    def cord(name,coords,r,mat,loop=False):
        cu=bpy.data.curves.new(name,'CURVE')
        cu.dimensions='3D'
        cu.bevel_depth=r
        cu.bevel_resolution=2
        s=cu.splines.new('POLY')
        s.points.add(len(coords)-1)
        for p,v in zip(s.points,coords):
            p.co=(*v,1)
        s.use_cyclic_u=loop
        cu.materials.append(mat)
        return obj(name,cu)
    body=bpy.data.objects['Body']
    keep=body.vertex_groups.new(name='Above collar')
    # Match the original head and ear UV islands, including the entire animated jaw.
    # Mask before welding since the costume and the neck share several seam positions.
    from collections import defaultdict
    mesh=body.data
    uv=mesh.uv_layers.active.data
    edges=defaultdict(set)
    members=defaultdict(set)
    for p in mesh.polygons:
        coords=[tuple(round(v,5) for v in uv[i].uv) for i in p.loop_indices]
        for co in coords:
            edges[co].update(coords)
            members[co].add(p.index)
    while edges:
        stack={next(iter(edges))}
        group=set()
        while stack:
            cur=stack.pop()
            if cur in edges:
                group.update(members[cur])
                stack.update(edges.pop(cur))
        vs={i for p in group for i in mesh.polygons[p].vertices}
        if min(mesh.vertices[i].co.z for i in vs)>.9:
            keep.add(list(vs),1,'REPLACE')
    md=body.modifiers.new('Under jacket','MASK')
    md.vertex_group=keep.name
    md.threshold=.48
    bpy.context.view_layer.objects.active=body
    bpy.ops.object.modifier_move_to_index(modifier=md.name,index=1)
    bpy.data.objects['Arm_L_Gauntlet'].hide_render=True
    bpy.data.objects['Arm_L_Gauntlet'].hide_viewport=True
    bare=bpy.data.objects['Arm_R']
    bare.scale=(.72,.84,1)
    bare.location=(.035,-.039,0)
    group=bare.vertex_groups.new(name='Below cuff')
    group.add([p.index for p in bare.data.vertices if p.co.z<.578],1,'REPLACE')
    bare.modifiers.new('Inside sleeve','MASK').vertex_group=group.name
    # The glove-side shoulder rotates about the provided upper-arm pivot.
    angles=[2*pi*i/112 for i in range(112)]
    def section(x,y,z,cy,roll=0,waves=0):
        out=[]
        for a in angles:
            u=sin(a)
            w=waves*(.0024*sin(12*a+z*11)+.0017*sin(21*a-z*21))
            out.append(V(((x+w)*u,cy-(y+w)*cos(a),z+roll*u*u)))
        return out
    # Dimensions are measured on the supplied mesh before armature deformation.
    sizes=[
        (.143,.119,.52,.03,0,0),(.151,.124,.544,.03,0,0),(.151,.124,.55,.03,0,0),
        (.163,.131,.558,.03,.005,1),(.159,.129,.593,.03,.005,1),
        (.148,.129,.648,.03,.002,.9),(.155,.137,.718,.03,.01,.8),
        (.168,.143,.792,.035,.016,.6),(.179,.144,.842,.039,.023,.35),
        (.185,.14,.874,.043,.031,.22),(.187,.138,.888,.045,.031,.14),
        (.188,.137,.892,.046,.031,.14),(.188,.135,.9,.046,.031,.1),
        (.185,.128,.921,.05,.027,.17),(.178,.119,.943,.054,.024,.24),
        (.148,.105,.960,.054,.019,.12),(.112,.096,.965,.053,.012,.08),
        (.092,.092,.966,.052,.009,.02),(.087,.086,.966,.052,.004,0)]
    # The downward chevron meets the zipper, as in the supplied uniform reference.
    torso=[]
    for j,(x,y,z,cy,bow,ripple) in enumerate(sizes):
        width=.716 if j<15 else (.738 if j==15 else .826)
        row=section(x*width,y*.799,z,.8*cy,0,ripple*1.55)
        def shift(a):
            u=abs(sin(a))
            seams={6:.722,7:.773,8:.809,9:.818,10:.823,11:.829,12:.842,13:.857,14:.91,15:.94,16:.955,17:.964,18:.971}
            if j<6:
                return 0
            curve=.044*u*min(1,(j-5)/3,max(0,(15-j)/2))
            slope=.026*u**3*max(0,1-abs(j-15)/4)
            return seams[j]-z+curve-slope
        torso.append([p+V((0,0,shift(a))) for p,a in zip(row,angles)])
    loft('Track jacket • color block',torso,[blue,white,deep,red],
         lambda j,i:2 if j<2 else 1 if j==9 or j>=13 else 3 if j==11 else 0,2)
    # A white knit crew neck and an open, turned-down blue collar with piping.
    def collar(z,x,y,dip):
        return [V((x*sin(a),.032-y*cos(a),z-dip*max(cos(a),0)**5)) for a in angles]
    rows=[collar(*r) for r in [(.955,.075,.067,.007),(.968,.07,.071,.009),
                                  (.976,.064,.066,.008),(.974,.060,.063,.009),(.957,.056,.055,.006)]]
    loft('Crew neck',rows,[white,deep],lambda j,i:1 if j==3 else 0,2)
    purple=textile('Neck • shadow',(.118,.059,.145))
    loft('Neck insert',[section(.060,.065,.944,.036),section(.053,.057,.982,.04),section(.046,.052,1.018,.034),section(.036,.045,1.044,.024)],[purple])
    for side in (-1,1):
        # Sew each lapel as a double-sided curved panel, rolling around the neck.
        inner=[(.022,-.064,.934),(.033,-.055,.955),(.047,-.037,.979),
               (.059,-.016,.994),(.068,.023,.995),(.062,.066,.994),(.033,.099,.994),(0,.103,.994)]
        outer=[(.080,-.055,.931),(.083,-.047,.937),(.087,-.036,.944),
               (.092,-.018,.949),(.095,.024,.953),(.088,.076,.952),(.049,.117,.952),(0,.127,.952)]
        panel=[]
        for i,(l,r) in enumerate(zip(inner,outer)):
            line=[]
            for u in [0,.05,.38,.74,.94,1]:
                p=V(l).lerp(V(r),u)
                p.x*=side
                p.y-=.005*sin(pi*u)
                p.z+=.006*sin(pi*u)
                line.append(p)
            panel.append(line)
        me=bpy.data.meshes.new('Lapel')
        me.from_pydata([p for row in panel for p in row],[],[(i*6+j,i*6+j+1,i*6+j+7,i*6+j+6) for i in range(7) for j in range(5)])
        me.materials.append(blue)
        for p in me.polygons:
            p.use_smooth=True
        lapel=obj('Cobalt turn-down collar',me)
        lapel.modifiers.new('Turn','SUBSURF').render_levels=2
        lapel.modifiers.new('Lining','SOLIDIFY').thickness=.002
        cord('White binding',panel[0],.0016,white)
        cord('Collar seam',[V((0,-.070,.893))]+[row[0] for row in panel],.0022,white)
        cord('Zip edge',[V((0,-.071,.896)),V((side*.010,-.069,.92)),V((side*.023,-.064,.936))],.0011,deep)
    front=[row[0] for row in torso[:14]]+[V((0,-.068,.883)),V((0,-.066,.898))]
    for shift in (-.002,.002):
        cord('Zip tape',[v+V((shift,-.002,0)) for v in front],.0022,white)
    cord('Zip teeth',[v+V((0,-.004,0)) for v in front],.0011,silver)
    pull=V((0,-.073,.887))
    cord('Pull tab',[pull+V((.003*sin(a),.001*cos(a),.008*cos(a))) for a in angles],.00155,silver,True)
    # Chest patch follows the left-front tangent of the jacket.
    patch=V((-.065,-.0455,.908))
    u=V((.65,-.325,-.009))
    v=V((-.075,.246,.688))
    w=u.cross(v).normalized()
    def badge(r,z):
        return [patch+(u*sin(a)-v*cos(a))*r+w*z for a in angles]
    loft('School crest',[badge(.0225,-.002),badge(.0225,.001),badge(.019,.0016),badge(.0001,.0023)],[white,blue],
         lambda j,i:0 if j==1 else 1,0)
    cord('Crest piping',badge(.021,.0018),.00085,red,True)
    for flip in (-1,1):
        for level in range(2):
            cord('Open book',[patch+u*flip*.013*t+v*(-.008+.004*level+.004*sin(t*2))+w*.003 for t in [i/12 for i in range(13)]],.00124,white)
    star=[patch+(v*cos(a)+u*sin(a))*(.007 if j%2==0 else .0031)+v*.007+w*.003 for j,a in enumerate([j*pi/5 for j in range(10)])]
    cord('Star',star,.0016,white,True)
    for side in (-1,1):
        rings=[]
        profile=[(.042,.001),(.039,.030),(.027,.058),(.013,.074),(-.01,.079),(-.053,.075),(-.061,.074),(-.067,.075),(-.072,.074),(-.077,.072),
                 (-.091,.070),(-.125,.066),(-.151,.07),(-.165,.061),(-.177,.067),(-.19,.061),(-.204,.053)]
        if side==-1:
            profile.extend([(-.22,.058),(-.25,.058),(-.308,.054),(-.326,.056),(-.335,.046),(-.36,.046)])
        else:
            profile[-3:]=[(-.174,.06),(-.186,.052),(-.199,.042),(-.208,.027),(-.211,.001)]
        for j,(height,r) in enumerate(profile):
            z=.9214+height
            x=side*(.115-.17*height-.014*max(0,1-j/5)+(.045*min(1,max(0,-height/.19)) if side==1 else 0))
            r*=.764
            y=.047-.044*height-.29*max(0,-height-.19)
            row=[]
            for a in angles:
                fold=(.0014*sin(9*a+j*.5)+.0019*cos(5*a-j*.4))*(1.+.6*(j>6))
                row.append(V((x+(r+fold)*sin(a),y-(r+fold)*cos(a),z+.0032*sin(4*a+j))))
            rings.append(row)
        def stripe(j,i):
            index=i if side==1 else 111-i
            if side==-1 and j>=len(profile)-2:
                return 2
            return 1 if j<5 or j==6 or j==8 or 9<=index<=12 else 0
        ob=loft('Sleeve • '+str(side),list(reversed(rings)),[blue,white,deep],
                lambda j,i:stripe(len(profile)-2-j,i),2)
        if side==1:
            m=ob.modifiers.new('Shoulder rotation','ARMATURE')
            m.object=bpy.data.objects['Titan • performance']
            arm=ob.vertex_groups.new(name='mixamorig:LeftArm')
            rest=ob.vertex_groups.new(name='Anchor')
            for p in ob.data.vertices:
                alpha=max(0,min(1,(.976-p.co.z)/.076))
                arm.add([p.index],alpha,'REPLACE')
                rest.add([p.index],1-alpha,'REPLACE')

    drape.dress(col)
