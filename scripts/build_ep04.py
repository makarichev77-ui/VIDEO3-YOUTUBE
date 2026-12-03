"""Build the packed, editable Blender scene for Поиски карандаша."""
import argparse
import json
from math import cos, sin, pi
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import ep01_faces
from ep01_geometry import Set, material
from ep02_performance import beat, ramp
from ep02_rig import Performer
from ep03_costumes import winter_costume
from ep03_queue import dress_queue
from ep04_detail import hoodie
from ep04_school import carousel, classroom, courtyard, school

ROOT=Path(__file__).resolve().parents[1]
PLAN=json.loads((ROOT/"handoff/ep04_edit.json").read_text("utf8"))
WORK=ROOT/"out/ep04_work"
TOTAL=PLAN["fps"]*PLAN["seconds"]

# Every path has a separate location and point of interest, both in world space.
SHOTS=[
    (1,"Карусель во дворе",31,(2.82,-4.40,1.30),(.80,.0,.94),(2.28,-3.39,1.43),(.79,.04,1.13)),
    (79,"Кассета у Саньки",48,(-.03,-2.80,1.48),(-.86,-.87,1.54),(-.06,-2.63,1.55),(-.87,-.86,1.55)),
    (148,"Димон у парапета",44,(-2.20,-3.70,1.52),(-1.88,-.80,1.52),(-2.36,-3.16,1.53),(-1.88,-.80,1.55)),
    (202,"Меловая крошка",55,(-.59,-2.69,1.21),(-.28,-1.91,.73),(-.48,-2.54,1.17),(-.27,-1.91,.73)),
    (274,"Санька замечает школу",51,(-.01,-2.66,1.52),(-.85,-.87,1.56),(-.02,-2.30,1.58),(-.85,-.87,1.59)),
    (405,"Фасад и свет в окне",37,(-3.30,-1.04,1.84),(-1.46,5.48,2.14),(-2.67,.20,2.13),(-1.58,5.46,2.15)),
    (470,"Вован над чертежом",45,(24.73,-.60,1.52),(25.12,.52,1.47),(24.53,-.42,1.55),(25.11,.58,1.51)),
    (632,"Чертёж и карандаш",50,(25.39,1.11,1.50),(25.09,1.66,.794),(25.30,1.21,1.43),(25.12,1.62,.80)),
    (750,"Димон предлагает взять карандаш",44,(-2.56,-3.29,1.50),(-1.76,-.81,1.55),(-2.65,-3.03,1.53),(-1.77,-.81,1.56)),
    (783,"Санька просит не высовываться",53,(-.14,-2.63,1.58),(-.87,-.86,1.55),(-.21,-2.35,1.59),(-.86,-.85,1.54)),
    (831,"Тёплый кинескоп",48,(25.47,1.08,1.50),(25.81,3.30,1.39),(25.52,1.64,1.47),(25.80,3.30,1.36)),
    (934,"Санька одёргивает друга",55,(-.07,-2.63,1.60),(-.85,-.85,1.59),(-.12,-2.37,1.54),(-.82,-.84,1.61)),
    (990,"Вован собирается выйти",33,(24.88,-.80,1.56),(25.31,.62,1.49),(24.84,-.61,1.59),(25.49,.73,1.49)),
    (1115,"Приоткрытая дверь кабинета",42,(45.68,.64,1.52),(44.97,2.82,1.42),(45.51,.84,1.55),(44.99,2.85,1.41)),
    (1165,"Димон говорит тихо",49,(-2.42,-3.16,1.50),(-1.89,-.75,1.56),(-2.31,-2.90,1.54),(-1.86,-.75,1.56)),
    (1281,"Санька решается",53,(-.23,-2.75,1.49),(-.84,-.86,1.54),(-.34,-2.29,1.53),(-.86,-.86,1.58)),
    (1388,"Камера поднимается над крышей",26,(-11,-9,4.3),(-1.4,4.8,2.9),(-10.2,-6.8,9.3),(-.9,5.9,3.35)),
    (1471,"Димон замечает движение",39,(-2.42,-3.28,1.59),(-1.45,-.80,1.39),(-2.20,-3.05,1.55),(-1.37,-.82,1.41)),
    (1548,"Лента в кармане худи",58,(-.64,-1.73,1.24),(-.88,-1.06,1.00),(-.65,-1.62,1.19),(-.89,-1.07,1.024)),
]


