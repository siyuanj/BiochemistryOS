"""A distant nebula, floating cinders, and a burst at the contact point."""
from math import sin, cos, pi
import random
import bpy
from mathutils import Vector as V

def add(sc, dust, new, key, contact):
    rng=random.Random(20261222)
    nt=sc.world.node_tree
    node=nt.nodes.new
    link=nt.links.new
    xyz=node('ShaderNodeTexCoord')
    bg=nt.nodes.get('Background')
    tex=node('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value=3.4
    tex.inputs['Detail'].default_value=6
    tex.inputs['Roughness'].default_value=.67
    tex.inputs['Distortion'].default_value=.49
    ramp=node('ShaderNodeValToRGB')
    colors=ramp.color_ramp
    colors.elements.remove(colors.elements[1])
    colors.elements[0].position=.24
    colors.elements[0].color=(.003,.007,.021,1)
    for point,color in [(.4,(.014,.026,.062)),(.54,(.039,.072,.145)),(.66,(.11,.135,.29)),(.8,(.33,.18,.47))]:
        colors.elements.new(point).color=(*color,1)
    link(xyz.outputs['Normal'],tex.inputs['Vector'])
    link(tex.outputs['Fac'],ramp.inputs['Fac'])
    link(ramp.outputs['Color'],bg.inputs['Color'])
    xyz.location=(-850,0)
    tex.location=(-640,0)
    ramp.location=(-390,0)
    def fire(name,col,energy):
        m=bpy.data.materials.new(name)
        m.use_nodes=True
        nodes=m.node_tree.nodes
        em=nodes.new('ShaderNodeEmission')
        em.inputs[0].default_value=(*col,1)
        em.inputs[1].default_value=energy
        m.node_tree.links.new(em.outputs[0],nodes['Material Output'].inputs[0])
        m.cycles.emission_sampling='NONE'
        return m
    palette=[fire('Motes • '+str(i),c,e) for i,(c,e) in enumerate([
        ((.37,.59,1),1.1),((1,.4,.07),2.1),((.57,.74,1),4),((1,.75,.28),7),((1,.82,.52),35)])]
    def field(name,parts):
        verts,faces,slots=[],[],[]
        for x,y,z,w,h,theta,k in parts:
            v=V((x,y,z))
            along=V((cos(theta),0,sin(theta)))*h
            across=V((-sin(theta),0,cos(theta)))*w
            j=len(verts)
            verts.extend([v+along,v+across,v-along,v-across])
            faces.append([j,j+1,j+2,j+3])
            slots.append(k)
        me=bpy.data.meshes.new(name)
        me.from_pydata(verts,[],faces)
        for m in palette:
            me.materials.append(m)
        for poly,k in zip(me.polygons,slots):
            poly.material_index=k
        ob=new(name,me,dust)
        ob.visible_diffuse=False
        ob.visible_glossy=False
        ob.visible_shadow=False
        return ob
    for i in range(3):
        parts=[]
        for _ in range(470 if i==0 else 145):
            w=rng.uniform(.00035,.0013)*(1 if i==0 else .85)
            k=rng.choices([0,1,2,3],[54,25,17,4])[0]
            parts.append((rng.uniform(-1,1),rng.uniform(.2,.96),rng.uniform(.36,1.94),w,w*rng.uniform(1,2.7),rng.uniform(.85,1.45),k))
        ob=field('Orbit '+str(i+1),parts)
        key(ob,'location',(0,0,0),44)
        key(ob,'location',(.04*i,0,.017+.089*i),359)
    streaks=[]
    for i in range(120):
        theta=rng.uniform(0,2*pi)
        mag=rng.uniform(.03,.225)
        w=rng.uniform(.0001,.00044)
        streaks.append((cos(theta)*mag,rng.uniform(-.058,.017),sin(theta)*mag,w,w*rng.uniform(2,29),theta,rng.choice([1,3,3,4])))
    ob=field('Snap • fragments',streaks)
    ob.location=contact+V((0,-.033,0))
    for t,s in [(44,.00001),(341,.00001),(342,.13),(345,.63),(350,1.02),(359,1.44)]:
        key(ob,'scale',(s,s,s),t)
