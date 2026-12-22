"""Offline tailoring measurements for the animated model at rest."""
import bpy
from mathutils import Vector as V
for name in ['Body','Arm_R','Arm_L_Gauntlet','Pants']:
    ob=bpy.data.objects[name]
    print(name)
    pts=[v.co for v in ob.data.vertices]
    for z in [.50,.55,.58,.62,.67,.7,.74,.78,.81,.84,.87,.895,.91,.93,.94,.95,.96,.97,.98,.99,1,1.01,1.02,1.03]:
        cuts=[]
        for e in ob.data.edges:
            a,b=(pts[i] for i in e.vertices)
            if a.z<=z<b.z or b.z<=z<a.z:
                cuts.append(a.lerp(b,(z-a.z)/(b.z-a.z)))
        if not cuts:
            continue
        coords=[tuple(round(k*1000) for k in p) for p in cuts]
        def rng(x):
            return min(x),max(x)
        print(round(z*1000),rng([p[0] for p in coords]),rng([p[1] for p in coords]),
              'sections',[(k,rng(yy)) for k in range(0,240,30) if (yy:=[y for x,y,_ in coords if abs(abs(x)-k)<16])])
