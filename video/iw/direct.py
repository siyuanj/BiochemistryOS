"""Build the course finale from the supplied rig. All lengths use the source scale."""
from math import pi, radians, sin, cos, exp
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import refine

import bpy
from mathutils import Matrix, Vector as V, Quaternion as Q

sc = bpy.context.scene
out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
assert out != Path(bpy.data.filepath).resolve() and out.suffix == '.blend'
dg = bpy.context.evaluated_depsgraph_get()
obs = bpy.data.objects
old = list(obs)
vanilla = obs['Armature.001']
glove = obs['Object_14.001']
fingers = ('thumb','index','middle','ring','pinky')
chains = {f: sorted(b.name for b in glove.pose.bones if b.name.startswith(f+'_CTRL_JNT')) for f in fingers}
piv = {b.name:o.matrix_world @ b.head for o in (vanilla,glove) for b in o.pose.bones}
upper, fore, head, neck = ['mixamorig:'+n for n in ('LeftArm','LeftForeArm','Head','Neck')]
S,E,W = piv[upper],piv[fore],piv['wrist_CTRL_JNT_01']
X,Y,Z = V((1,0,0)),V((0,1,0)),V((0,0,1))
def rot(axis,a):
    return Q(axis,radians(a))

def frame(up,back):
    u = up.normalized()
    l = u.cross(back).normalized()
    return Matrix((l.cross(u),l,u)).transposed().to_quaternion()

# Preserve evaluated UVs, split normals and weights, while removing the nested IK rig.
def copy_mesh(name):
    ev = obs[name].evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
    me.transform(ev.matrix_world)
    return me,[g.name for g in ev.vertex_groups]

