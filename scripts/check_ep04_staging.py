"""Evaluate exterior sightlines, the push-door contact and the silent reaction in Blender."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from ep04_blocking import planted

scene=bpy.context.scene
objects=bpy.data.objects
rig=objects["Молодой Вован / skeleton"]
leaf=next(o for o in objects if o.name.startswith("Дверная створка") and 26<o.location.x<28)
teacher=objects["Учительница face"].data.shape_keys
results={}
def bone_world(bone,rest_point):
    pb=rig.pose.bones[bone]
    return rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ rest_point

cosines=[]
for frame in (374,391,415,448,461):
    scene.frame_set(frame)
    vovan=objects["Молодой Вован skull"].matrix_world.translation
    for name in ("Санька","Димон"):
        head=objects[name+" skull"].matrix_world
        gaze=head.to_quaternion() @ Vector((0,-1,0))
        cosines.append(gaze.dot((vovan-head.translation).normalized()))
assert min(cosines)>.955,min(cosines)
results["minimum_window_gaze_cosine"]=round(min(cosines),4)
# Both hands are close enough to read as resting on the paper without entering the desktop.
clearance=[]
fingers=[o for o in rig.children if o.type=="MESH" and
         any(part in o.name for part in (" / palm"," / fingers"," / thumb"))]
for frame in (415,432,452,469,470,488,526,564,600):
    scene.frame_set(frame)
    exterior=frame<470
    bounds=(-.89,.75,5.495,5.945,.9945) if exterior else (24.5,25.5,1.26,2.06,.797)
    left,right,near,far,top=bounds
    hands={-1:[],1:[]}
    depsgraph=bpy.context.evaluated_depsgraph_get()
    for part in fingers:
        side=1 if part.data.vertices[0].co.x>0 else -1
        posed=part.evaluated_get(depsgraph)
        for v in posed.data.vertices:
            x,y,z=posed.matrix_world@v.co
            if left<x<right and near<y<far:
                hands[side].append(z-top)
    for side,heights in hands.items():
        assert heights and -.001<min(heights)<.017,(frame,side,min(heights,default=None))
        clearance.append(min(heights))
results["desk_clearance_cm"]=[round(100*min(clearance),2),round(100*max(clearance),2)]
errors=[]
for frame in range(1090,1103):
    scene.frame_set(frame)
    handle=leaf.matrix_world @ Vector((.744,-.079,1.033))
    hand=rig.data.bones["hand-1"]
    palm=bone_world("hand-1",hand.head_local+Vector((0,-.013,-.064)))
    errors.append((palm-handle).length)
assert max(errors)<.025,max(errors)
results["handle_contact_frames"]=[1090,1102]
results["maximum_handle_contact_cm"]=round(100*max(errors),2)
scene.frame_set(1090)
assert abs(leaf.rotation_euler.z)<1e-5
scene.frame_set(1120)
assert leaf.rotation_euler.z>1.3
foot_errors=[]
for frame in range(1036,1150):
    scene.frame_set(frame)
    for side in (-1,1):
        bone="foot"+str(side)
        world=bone_world(bone,rig.data.bones[bone].head_local)
        target,_=planted(frame,side)
        foot_errors.append((target-world).length)
    assert teacher.key_blocks[1].value<.0001 and teacher.key_blocks[2].value<.0001
results["maximum_exit_foot_target_error_cm"]=round(max(foot_errors)*100,2)
assert max(foot_errors)<.055,max(foot_errors)
out=Path(__file__).resolve().parents[1]/"out/ep04_work/staging_check.json"
out.write_text(json.dumps(results,indent=2)+"\n","utf8")
print(results)
