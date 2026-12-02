"""Check both sides of each rig against the face and the serving table in the saved scene."""
import json
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

WORK=Path(__file__).resolve().parents[1]/"out/ep03_base"
scene=bpy.context.scene
rigs=[o for o in scene.objects if o.type=="ARMATURE"]
table_bounds=((-0.565,-.590,.859),(.565,-.240,.903))
lo,hi=table_bounds
vs=[(x,y,z) for z in (lo[2],hi[2]) for x,y in
    ((lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1]))]
table=BVHTree.FromPolygons(vs,[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
hands={o:[c for c in o.children if any(n in c.name for n in (" / palm"," / fingers"," / thumb"," / knit cuff"," / set-in sleeve"))] for o in rigs}
def surface(obj,graph):
    e=obj.evaluated_get(graph)
    return BVHTree.FromPolygons([e.matrix_world @ v.co for v in e.data.vertices],
                                [p.vertices[:] for p in e.data.polygons])
issues=[]
minimum=99.
frames=range(scene.frame_start,scene.frame_end+1)
for f in frames:
    scene.frame_set(f)
    graph=bpy.context.evaluated_depsgraph_get()
    for rig in rigs:
        skull=next(c for c in rig.children_recursive if c.name.endswith(" skull"))
        head=skull.matrix_world.translation
        for side in (-1,1):
            fore=rig.pose.bones["fore"+str(side)]
            a,b=[rig.matrix_world @ p for p in (fore.head,fore.tail)]
            segment=b-a
            t=max(0,min(1,(head-a).dot(segment)/segment.length_squared))
            clearance=(head-(a+t*segment)).length
            minimum=min(clearance,minimum)
            if clearance<.183*rig.scale.z:
                issues.append([f,rig.name,"forearm / head envelope"])
        face=next(c for c in rig.children_recursive if c.name.endswith(" face"))
        facial_surface=None
        beside_table=rig.name.startswith(("Молодой Вован","Натька"))
        for obj in hands[rig]:
            # Include fingers, thumbs and the fabric rather than checking only joint centres.
            part=surface(obj,graph)
            if beside_table and table.overlap(part):
                issues.append([f,obj.name,"table"])
            if facial_surface is None:
                facial_surface=surface(face,graph)
            if facial_surface.overlap(part):
                issues.append([f,obj.name,"face"])
out={"frames_checked":len(frames),"rigs":len(rigs),"minimum_forearm_to_skull_center_m":round(minimum,3),
     "hits":issues}
(WORK/"clearance.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),"utf8")
if issues:
    raise ValueError(f"{len(issues)} contacts; see clearance.json")
