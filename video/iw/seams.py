"""Locate connected surface islands above the jacket by their UV seams."""
import bpy
from collections import defaultdict
ob=bpy.data.objects['Body']
mesh=ob.data
uv=mesh.uv_layers.active.data
edges=defaultdict(set)
members=defaultdict(set)
for p in mesh.polygons:
    coords=[tuple(round(v,5) for v in uv[i].uv) for i in p.loop_indices]
    for i,co in enumerate(coords):
        edges[co].update(coords)
        members[co].add(p.index)
while edges:
    x=next(iter(edges))
    stack={x}
    group=set()
    while stack:
        cur=stack.pop()
        if cur in edges:
            group.update(members[cur])
            stack.update(edges.pop(cur))
    vs={i for p in group for i in mesh.polygons[p].vertices}
    points=[mesh.vertices[i].co for i in vs]
    bounds=[(round(min(a)*1000),round(max(a)*1000)) for a in zip(*points)]
    if bounds[2][1]>978:
        print('UV',x,len(group),bounds)