def add_cast(s,font):
    mouths=json.loads((WORK/"mouth.json").read_text("utf8"))
    def speech(head,role):
        role={"seryoga":"sanka"}.get(role,role)
        for frame,jaw,rounding in mouths.get(role,[]):
            for name,value in (("speech_open",jaw),("speech_round",rounding)):
                head[name]=value
                head.keyframe_insert(data_path=f'["{name}"]',frame=frame)
    ep01_faces.animate_speech=speech
    skins=[
        ("Санька",(-.86,-.87,0),-.20,("d3a479","9b5943","2e2622","944937","c48666","373d49")),
        ("Димон",(-1.90,-.73,0),.37,("dfab88","b27667","3d2c29","494c79","918296","343440")),
        ("Молодой Вован",(25.11,.53,0),-.30,("de9d77","ac634d","362922","1d6266","c4d8be","273644")),
    ]
    actors=[]
    for i,(name,at,yaw,colors) in enumerate(skins):
        rig=Performer(s,name,at,yaw,colors)
        winter_costume(s,rig,i)
        dress_queue(s,rig,i)
        actors.append(rig)
    hoodie(s,actors[0],font,TOTAL)
    for i,rig in enumerate(actors):
        for f in sorted({1,TOTAL,*range(1,TOTAL+1,7)}):
            t=f*.031+i*1.89
            speaking=sum(beat(f,round(a*30)-5,round(a*30)+9,round(b*30)-10,round(b*30)+7)
                         for a,b,who,_ in PLAN["dialogue"] if who==("sanka","dimon","vovan")[i])
            notice=beat(f,300,340,399,458) if i==0 else 0
            react=beat(f,1495,1526,1582,1624) if i==0 else 0
            leave=ramp(f,1074,1136) if i==2 else 0
            glance=beat(f,1070,1086,1121,1134) if i==2 else 0
            lean=.025+.044*speaking
            rig.torso(Vector((.017*sin(t*.71)+.42*leave,.012*cos(t*.57)+.043*leave,.906+.009*cos(t*.82)+.012*sin(pi*leave))),
                      lean,.038*sin(t*.72),.064*sin(t*.45),f)
            rig.head.rotation_euler=(.036*cos(t*.51)+.21*notice+.19*react,
                                     .027*sin(t*.59),.075*cos(t*.43)-.48*notice-.57*glance)
            rig.head.keyframe_insert(data_path="rotation_euler",frame=f)
            for sign in (-1,1):
                step=(ramp(f,1073,1101) if sign==1 else ramp(f,1102,1136)) if i==2 else 0
                rig.limb(sign,False,Vector((sign*.144+.42*step,sign*.028+.043*step,.094+.047*sin(pi*step))),Vector((sign*.15,-1,0)),Quaternion(),f)
                rest=Vector((sign*.293,-.118,.915+.021*sin(t*.7)))
                angle=.05 if i==2 else .20
                if sign==1:
                    gesture=beat(f,round((5.1,5.1,16.3)[i]*30),round((6.2,6.2,17.1)[i]*30),
                                 round((8.1,8.1,19)[i]*30),round((9,9,21)[i]*30))
                    if i==0:
                        gesture=beat(f,94,108,124,145)
                    rest=rest.lerp(Vector((.34,-.31,1.15)),gesture)
                if i==0 and sign==-1:
                    rest=rest.lerp(Vector((-.23,-.24,1.03)),react)
                rig.limb(sign,True,rest,Vector((sign*.55,.80,-.38)),Quaternion((1,0,0),-angle),f)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font",type=Path,required=True)
    parser.add_argument("--review",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="04 · Поиски карандаша"
    scene.render.engine="BLENDER_EEVEE_NEXT" if bpy.app.version<(5,0,0) else "BLENDER_EEVEE"
    scene.eevee.taa_render_samples=12
    scene.world=bpy.data.worlds.new("Синие сумерки")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.102,.153,.245,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.58
    scene.view_settings.view_transform="AgX"
    scene.render.resolution_x=1080
    scene.render.resolution_y=1920
    scene.render.resolution_percentage=100
    scene.render.fps=PLAN["fps"]
    scene.frame_start=1
    scene.frame_end=TOTAL
    scene.frame_step=1
    scene.render.image_settings.file_format="JPEG"
    scene.render.image_settings.quality=93
    font=bpy.data.fonts.load(str(args.font.resolve()))
    s=Set(scene,"1999 · Двор и школа")
    courtyard(s)
    school(s,font)
    carousel(s)
    classroom(s,font)
    s.light("Отсвет сумерек","AREA",(-3,-8,7),(-1,0,1.4),"b5caff",500,7)
    s.light("Последнее солнце","SUN",(-1,3,7),(-3,-3,1),"a9c8f7",1.14,.11)
    s.light("Контровой свет на лицах","AREA",(-2.2,.96,2.95),(-1.5,-.9,1.24),"ffbb80",76,1.64)
    s.light("Свет первого этажа","AREA",(-1.80,5.24,2.15),(-1.35,1.0,.2),"ffd398",124,2.9)
    add_cast(s,font)
    for i,(first,label,lens,eye,aim,end_eye,end_aim) in enumerate(SHOTS):
        last=SHOTS[i+1][0]-1 if i+1<len(SHOTS) else TOTAL
        poses=[]
        for f in sorted({*range(first,last,6),last}):
            t=(f-first)/(last-first)
            ease=.65*t+.35*t*t*(3-2*t)
            poses.append((f,Vector(eye).lerp(Vector(end_eye),ease),Vector(aim).lerp(Vector(end_aim),ease)))
        cam=s.camera(f"{i+1:02d} · {label}",lens,poses)
        if first in (632,831,1115,1548):
            cam.data.dof.use_dof=True
            cam.data.dof.aperture_fstop=5.6 if first!=1548 else 4.5
            for f,at,target in (poses[0],poses[-1]):
                cam.data.dof.focus_distance=(target-at).length
                cam.data.dof.keyframe_insert(data_path="focus_distance",frame=f)
        if i==0:
            scene.camera=cam
    s.finish()
    scene.frame_set(1)
    editor=scene.sequence_editor_create()
    strips=editor.strips if hasattr(editor,"strips") else editor.sequences
    strips.new_sound("Диалог / черновой микс",str(WORK/"mix.wav"),1,1)
    scene.render.use_sequencer=False
    scene.render.filepath="//../../out/ep04_work/frames/f_"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"assets/ep04/episode_04.blend"),compress=True,relative_remap=False)
    if args.review:
        dest=WORK/"review"
        dest.mkdir(exist_ok=True,parents=True)
        scene.render.resolution_percentage=40
        for i,shot in enumerate(SHOTS):
            start=shot[0]
            end=SHOTS[i+1][0]-1 if i+1<len(SHOTS) else TOTAL
            scene.frame_set((start+end)//2)
            scene.render.filepath=str(dest/f"{i+1:02}.jpg")
            bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    try:
        main()
    except Exception:
        (WORK/"build_error.txt").write_text(traceback.format_exc(),encoding="utf8")
        raise
