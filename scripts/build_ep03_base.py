"""Build the editable winter episode, render the cast lineup and animation blocking."""
import argparse
from dataclasses import replace
import json
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import ep01_faces
from ep01_geometry import Set, material
from ep02_performance import ramp, beat
from ep02_rig import Performer
from ep03_coda import counter_insert, school_insert
from ep03_kiosk import winter
from ep03_bread import share_offset
from ep03_costumes import winter_costume
from ep03_queue import dress_queue

ROOT=Path(__file__).resolve().parents[1]
PLAN=json.loads((ROOT/"handoff/ep03_blocking.json").read_text("utf8"))
LAST=PLAN["fps"]*PLAN["seconds"]
WORK=ROOT/"out/ep03_base"
CAST=[
    ("Санька","seryoga",(-1.93,-.42,0),.55,1,("d3a479","9b5943","2e2622","944937","c48666","373d49")),
    ("Димон","dimon",(-2.99,-.25,0),.55,1,("dfab88","b27667","3d2c29","494c79","918296","343440")),
    ("Молодой Вован","vovan",(-.49,-.05,0),.95,1,("de9d77","ac634d","362922","1d6266","c4d8be","273644")),
    ("Натька","natka",(.49,-.05,0),-.95,.77,("dfad92","ae7969","614235","aa4145","e1a593","514d5c")),
    ("Тётя Зина","neighbor",(-4.05,.08,0),.85,.94,("cd9d86","aa7768","71605b","5c606d","c5b5a2","524c4a")),
    ("Покупатель","extra",(-5.0,.38,0),1.02,1.04,("bc947b","976c62","52443c","556057","989284","47454c")),
    ("Почтальон","extra",(-5.84,.18,0),1.28,.97,("d0ab90","996655","553425","465c7a","b09274","484952")),
    ("Дворник","extra",(-6.47,.73,0),1.17,1.02,("c4977b","cf9a79","504744","8b6140","63594b","4c545a")),
]


def loaf(f):
    push=ramp(f,549,631)
    pull=ramp(f,650,725)
    lift=ramp(f,699,751)
    return Vector((-.29+.35*push+.22*pull,-.412+.035*lift,.968+.080*lift))


def cast(s):
    mouth=json.loads((WORK/"mouth.json").read_text("utf8"))
    def speech(head,role):
        for frame,jaw,rounding in mouth.get("sanka" if role=="seryoga" else role,[]):
            for name,value in (("speech_open",jaw),("speech_round",rounding)):
                head[name]=value
                head.keyframe_insert(data_path=f'["{name}"]',frame=frame)
    ep01_faces.animate_speech=speech
    styles=ep01_faces.STYLES
    styles["Натька"]=replace(styles["Санька"],actor="natka",jaw=.89,mouth=.90,blinks=(311,701,989,1441))
    styles["Покупатель"]=replace(styles["Молодой Вован"],actor="extra",blinks=(122,386,809,1202))
    for extra in ("Почтальон","Дворник"):
        styles[extra]=replace(styles["Покупатель"],blinks=(93,293,831,1210))
    actors=[]
    for i,(name,role,pos,yaw,scale,colors) in enumerate(CAST):
        if i in (0,1,2,4):
            styles[name]=replace(styles[name],blinks=tuple(110+i*34+k*283 for k in range(6)))
        actor=Performer(s,name,pos,yaw,colors,hat=i in (3,5,6,7))
        actor.obj.scale=(scale,)*3
        actors.append(actor)
        winter_costume(s,actor,i)
        dress_queue(s,actor,i)
        if i==3:
            neck=actor.head.parent
            wool=material("Натькин горчичный шарф","d79e59")
            s.loft("Шарф / ворот",[(0,.012,1.423,.134,.119),(0,.014,1.49,.117,.111)],
                   wool,sides=20,parent=neck)
            s.box((.066,-.129,1.33),(.085,.028,.24),wool,parent=neck,name="Шарф / конец")
    return actors