body = ['Body','Arm_L_Gauntlet','Arm_R','Boot_L','Boot_R','Pants','Eye_L','Eye_R']
hand,cuff = 'Object_18.002','Object_18.003'
ids = [21,30,33,36,27,24]
native=refine.expressions(obs["Body"],dg)
raw = {k:copy_mesh(k) for k in body+[hand,cuff]+[f'Object_{k}.002' for k in ids]}
for ob in old:
    obs.remove(ob,do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
sc.animation_data_clear()
sc.timeline_markers.clear()
sc.use_nodes=False
sc.render.use_sequencer=False
sc.render.use_compositing=True
sc.world = bpy.data.worlds.new('Nebula')
sc.world.use_nodes=True
sc.frame_start,sc.frame_end = 44,359
sc.render.fps,sc.render.fps_base = 30,1
sc.render.engine='CYCLES'
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=1920,1080,100
sc.render.pixel_aspect_x=sc.render.pixel_aspect_y=1
sc.render.use_border=False
sc.render.film_transparent=False
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.color_depth='8'
sc.render.image_settings.compression=12
sc.cycles.device='CPU'
sc.cycles.samples=8
sc.cycles.max_bounces=3
sc.cycles.diffuse_bounces=1
sc.cycles.glossy_bounces=2
sc.cycles.sample_clamp_indirect=3
sc.cycles.use_denoising=True
sc.cycles.use_adaptive_sampling=False
sc.render.use_persistent_data=True
sc.render.use_motion_blur=False
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=0
sc.view_settings.gamma=1
sc.view_settings.use_curve_mapping=False

def collection(name):
    c=bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c

actors=collection('01 • Titan   /   FK')
jewels=collection('02 • Five apps + kernel')
cinema=collection('03 • Cameras')
lights=collection('04 • Lighting')
dust=collection('05 • Embers')
def new(name,data,coll=actors):
    ob=obs.new(name,data)
    coll.objects.link(ob)
    ob.rotation_mode='QUATERNION'
    return ob

def key(o,prop,val,t):
    setattr(o,prop,val)
    o.keyframe_insert(data_path=prop,frame=t)

rig = new('Titan • performance',bpy.data.armatures.new('Rebound skeleton'))
rig.show_in_front=False
rig.data.display_type='STICK'
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bones=rig.data.edit_bones
def joint(name,p,parent=None):
    b=bones.new(name)
    b.head=p
    b.tail=p+Y*.024
    if parent:
        b.parent=bones[parent]

joint('Anchor',V((0,0,.6)))
joint(upper,S,'Anchor')
joint(fore,E,upper)
joint(neck,piv[neck],'Anchor')
joint(head,piv[head],neck)
for chain in chains.values():
    assert len(chain)==3
    for i,b in enumerate(chain):
        joint(b,piv[b],chain[i-1] if i else fore)
bpy.ops.object.mode_set(mode='OBJECT')
rig.select_set(False)
pb=rig.pose.bones
for b in pb:
    b.rotation_mode='QUATERNION'

def bind(k):
    me,names=raw[k]
    ob=new(k,me)
    original = [[(g.group,g.weight) for g in v.groups] for v in me.vertices]
    # Rebuild indices explicitly for source meshes with unrelated vertex group tables.
    for name in names:
        ob.vertex_groups.new(name=name)
    ob.vertex_groups.clear()
    rest=fore if k in (cuff,hand) else 'Anchor'
    used={n:ob.vertex_groups.new(name=n) for n in pb.keys()}
    for idx,entries in enumerate(original):
        weights={}
        for j,w in entries:
            n=names[j] if names[j] in used else rest
            weights[n]=weights.get(n,0)+w
        if not weights:
            weights[rest]=1
        for n,w in weights.items():
            used[n].add([idx],min(1,w),'REPLACE')
    ob.modifiers.new('Articulation','ARMATURE').object=rig
    return ob

cast={k:bind(k) for k in body+[hand,cuff]}
print('MODEL',[(k,len(o.data.vertices)) for k,o in cast.items()],flush=True)

def smooth(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)

def ramp(t,a,b):
    return smooth((t-a)/(b-a))

def curve(t,*pairs):
    for (a,v),(b,w) in zip(pairs,pairs[1:]):
        if t<=b:
            return v+(w-v)*ramp(t,a,b)
    return pairs[-1][1]

refine.face(cast,native,curve,key)
refine.plate(cast)

# The rest frame uses the wrist-elbow axis. Finger flexion has a separate hinge.
base=frame(W-E,X)
hinge=V((.025,-1,.12)).normalized()
axis=V((.12,-.14,-1)).normalized()
forward=axis.cross(-hinge).normalized()
thumbtip=V((.171,-.036,.514))
midtip=V((.248,-.015,.429))
def flex(a,b,c,lateral=0):
    return [rot(forward,-lateral) @ rot(-hinge,a),rot(-hinge,b),rot(-hinge,c)]

def tips(f,qs,p):
    for n,q in reversed(list(zip(chains[f],qs))):
        p=piv[n]+q@(p-piv[n])
    return p

def close_hand(params):
    a,b,c,d,e,g,h=params
    mid=flex(a,b,c,d)
    th=[rot(forward,-e)@rot(hinge,g),rot(hinge,h),rot(hinge,-4)]
    return th,mid

# Fit the pads, not the raw bone tails. Keep the middle finger on the index side of the thumb.
def solve():
    ref=[32,37,9,0,1,20,4]
    spread=[14,13,6,9,14,17,11]
    def error(x):
        th,mi=close_hand(x)
        m=tips('middle',mi,midtip)
        a=tips('thumb',th,thumbtip)
        delta=m-a-(axis*.019-forward*.003-hinge*.006)
        return delta.length_squared*1e6+sum(((p-r)/s)**2 for p,r,s in zip(x,ref,spread))
    x=ref[:]
    for step in (8,4,2,1,.5,.25,.125):
        for _ in range(30):
            choices=[x]+[[v+(d if j==i else 0) for j,v in enumerate(x)] for i in range(7) for d in (-step,step)]
            y=min(choices,key=error)
            if y==x:
                break
            x=y
    th,mi=close_hand(x)
    print('CONTACT',x,error(x),tips('middle',mi,midtip),tips('thumb',th,thumbtip),flush=True)
    return th,mi

pinch,loaded=solve()
def interp(a,b,v):
    return [qa.slerp(qb,v) for qa,qb in zip(a,b)]

def motion(t):
    lift=ramp(t,63,111)
    up=ramp(t,193,251)
    load=ramp(t,263,312)
    release=curve(t,(44,0),(326,0),(333,.10),(337,.35),(342,1))
    recoil=curve(t,(44,0),(338,0),(345,1),(359,.36))
    ang=curve(t,(44,-64),(68,-60),(112,-39),(178,-36),(207,-39),(257,-14),(331,-11),(346,-13),(359,-12))
    az=curve(t,(44,19),(115,13),(183,12),(251,21),(328,19),(352,21))
    a,z=radians(ang),radians(az)
    q1=(E-S).rotation_difference(V((sin(z)*cos(a),-cos(z)*cos(a),sin(a))))
    elbow=S+q1@(E-S)
    turn=curve(t,(44,-39),(117,-22),(161,1),(193,-6),(242,-16),(286,-67),(335,-91),(346,-76),(359,-79))
    along=V((.01-.10*up+.065*recoil,-.38+.25*lift+.14*up+.12*recoil,1))
    q2=frame(along,rot(Z,turn)@(-Y))@base.inverted()
    look=ramp(t,190,258)
    resolve=ramp(t,245,276)
    hq=rot(Z,23-15*look-6*resolve+2*recoil)@rot(X,18-11*look-3.7*resolve-5*recoil+sin(t*.04)*1.3)@rot(Y,-3+5*look-3.8*resolve)
    curl=ramp(t,212,284)
    qs={
        'thumb':interp(interp([rot(hinge,6),Q(),Q()],pinch,load),[rot(forward,-25)@rot(hinge,10),rot(hinge,28),rot(hinge,4)],release),
        'middle':interp(interp(flex(-6,3,1),loaded,load),flex(82,59,18,-5),release),
        'index':flex(-7-6*load-9*recoil,5+2*load-4*recoil,3,6+4*load),
        'ring':flex(2+48*curl,6+44*curl,2+17*curl,-4),
        'pinky':flex(4+60*curl,9+51*curl,3+20*curl,-8)
    }
    pose={upper:q1,fore:q1.inverted()@q2,neck:Q().slerp(hq,.24),head:Q().slerp(hq,.76)}
    for finger,angles in qs.items():
        pose.update(zip(chains[finger],angles))
    def move(p):
        return elbow+q2@(p-E)
    contact=move((tips('thumb',qs['thumb'],thumbtip)+tips('middle',qs['middle'],midtip))*.5)
    return pose,q2,move,contact

previous={}
for t in list(range(44,326,3))+list(range(326,360)):
    pose,q2,move,contact=motion(t)
    for n,q in pose.items():
        if n in previous and q.dot(previous[n])<0:
            q.negate()
        key(pb[n],'rotation_quaternion',q,t)
        previous[n]=q

def camera(name,start):
    data=bpy.data.cameras.new(name)
    data.clip_start=.008
    data.clip_end=40
    data.sensor_width=36
    data.dof.use_dof=True
    data.dof.aperture_blades=7
    obj=new(name,data,cinema)
    marker=sc.timeline_markers.new(name,frame=start)
    marker.camera=obj
    return obj

a,b,c=camera('I   /   Assembly',44),camera('II   /   The Titan',191),camera('IV   /   Release',282)
portrait=camera('III   /   Resolve',241)
sc.camera=a

def shot(cam,t,target,offset,lens,fstop,focus=None):
    p=target+V(offset)
    q=(target-p).to_track_quat('-Z','Y')
    key(cam,'location',p,t)
    key(cam,'rotation_quaternion',q,t)
    key(cam.data,'lens',lens,t)
    key(cam.data.dof,'aperture_fstop',fstop,t)
    key(cam.data.dof,'focus_distance',((focus if focus is not None else target)-p).dot(q@(-Z)),t)
    return p,q,lens

center=V((.271,.020,.55))
def camera_a(t):
    _,q,move,_=motion(t)
    down=ramp(t,54,111)
    push=ramp(t,103,191)
    target=move(center)+V((.005,0,.029+.373*(1-down)+.013*push))
    return shot(a,t,target,(.139+.024*push,-.53+.095*push,.018-.06*push),44+8*push,5.6,move(center).lerp(target+V((.044,-.192,.005)),1-down))

for t in range(191,274,2):
    push=ramp(t,191,274)
    target=V((.075+.012*push,-.05,1.00+.084*push))
    shot(b,t,target,(.23-.17*push,-.89+.116*push,-.09+.055*push),49+2*push,12,V((0,-.044,1.07)))

for t in range(241,283):
    progress=ramp(t,232,292)
    target=V((.039-.019*progress,-.036,1.061+.005*progress))
    shot(portrait,t,target,(.108-.056*progress,-.598+.037*progress,-.024+.016*progress),67+3*progress,6.3,V((.002,-.042,1.084)))

for t in range(273,360):
    _,q,move,contact=motion(t)
    push=ramp(t,273,336)
    shake=exp(-max(0,t-342)/4)*.004 if t>=342 else 0
    target=motion(min(t,337))[3]+V((-.019+.004*push+shake*sin(t*2),0,-.004+.023*push+shake*cos(t*1.4)))
    shot(c,t,target,(.12-.149*push,-.401+.032*push,.025+.046*push),56+7*push,8,motion(min(t,337))[3])

def light(name,loc,energy,col,size,goal=None):
    data=bpy.data.lights.new(name,'AREA' if goal is not None else 'POINT')
    data.energy=energy
    data.color=col
    ob=new(name,data,lights)
    ob.location=loc
    if goal is not None:
        data.shape='DISK'
        data.size=size
        ob.rotation_quaternion=(V(goal)-V(loc)).to_track_quat('-Z','Y')
    else:
        data.shadow_soft_size=size
    return ob

light('Key • amber',(-.38,-.47,1.53),11,(1,.77,.62),.39,(.12,-.07,1))
light('Fill • sky',(.54,-.36,1.27),3.4,(.37,.55,1),.31,(.13,0,1))
light('Rim • ice',(-.19,.26,1.30),16,(.22,.58,1),.26,(0,0,1))
light('Rim • fire',(.47,.1,1.06),9,(1,.35,.08),.21,(.13,-.1,1))
light('Return',(.04,-.51,.63),1.1,(.95,.54,.38),.32,(.12,0,1))
light('Catchlight',(-.07,-.41,1.115),.46,(.92,.89,1),.046,(0,-.04,1.08))
def material(name,col,strength,metal=.1):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    node=m.node_tree.nodes.get('Principled BSDF')
    for k,v in [('Base Color',(*col,1)),('Metallic',metal),('Roughness',.19),
                ('Emission Color',(*col,1)),('Emission Strength',strength)]:
        node.inputs[k].default_value=v
    return m,node.inputs['Emission Strength']

def average(me):
    return sum((v.co for v in me.vertices),V())/len(me.vertices)

colors=[(.01,1,.18),(.012,.21,1),(1,.008,.015),(1,.17,.007),(.52,.016,1),(1,.58,.038)]
gem=[]
for i,n in enumerate(ids):
    me=raw[f'Object_{n}.002'][0]
    ctr=average(me)
    me.transform(Matrix.Translation(-ctr))
    me.materials.clear()
    name=['Time','Space','Reality','Soul','Power','Mind'][i]
    mat,glow=material(name,colors[i],.48,.42)
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth=False
        poly.material_index=0
    stone=new(name,me,jewels)
    flare=light(name+' • aura',ctr,0,colors[i],.014)
    refine.cut(stone,i,colors[i],material,new,jewels)
    gem.append((stone,ctr,flare,glow))

for t in range(44,360):
    p,q,lens=camera_a(t) if t<=191 else (V(),Q(),55.)
    pose,turn,move,contact=motion(t)
    for i,(stone,ctr,flare,glow) in enumerate(gem):
        arrive=117+i*9 if i<5 else 171
        v=ramp(t,arrive-44,arrive)
        dest=move(ctr)
        normal=turn@base@X
        orientation=turn
        scale=1
        if i<5 and t<arrive:
            fan=ramp(t,55,97)
            dx=(i-2)*(.13+.031*fan)
            dy=.018+(.184-.04*abs(i-2))*fan
            pos=p+q@V((dx*.345*36/lens,dy*.345*36/lens,-.345))
            loc=pos.lerp(dest,v)+q@V((.016*sin(pi*v)*(i-2),.037*sin(pi*v),.03*sin(pi*v)))
            scale=1+(1-v)*((1.05 if i==0 else .62)+.17*fan)
            orientation=(q@rot(X,90)@rot(Z,90)@base.inverted()).slerp(turn,v)@rot(axis,360*fan)
        elif i==5:
            loc=dest
            scale=.001+.999*ramp(t,158,171)
        else:
            loc=dest
        pulse=exp(-((t-arrive)/4)**2)
        charge=ramp(t,292,340)
        blast=exp(-((t-345)/5)**2)
        key(stone,'location',loc,t)
        key(stone,'rotation_quaternion',orientation,t)
        key(stone,'scale',V((1,1,1))*scale*(1+.16*pulse),t)
        key(glow,'default_value',.36+2.7*pulse+1.35*charge+9*blast,t)
        key(flare,'location',loc+normal*.011,t)
        key(flare.data,'energy',(.002+.026*pulse+.006*charge+.12*blast)*min(1,scale),t)
    if t in [44,100,153,191,245,273,310,339,342,350]:
        print('POSE',t,move(center),contact,flush=True)

flash=light('Discharge',motion(338)[3],0,(1,.69,.27),.016)
for t,val in [(44,0),(300,0),(326,.004),(339,.009),(341,.02),(342,.42),(345,1.85),(353,4),(359,8)]:
    key(flash.data,'energy',val,t)

world=sc.world.node_tree
bg=world.nodes.get('Background')
bg.inputs[0].default_value=(.024,.042,.098,1)
bg.inputs[1].default_value=.55
from atmosphere import add
add(sc,dust,new,key,motion(338)[3])
sc.use_nodes=True
nt=sc.node_tree
nt.nodes.clear()
rl=nt.nodes.new('CompositorNodeRLayers')
gl=nt.nodes.new('CompositorNodeGlare')
gl.glare_type='FOG_GLOW'
gl.quality='MEDIUM'
gl.threshold=1.6
gl.size=7
gl.mix=-.47
co=nt.nodes.new('CompositorNodeComposite')
rl.location=(-300,30)
co.location=(300,30)
nt.links.new(rl.outputs['Image'],gl.inputs['Image'])
nt.links.new(gl.outputs[0],co.inputs[0])
sc.render.filepath='//frames/'
sc.frame_set(231)
sc.camera=b
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            s=area.spaces.active
            s.overlay.show_overlays=False
            s.region_3d.view_perspective='CAMERA'
            s.shading.type='SOLID'
            s.shading.color_type='TEXTURE'
for m in bpy.data.materials:
    m.use_fake_user=False
for im in bpy.data.images:
    im.use_fake_user=False
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.data.use_autopack=False
for im in list(bpy.data.images):
    if im.source=="FILE" and not im.packed_file:
        print("External image",im.name,im.users,flush=True)
        if "givemechecker" in im.filepath:
            bpy.data.images.remove(im,do_unlink=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
