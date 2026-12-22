"""Material-space folds and damped secondary motion for a keyed athletic jacket."""
from math import sin,cos,atan2,pi,exp,sqrt
from mathutils import Vector as V

def bell(v):
    return exp(-v*v)

def ridge(d,w):
    return bell(d/w)-.73*bell((d-w*1.38)/(w*.69))

def refine(rows,step):
    grid=[]
    slots=[]
    for j,(a,b) in enumerate(zip(rows,rows[1:])):
        steps=max(1,round(max((p-q).length for p,q in zip(a,b))/step))
        for k in range(steps):
            grid.append([p.lerp(q,k/steps) for p,q in zip(a,b)])
            slots.append(j)
    grid.append(rows[-1])
    return grid,slots

def torso(p):
    x,y,z=p
    u=abs(x)
    front=bell((y+.067)/.073)
    taper=min(1,u/.032)
    side=1 if x>0 else -1
    # Tension fans out from the armhole. The opposite side carries looser folds.
    d=.0029*sin(61*x+11*z)*bell((z-.704)/.113)
    d+=.005*ridge(u-.094+.013*sin(18*z),.012)*bell((z-.737)/.11)
    d+=.007*ridge(z-.704-.99*u+.12*u*u,.011)*bell((u-.09)/.041)
    d+=.0045*ridge(z-.857+.47*u,.011)*bell((u-.097)/.04)
    d+=.005*ridge(z-.877-.18*u,.007)*bell((u-.112)/.033)
    d+=.0028*ridge(z-.931+.3*u,.008)*bell((u-.082)/.044)
    d+=.006*ridge(z-.625+.041*sin(x*17+.4),.013)
    d+=.006*ridge(z-.585-.19*u,.009)
    d+=.0035*ridge(u-.023-.009*sin(z*34),.009)*bell((z-.79)/.063)
    d+=.0014*sin(131*x+17*z)*bell((z-.86)/.124)
    d*=front*taper
    edge=bell((u-.13)/.023)
    fit=V((side*(.22*d+.002*edge*sin(70*z+2*side)), -d-.003*bell((z-.84)/.105)*taper,
           .37*d+.0018*front*taper*cos(43*x+24*z)))
    area=bell((x-.099)/.076)*front
    load=area*(.0075*ridge(z-.773-.66*x,.009)+.0045*ridge(z-.827-.481*x,.008))
    tension=V((.004*area*bell((z-.84)/.107),-load,.014*area*bell((z-.847)/.084)+.41*load))
    breath=V((.001*front*x/.1,-.0039*front,.0026*front))*bell((z-.87)/.126)
    settle=V((.0014*area,.003*area,.0045*area))*bell((z-.87)/.124)
    return fit,tension,breath,settle

def sleeve(p,side):
    x,y,z=p
    h=.9214-z
    cx=side*(.115+.17*h+(.045*min(1,max(0,h/.19)) if side==1 else 0))
    cy=.047+.044*h-.29*max(0,h-.19)
    a=atan2(x-cx,cy-y)
    normal=V((sin(a),-cos(a),0))
    bicep=bell((h-.094)/.085)
    crease=.0064*ridge(h-.131+.02*sin(a*2+.6),.010)
    crease+=.005*ridge(h-.165-.016*cos(a-.35),.009)
    crease+=.0044*ridge(h-.183+.012*sin(a*3+1),.008)
    crease+=.0038*ridge(h-.034+.024*sin(a+.42),.012)
    crease+=.006*ridge(h-.089-.027*sin(a-.6),.008)*(.6+.4*cos(2*a))
    crease+=.005*ridge(h-.223+.018*cos(a*2-.4),.009)
    crease+=.004*ridge(h-.299+.015*sin(a*2-.15),.009)
    crease+=.0023*sin(6*a+h*19)*bicep
    fit=normal*(.76*crease+.0035*bicep)
    fit.z=.41*crease
    if side==-1:
        # Bend the relaxed arm in towards the desk.
        fit.y-=.039*bell((h-.347)/.13)
        fit.x+=.035*bell((h-.347)/.121)
    variant=normal*.0035*ridge(h-.145+.025*sin(a-.6),.014)
    lift=variant+V((0,-.003,.005))*bicep if side==1 else V((0,.001,0))*bicep
    breath=V((side*.001,-.002,.0015))*bicep
    settle=V((.003,-.0037,.0035))*bicep*(1 if side==1 else .5)
    return fit,lift,breath,settle

def collar(p):
    x,y,z=p
    outer=bell((abs(x)-.078)/.044)*bell((y+.055)/.055)
    return (V((0,-.002*outer,(-.011+.004*sin(43*x))*outer)),
            V((.001,.001,.007))*outer*max(0,min(1,x/.045)),
            V((0,-.0021,.0029)),V((.0013,-.003,.0058))*outer)

def dress(collection):
    for obj in list(collection.objects):
        name=obj.name
        if name=='Neck insert':
            continue
        if name.startswith('Sleeve'):
            fn=lambda p: sleeve(p,1 if name.endswith(' 1') else -1)
        elif name.startswith(('Cobalt','White binding','Collar seam','Crew neck')):
            fn=collar
        else:
            fn=torso
        if obj.type=='CURVE':
            points=[p for spline in obj.data.splines for p in spline.points]
        else:
            points=obj.data.vertices
        field=[fn(V(tuple(p.co)[:3])) for p in points]
        for p,(offset,*_) in zip(points,field):
            p.co.xyz+=offset
        obj.shape_key_add(name='Tailored')
        for i,label in enumerate(('Arm lift','Breath','Recovery'),1):
            key=obj.shape_key_add(name=label,from_mix=False)
            key.slider_min=-2
            key.slider_max=2
            for v,deltas in zip(key.data,field):
                v.co.xyz+=deltas[i]
            for t,values in movement:
                key.value=values[i-1]
                key.keyframe_insert(data_path='value',frame=t)
    print('FABRIC',len(collection.objects),'animated panels and details',flush=True)

def ease(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)

def spring():
    # Integrate a forced, damped oscillator at 120 Hz. No cloth cache is needed.
    motion=[]
    s=v=0
    for f in range(44,360):
        for k in range(4):
            t=f+k/4
            target=.44*ease((t-65)/44)+.56*ease((t-192)/54)-.19*ease((t-337)/6)
            kick=.88*bell((t-342)/1.9)-.56*bell((t-199)/4.1)+.82*bell((t-239)/5.5)
            v+=(24**2*(target+kick-s)-21*v)/120
            s+=v/120
        if f%3==0 or 336<=f<=353 or f in (44,359):
            motion.append((f,(target,.71*sin((f-176)*pi/58)+.31*ease((f-193)/21),s-target)))
    return motion

movement=spring()