def action(actors, bread):
    for f in sorted({1,1650,LAST,*range(1,LAST+1,8),*range(531,761,3)}):
        position=loaf(f)
        bread.location=position
        bread.keyframe_insert(data_path="location",frame=f)
        for i,actor in enumerate(actors):
            _,_,origin,_,scale,_=CAST[i]
            phase=f*.032+i*1.76
            offer=beat(f,509,549,646,681) if i==2 else 0
            receive=ramp(f,565,640) if i==3 else 0
            flinch=beat(f,932,948,970,1009) if i==2 else 0
            remember=beat(f,1062,1107,1363,1429) if i==0 else 0
            hip=Vector((.013*sin(phase*.37),.008*sin(phase*.43),.908+.005*cos(phase)))
            waiting=i in (0,1,4,5,6,7)
            step_start=33+11*i
            first=ramp(f,step_start,step_start+21) if waiting else 0
            second=ramp(f,step_start+22,step_start+45) if waiting else 0
            hip.y-=.079*(first+second)
            hip.z+=.013*sin(tau*.5*first)+.009*sin(tau*.5*second)
            actor.torso(hip,.028+.055*offer+.07*receive+.075*flinch,
                        .022*cos(phase*.56),.037*sin(phase*.52),f)
            actor.head.rotation_euler=(.035*sin(phase*.47)+.14*offer+.17*remember+.10*flinch,
                .026*cos(phase*.59),.075*sin(phase*.35)-.24*beat(f,801,848,885,934)*(i==2))
            if waiting:
                actor.head.rotation_euler.z+=.32*beat(f,12+i*4,50+i*3,87+i*4,153+i*3)
                actor.head.rotation_euler.y+=.072*sin(phase*.26+i)
            if i==0:
                actor.head.rotation_euler.x+=.18*beat(f,1881,1910,1952,1980)
                actor.head.rotation_euler.z-=.20*beat(f,1956,1991,2050,2090)
            if i==3:
                # Follow the loaf first, then meet her brother's eyes,
                # holding eye contact long enough for the short answer.
                actor.head.rotation_euler.x+=.23*beat(f,520,568,656,710)
                actor.head.rotation_euler.x-=.10*beat(f,698,738,789,826)
                actor.head.rotation_euler.z-=.33*beat(f,930,958,1045,1080)
                actor.head.rotation_euler.x-=.19*beat(f,934,965,1044,1080)
                actor.head.rotation_euler.y+=.072*beat(f,939,970,1041,1092)
            if i==2:
                actor.head.rotation_euler.x+=.088*beat(f,895,924,978,1018)
            actor.head.keyframe_insert(data_path="rotation_euler",frame=f)
            for side in (-1,1):
                step=first if side==1 else second
                actor.limb(side,False,Vector((side*.15,side*.039-.158*step,.094+.049*sin(tau*.5*step))),Vector((side*.16,-1,0)),Quaternion(),f)
                rest=Vector((side*(.29+.012*sin(phase)), -.105+.016*cos(phase*.63),.92+.018*sin(phase*.7)))
                if i==2 and side==-1:
                    rest.z=1.055
                if i==3 and side==1:
                    rest.x=.36
                    rest.y=-.02
                    rest.z+=.40*beat(f,536,564,626,658)
                target=rest
                hand=Quaternion((1,0,0),-.12)
                if i==1 and side==1:
                    gesture=beat(f,124,165,216,265)
                    target=rest.lerp(Vector((.30,-.31,1.19)),gesture)
                if i==2 and side==-1:
                    # His hand guides the left heel of the loaf along the table.
                    world=position+Vector((-.234,.016,.088))
                    local=actor.yaw.inverted()@(world-Vector(origin))/scale
                    target=rest.lerp(local,offer)
                    hand=Quaternion((1,0,0),-.29*offer)
                if i==3:
                    # Place each hand on a different side of the bread, then lift.
                    world=position+share_offset(side,f)+Vector((side*.081,-side*.120,.070))
                    local=actor.yaw.inverted()@(world-Vector(origin))/scale
                    target=rest.lerp(local,receive)
                    target.z+=.28*sin(tau*.5*receive)
                    hand=Quaternion((1,0,0),-.45*receive)
                if i==2 and side==1:
                    target=rest.lerp(Vector((.185,-.207,1.10)),flinch)
                actor.limb(side,True,target,Vector((side*.38,.84,-.30)),hand,f)


