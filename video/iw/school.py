"""Restage the four-shot animation in a daylit classroom with a silent reaction beat."""
from pathlib import Path
from math import pi,cos,sin,radians
import sys
import bpy
from mathutils import Vector as V, Quaternion as Q
sys.path.insert(0,str(Path(__file__).resolve().parent))
import uniform

sc=bpy.context.scene
out=Path(sys.argv[-1]).resolve()
assert out.suffix=='.blend' and out!=Path(bpy.data.filepath).resolve()
uniform.add(sc)
col=bpy.data.collections.new('07 • Classroom')
sc.collection.children.link(col)
def new(name,data):
    ob=bpy.data.objects.new(name,data)
    col.objects.link(ob)
    return ob
def paint(name,c,glow=0,r=.59):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*c,1)
    m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*c,1)
    p.inputs['Roughness'].default_value=r
    p.inputs['Emission Color'].default_value=(*c,1)
    p.inputs['Emission Strength'].default_value=glow
    return m
def box(name,xyz,size,mat,r=.002):
    me=bpy.data.meshes.new(name)
    a,b,c=[s*.5 for s in size]
    me.from_pydata([(-a,-b,-c),(a,-b,-c),(a,b,-c),(-a,b,-c),(-a,-b,c),(a,-b,c),(a,b,c),(-a,b,c)],[],
                    [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    o=new(name,me)
    o.location=xyz
    me.materials.append(mat)
    if r:
        md=o.modifiers.new('Rounded corners','BEVEL')
        md.segments=2
        md.width=r
    return o
def stroke(name,coords,mat,w=.0024,loop=False):
    cu=bpy.data.curves.new(name,'CURVE')
    cu.dimensions='3D'
    cu.bevel_depth=w
    cu.bevel_resolution=1
    sp=cu.splines.new('POLY')
    sp.points.add(len(coords)-1)
    for p,x in zip(sp.points,coords):
        p.co=(*x,1)
    sp.use_cyclic_u=loop
    cu.materials.append(mat)
    return new(name,cu)
def light(name,pos,target,size,power,c):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=power
    data.size=size
    data.color=c
    ob=new(name,data)
    ob.location=pos
    ob.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
    return ob
moss=paint('Chalkboard',(.009,.071,.055),.45)
chalk=paint('Chalk • white',(.77,.83,.79),.40)
ochre=paint('Chalk • yellow',(1,.72,.18),.6)
cream=paint('Plaster',(.58,.422,.276),.24)
mint=paint('Enamel',(.38,.27,.196),.18)
pine=paint('School desk',(.39,.189,.067),.1)
oak=paint('Frame',(.27,.105,.028),.17)
iron=paint('Painted iron',(.075,.12,.16),.15)
glass=paint('Daylight',(.74,.91,1),3.6)
paper=paint('Textbook pages',(.87,.83,.69),.28)
books=[paint('Copybook '+str(i),c,.25) for i,c in enumerate([(.026,.23,.58),(.52,.045,.032),(.027,.31,.23),(.89,.49,.07)])]
box('Back wall',(0,1.112,1.0),(4,.035,2.6),cream)
box('Green wainscoting',(0,1.082,.415),(3.97,.035,.83),mint)
box('Lower trim',(0,1.051,.826),(3.7,.024,.018),oak)
# Shallow set behind the desks. Keep the wall uncluttered around the reaction.
jamb=paint('Walnut trim',(.122,.056,.028),.1)
door=paint('Painted classroom door',(.032,.104,.084),.16)
pane=paint('Corridor glass',(.18,.22,.26),.15)
brass=paint('Brushed steel',(.48,.35,.19),.08,.26)
box('Door surround',(.40,1.031,.775),(.673,.086,1.55),jamb)
box('Door',(.4,.978,.757),(.618,.043,1.506),door)
box('Transom trim',(.4,.948,1.362),(.546,.038,.203),iron)
box('Transom',(.4,.923,1.362),(.518,.016,.173),pane)
box('Transom bar',(.39,.91,1.362),(.015,.022,.176),iron)
box('Name plate',(.4,.945,1.105),(.101,.018,.049),brass)
box('Door handle',(.64,.93,.822),(.028,.079,.13),brass)
box('Handle',(.597,.894,.854),(.104,.029,.023),brass)
for i in range(2):
    box('Light switch',(-.061+i*.052,1.051,1.01),(.046,.042,.063),paper)
    box('Switch face',(-.061+i*.052,1.023,1.01),(.028,.016,.042),cream)
box('Bulletin board',(-.474,1.042,1.166),(.433,.042,.575),jamb)
box('Bulletin paper',(-.474,1.008,1.166),(.401,.038,.543),paper)
for side in (-1,1):
    x=-.474+.096*side
    box('Notice header',(x,.983,1.382),(.125,.008,.021),books[1])
    for i in range(12):
        box('Schedule',(x,.984,1.331-i*.034),(.13+.014*sin(i),.008,.004),oak)
for x in (-1.045,1.116):
    box('Casement',(x,1.04,1.19),(.50,.032,1.07),glass)
    for u in (-.255,0,.255):
        box('Frame',(x+u,1.002,1.19),(.021,.04,1.1),cream)
    for z in (.65,1.01,1.38,1.73):
        box('Sash',(x,.994,z),(.53,.035,.024),cream)
for j,y in enumerate([.39,.82]):
    for i,x in enumerate([-.71,-.338,.075,.462,.852]):
        box('Wooden desktop',(x,y,.68),(.36,.254,.031),pine,.011)
        box('Apron',(x,y,.628),(.334,.215,.085),oak,.004)
        for side in (-1,1):
            box('Desk leg',(x+side*.14,y-.089,.366),(.019,.022,.568),iron)
            box('Chair post',(x+side*.106,y-.184,.662),(.016,.018,.32),iron)
        box('Chair back',(x,y-.185,.808),(.255,.022,.104),pine,.008)
        for k in range(2+(i+2*j)%4):
            dx=x-.044+.01*sin(i+k)
            box('Book',(dx,y,.708+.02*k),(.15,.118,.018),paper)
            box('Spine',(dx,y-.061,.708+.02*k),(.155,.009,.02),books[(i+k+j)%4])
            box('Cover',(dx,y,.718+.02*k),(.155,.125,.003),books[(i+k+j)%4])
bpy.data.collections['05 • Embers'].hide_render=True
bpy.data.collections['05 • Embers'].hide_viewport=True
sparks=bpy.data.objects['Snap • fragments']
col.objects.link(sparks)
bpy.data.collections['05 • Embers'].objects.unlink(sparks)
light('Soft window',(-.91,-.24,1.49),(0,.4,.92),.89,26,(1,.91,.79))
light('Sun on wall',(.72,.32,1.69),(-.33,1,1.24),.75,9,(1,.77,.51))
world=bpy.data.worlds.new('Daylight')
world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.42,.422,.478,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.42
sc.world=world
for n in ('Key • amber','Fill • sky','Rim • ice','Rim • fire','Return'):
    bpy.data.objects[n].data.energy*=.63
for n in ('Rim • fire','Rim • ice'):
    bpy.data.objects[n].data.color=(1,.84,.68) if 'fire' in n else (.80,.86,1)
sc.view_settings.exposure=-.33

def val(t,*knots):
    for (s,x),(e,y) in zip(knots,knots[1:]):
        if t<=e:
            f=max(0.,min(1.,(t-s)/(e-s)))
            return x+(y-x)*f*f*(3-2*f)
    return knots[-1][1]
def key(ob,prop,v,t):
    setattr(ob,prop,v)
    ob.keyframe_insert(data_path=prop,frame=t)
def rot(axis,d):
    return Q(axis,radians(d))
rig=bpy.data.objects['Titan • performance']
face=bpy.data.objects['Body'].data.shape_keys.key_blocks
markers=sorted(sc.timeline_markers,key=lambda m:m.frame)
a,b,c,d=[m.camera for m in markers]
sc.timeline_markers.clear()
sc.timeline_markers.new('Continuous • pull back',frame=44).camera=a
sc.camera=a
def vec_at(ob,path,t,n=3):
    fc=ob.animation_data.action.fcurves
    return tuple(fc.find(path,index=j).evaluate(t) for j in range(n))
prior={}
for t in range(44,154):
    prior[t]=(V(vec_at(a,'location',t)),Q(vec_at(a,'rotation_quaternion',t,4)),vec_at(a.data,'lens',t,1)[0])
for cam in (a,b,c,d):
    cam.animation_data_clear()
    cam.data.animation_data_clear()
for t in range(150,360):
    smile=val(t,(150,0),(240,0),(246,.08),(257,.95),(270,1),(286,.8),(335,.72),(343,.27),(359,.58))
    yaw=val(t,(150,23),(189,23),(203,-27),(210,-21),(235,-20),(247,21),(263,18),(288,17))
    pitch=val(t,(150,17.6),(191,18),(205,3),(220,6),(232,1),(245,11),(266,1.2),(288,2.6),(334,2),(345,-4),(359,0))
    roll=val(t,(150,-3),(190,-3),(215,6),(239,4),(247,-1),(266,-6),(288,-1.8))
    quat=rot((0,0,1),yaw)@rot((1,0,0),pitch)@rot((0,1,0),roll)
    for name,amt in [('Neck',.24),('Head',.76)]:
        key(rig.pose.bones['mixamorig:'+name],'rotation_quaternion',Q().slerp(quat,amt),t)
    for side,sign in [('L',1),('R',.54)]:
        eye=bpy.data.objects['Eye_'+side].data.shape_keys.key_blocks
        key(eye['Aim • hand'],'value',val(t,(150,.66),(186,.75),(191,-.76),(212,-.51),(229,-.73),(234,.91),(245,-.09),(275,.06)),t)
        key(eye['Aim • down'],'value',val(t,(150,.25),(189,.31),(199,.02),(232,.03),(246,-.24),(262,.04),(281,-.07)),t)
        surprise=val(t,(150,0),(193,0),(211,.04),(226,.02),(231,.57),(238,.38),(244,0),(268,.10),(288,0))
        mad=val(t,(150,.15),(189,.13),(217,.62),(226,.66),(236,.04),(245,.58),(268,.22),(288,.26))
        blink=val(t,(150,0),(193,0),(195,1),(199,0),(239,0),(242,1),(245,0))
        for k,v in [('Blink',blink),('Sup',surprise*(.72 if side=='L' else 1)),('Mad1',mad),('Mad2',mad*.21),('Smi',sign*smile)]:
            key(face[side+k],'value',v,t)
    key(face['Resolve • lip corner'],'value',smile,t)
for obsolete in (b,c,d):
    bpy.data.objects.remove(obsolete,do_unlink=True)
a.name='One take • five apps'
for t in range(44,360):
    # Measured positions of the six stone sockets follow the deforming hand.
    hub=V(vec_at(bpy.data.objects['Mind'],'location',t))
    reveal=val(t,(44,0),(174,0),(224,1))
    lower=val(t,(44,0),(55,0),(107,1))
    rise=val(t,(44,0),(210,0),(258,1))
    hold=val(t,(44,0),(243,0),(301,1),(338,1),(356,.58))
    focus=val(t,(44,0),(81,0),(130,1))
    close_target=hub+V((.006,-.005,.022+.195*(1-lower)))
    wide_target=V((.081+.020*hold,-.052,.959+.063*rise+.043*hold))
    target=close_target.lerp(wide_target,reveal)
    near=V((-.138+.039*focus,-.323+.021*focus,.02-.035*focus))
    wide=V((.118+.094*hold,-.951+.205*hold,.022+.027*hold))
    off=near.lerp(wide,reveal)
    q=(-off).to_track_quat('-Z','Y')
    pos=target+off
    lens=(58+4*focus)*(1-reveal)+(41.5+6.1*hold)*reveal
    key(a,'location',pos,t)
    key(a,'rotation_quaternion',q,t)
    key(a.data,'lens',lens,t)
    key(a.data.dof,'aperture_fstop',13-3*focus-2*reveal,t)
    depth=.227-.044*focus
    key(a.data.dof,'focus_distance',depth*(1-focus)+focus*(off.length-.014-.012*reveal),t)
    if t<154:
        for i,k in enumerate(('Time','Space','Reality','Soul','Power')):
            landing=117+i*9
            if t>=landing:
                continue
            v=val(t,(44,0),(landing-44,0),(landing,1))
            fan=val(t,(44,0),(55,0),(94,1))
            dx=(i-2)*(.13+.033*fan)
            dy=.011+(.191-.035*abs(i-2))*fan
            gem=bpy.data.objects[k]
            light=bpy.data.objects[k+' • aura']
            old=V(vec_at(gem,'location',t))
            scale=V(vec_at(gem,'scale',t))
            oldlight=V(vec_at(light,'location',t))
            # Recover the moving destination from the source camera's original arc.
            width=depth*36/lens
            origin=pos+q@V((dx*width,dy*width,-depth))
            # The source camera transforms are preserved in a table before redirection.
            op,oq,ol=prior[t]
            oldfan=val(t,(44,0),(55,0),(97,1))
            ox=(i-2)*(.13+.031*oldfan)
            oy=.018+(.184-.04*abs(i-2))*oldfan
            oldpos=op+oq@V((ox*.345*36/ol,oy*.345*36/ol,-.345))
            oldarc=oq@V((.016*sin(pi*v)*(i-2),.037*sin(pi*v),.03*sin(pi*v)))
            newarc=q@V((.005*sin(pi*v)*(i-2),.014*sin(pi*v),.018*sin(pi*v)))
            loc=old+(origin-oldpos)*(1-v)+newarc-oldarc
            ori=Q(vec_at(gem,'rotation_quaternion',t,4))
            key(gem,'rotation_quaternion',(q@oq.inverted()).slerp(Q(),v)@ori,t)
            key(gem,'location',loc,t)
            key(gem,'scale',scale*(1-.52*(1-v)),t)
            key(light,'location',oldlight+loc-old,t)
# Uniform scale about the moving elbow keeps the articulated finger pads together.
ratio=.81
clearance=V((.001,-.017,.0))
arm=rig.pose.bones['mixamorig:LeftArm']
fore=rig.pose.bones['mixamorig:LeftForeArm']
fore.scale=(ratio,)*3
rig.pose.bones['mixamorig:Head'].scale=(1.045,)*3
S=arm.bone.head_local
E=fore.bone.head_local
def elbow(t):
    return S+Q(vec_at(rig,arm.path_from_id('rotation_quaternion'),t,4))@(E-S)
for t in range(44,360):
    pivot=elbow(t)
    parent=Q(vec_at(rig,arm.path_from_id('rotation_quaternion'),t,4))
    key(fore,'location',parent.inverted()@clearance,t)
    def resize(p):
        return pivot+(p-pivot)*ratio+clearance
    reveal=val(t,(44,0),(174,0),(224,1))
    move=V(vec_at(a,'location',t))
    goal=move+V((-.003,.013,-.014-.009*val(t,(44,0),(235,0),(291,1))))
    key(a,'location',resize(move).lerp(goal,reveal),t)
    focus=vec_at(a.data.dof.id_data,'dof.focus_distance',t,1)[0]
    key(a.data.dof,'focus_distance',focus*(ratio+(1-ratio)*reveal),t)
    for stone in ('Time','Space','Reality','Soul','Power','Mind'):
        jewel=bpy.data.objects[stone]
        light=bpy.data.objects[stone+' • aura']
        key(jewel,'location',resize(V(vec_at(jewel,'location',t))),t)
        key(jewel,'scale',V(vec_at(jewel,'scale',t))*ratio,t)
        key(light,'location',resize(V(vec_at(light,'location',t))),t)
for ob in (sparks,bpy.data.objects['Discharge']):
    ob.location=elbow(338)+(ob.location-elbow(338))*ratio+clearance
sc.frame_set(220)
sc.camera=a
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
