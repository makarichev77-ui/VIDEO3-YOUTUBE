"""Audit the evaluated Blender poses and driven faces used by the final cut."""
import argparse
import json
import sys
from pathlib import Path
import bpy
from mathutils.bvhtree import BVHTree

PLAYERS={"sanka":"Санька","dimon":"Димон","vovan":"Молодой Вован","kolyan":"Колян"}

def tree(obj,graph):
    posed=obj.evaluated_get(graph)
    return BVHTree.FromPolygons([posed.matrix_world@v.co for v in posed.data.vertices],
                                [p.vertices[:] for p in posed.data.polygons])

def body(name):
    rig=bpy.data.objects[name+" / skeleton"]
    trunk=[bpy.data.objects[name+" face"],*[o for o in rig.children if
           o.name.endswith((" / jacket"," / trousers / sewn seat and inseam"))]]
    limbs=[o for o in rig.children if any(p in o.name for p in (" / set-in sleeve"," / palm"," / trainer"))]
    return rig,trunk,limbs

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lipsync",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    scene=bpy.context.scene
    graph=bpy.context.evaluated_depsgraph_get()
    v,vt,vl=body(PLAYERS["vovan"])
    k,kt,kl=body(PLAYERS["kolyan"])
    from collections import Counter
    rigs=[o for o in scene.objects if o.type=="ARMATURE" and o.name.endswith(" / skeleton")]
    for rig in rigs:
        pants=next(o for o in rig.children if "trousers / sewn seat and inseam" in o.name)
        assert all(rig.data.bones["thigh"+t].parent==rig.data.bones["socket"+t] and
                   rig.data.bones["socket"+t].parent==rig.data.bones["hips"] for t in ("-1","1"))
        neighbors={v.index:set() for v in pants.data.vertices}
        for e in pants.data.edges:
            a,b=e.vertices; neighbors[a].add(b); neighbors[b].add(a)
        seen=set(); queue=[0]
        while queue:
            i=queue.pop()
            if i not in seen:
                seen.add(i);queue.extend(neighbors[i]-seen)
        uses=Counter(edge for poly in pants.data.polygons for edge in poly.edge_keys)
        assert len(seen)==len(neighbors) and all(n==2 for n in uses.values()),rig.name
    attacker=bpy.data.objects["Старшак 1 / skeleton"]
    contact_meshes=[o for o in attacker.children if any(part in o.name for part in
                    (" / fingers"," / thumb"," / palm"," / set-in sleeve"))]
    discrepancies=[]; impact=[]; reach=[]
    for f in range(1036,1349):
        scene.frame_set(f)
        # During the fall there is no intentional contact. During the lift,
        # hands and sleeves can touch, while faces, trunks and trousers stay apart.
        va=vt+vl if f<1110 else vt
        ka=kt+kl if f<1110 else kt
        a=[(o.name,tree(o,graph)) for o in va]
        b=[(o.name,tree(o,graph)) for o in ka]
        for n,x in a:
            for m,y in b:
                if x.overlap(y):discrepancies.append((f,n,m))
        if 1036<=f<=1063:
            surfaces=[(name,surface) for name,surface in a if name.endswith((" face"," / jacket"))]
            for obj in contact_meshes:
                posed=tree(obj,graph)
                for name,surface in surfaces:
                    if surface.overlap(posed):impact.append((f,name,obj.name))
        if 1180<=f<=1298:
            for side in (-1,1):
                wrist=k.pose.bones["hand"+str(side)]
                palm=k.matrix_world@wrist.head.lerp(wrist.tail,.78)
                arm=v.pose.bones["upper"+str(side)]
                reach.append((palm-v.matrix_world@arm.head).length)
    keys=json.loads(args.lipsync.read_text('utf-8'))
    errors=[]
    for actor,name in PLAYERS.items():
        face=bpy.data.objects[name+" face"].data.shape_keys
        jaw=face.key_blocks["Speech / jaw and lower lip"]
        lip=face.key_blocks["Speech / rounded lips"]
        frame_values={f:(op,rd) for f,op,rd in keys[actor]}
        for f,(opened,rounded) in frame_values.items():
            scene.frame_set(f)
            errors.extend((abs(jaw.value-opened),abs(lip.value-rounded)))
    report={"closed_trousers_and_pelvic_rigs":len(rigs),"checked_frames":[1036,1348],"body_intersections":discrepancies,"impact_intersections":impact,
            "both_palms_to_shoulder_joint_m":[min(reach),max(reach)],
            "checked_mouth_values":len(errors),"maximum_mouth_error":max(errors)}
    args.report.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    if discrepancies or impact or max(reach)>.14 or max(errors)>.012:
        raise ValueError(f"Performance audit failed: {args.report}")

if __name__=="__main__":main()