def turnaround(actors):
    out=WORK/"turns"
    out.mkdir(exist_ok=True)
    studio=bpy.data.scenes.new("Проверка силуэта")
    studio.render.engine="BLENDER_WORKBENCH"
    studio.display.shading.light="STUDIO"
    studio.display.shading.color_type="MATERIAL"
    studio.display.shading.show_shadows=True
    studio.display.shading.background_type="WORLD"
    studio.world=bpy.data.worlds.new("Фон студии")
    studio.world.color=(.20,.23,.26)
    studio.render.resolution_x=280
    studio.render.resolution_y=368
    studio.render.resolution_percentage=100
    cam=bpy.data.objects.new("Обход модели",bpy.data.cameras.new("Обход"))
    studio.collection.objects.link(cam)
    cam.data.type="ORTHO"
    cam.data.ortho_scale=2.2
    studio.camera=cam
    studio.frame_set(423)
    for idx,actor in enumerate(actors):
        objects=[actor.obj,*actor.obj.children_recursive]
        for obj in objects:
            studio.collection.objects.link(obj)
        center=actor.origin+Vector((0,0,.92*CAST[idx][4]))
        for side in range(4):
            angle=side*tau/4
            eye=center+actor.yaw@Vector((sin(angle)*3,-cos(angle)*3,.10))
            cam.location=eye
            cam.rotation_euler=(center-eye).to_track_quat("-Z","Y").to_euler()
            studio.render.filepath=str(out/f"actor_{idx}_{side}.png")
            bpy.ops.render.render(scene=studio.name,write_still=True)
        for obj in reversed(objects):
            studio.collection.objects.unlink(obj)
    bpy.data.scenes.remove(studio)


def camera_track(shot,end):
    start=shot["frame"]
    eye0,eye1=Vector(shot["from"]),Vector(shot["to"])
    aim0,aim1=Vector(shot["look"]),Vector(shot["endLook"])
    poses=[]
    for f in sorted({*range(start,end,5),end}):
        t=(f-start)/(end-start)
        # Carry momentum through the cut; continuously solve the line of sight.
        u=.64*t+.36*t*t*(3-2*t)
        poses.append((f,eye0.lerp(eye1,u),aim0.lerp(aim1,u)))
    return poses


def prologue_camera(stage):
    # Sanka speaks off screen while we discover young Vovan at the counter.
    length=PLAN["prologue"]["seconds"]*PLAN["fps"]-PLAN["prologue"]["cassette_frames"]
    shot=dict(frame=1, **{"from":(.12,-2.49,1.32),"look":(-.30,-.08,1.36),
                          "to":(.45,-1.37,1.59),"endLook":(-.49,-.05,1.57)})
    cam=stage.camera("Пролог · отец Саньки",44,camera_track(shot,length))
    marker=next(m for m in stage.scene.timeline_markers if m.camera==cam)
    stage.scene.timeline_markers.remove(marker)
    return cam,length


def render_opening(scene,cam,length):
    marker=next(m for m in scene.timeline_markers if m.frame==1)
    first_camera=marker.camera
    end,path=scene.frame_end,scene.render.filepath
    try:
        marker.camera=cam
        scene.camera=cam
        scene.frame_end=length
        out=WORK/"hook_frames"
        out.mkdir(exist_ok=True)
        scene.render.filepath=str(out/"f_")
        bpy.ops.render.render(animation=True)
    finally:
        marker.camera=first_camera
        scene.camera=first_camera
        scene.frame_end=end
        scene.render.filepath=path
        scene.frame_set(1)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--font",type=Path,required=True)
    parser.add_argument("--turns",action="store_true")
    parser.add_argument("--review",action="store_true")
    parser.add_argument("--hook",action="store_true")
    parser.add_argument("--render",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="03 · Очередь за хлебом"
    scene.render.engine="BLENDER_EEVEE_NEXT" if bpy.app.version<(5,0,0) else "BLENDER_EEVEE"
    scene.eevee.taa_render_samples=16
    scene.world=bpy.data.worlds.new("Зимние сумерки")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.24,.32,.44,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.65
    sky=scene.world.node_tree
    tex=sky.nodes.new("ShaderNodeTexCoord")
    axis=sky.nodes.new("ShaderNodeSeparateXYZ")
    sky.links.new(tex.outputs["Generated"],axis.inputs[0])
    altitude=sky.nodes.new("ShaderNodeMath")
    altitude.operation="ABSOLUTE"
    sky.links.new(axis.outputs["Z"],altitude.inputs[0])
    colors=sky.nodes.new("ShaderNodeValToRGB")
    colors.color_ramp.elements[0].color=(.24,.35,.50,1)
    colors.color_ramp.elements[1].color=(.082,.16,.29,1)
    colors.color_ramp.elements.new(.29).color=(.19,.29,.45,1)
    sky.links.new(altitude.outputs[0],colors.inputs[0])
    sky.links.new(colors.outputs[0],sky.nodes["Background"].inputs[0])
    scene.view_settings.view_transform="AgX"
    scene.render.resolution_x=1080
    scene.render.resolution_y=1920
    scene.render.resolution_percentage=100
    scene.render.fps=30
    scene.frame_start=1
    scene.frame_end=LAST
    scene.render.image_settings.file_format="JPEG"
    scene.render.image_settings.quality=95
    font=bpy.data.fonts.load(str(args.font.resolve()))
    s=Set(scene,"Зима 1999 / очередь")
    bread=winter(s,font)
    counter_insert(s,font)
    school_insert(s,font)
    actors=cast(s)
    action(actors,bread)
    shots=PLAN["shots"]
    for i,shot in enumerate(shots):
        end=shots[i+1]["frame"]-1 if i+1<len(shots) else LAST
        cam=s.camera(f'{i+1:02d} · {shot["action"]}',shot["lens"], camera_track(shot,end))
        if shot["frame"] in (133,571,685,781,961,1051):
            focus=s.pivot("Фокус · "+shot["action"],shot["look"])
            focus.keyframe_insert(data_path="location",frame=shot["frame"])
            focus.location=shot["endLook"]
            focus.keyframe_insert(data_path="location",frame=end)
            cam.data.dof.use_dof=True
            cam.data.dof.focus_object=focus
            cam.data.dof.aperture_fstop=4.8
        if i==0:
            scene.camera=cam
    opening_camera,opening_length=prologue_camera(s)
    s.finish()
    scene.frame_set(1)
    (WORK/"release_frames").mkdir(exist_ok=True,parents=True)
    asset=ROOT/"assets/ep03/episode_03.blend"
    asset.parent.mkdir(exist_ok=True,parents=True)
    editor=scene.sequence_editor_create()
    strips=editor.strips if hasattr(editor,"strips") else editor.sequences
    strips.new_sound("Диалог / кассетная запись",str(WORK/"guide.wav"),1,1)
    scene.render.use_sequencer=False
    scene.render.filepath="//../../out/ep03_base/release_frames/f_"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(asset),compress=True,relative_remap=False)
    if args.render or args.hook:
        render_opening(scene,opening_camera,opening_length)
    if args.turns:
        turnaround(actors)
    if args.review:
        out=WORK/"shots"
        out.mkdir(exist_ok=True)
        for index,shot in enumerate(shots):
            end=shots[index+1]["frame"]-1 if index+1<len(shots) else LAST
            scene.frame_set((shot["frame"]+end)//2)
            scene.render.filepath=str(out/f"{index+1:02d}.jpg")
            bpy.ops.render.render(write_still=True)
    if args.render:
        scene.render.filepath=str(WORK/"release_frames/f_")
        scene.frame_step=1
        bpy.ops.render.render(animation=True)


if __name__=="__main__":
    main()
