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
from ep04_school import carousel, classroom, courtyard, school

ROOT=Path(__file__).resolve().parents[1]
PLAN=json.loads((ROOT/"handoff/ep04_edit.json").read_text("utf8"))
WORK=ROOT/"out/ep04_work"
TOTAL=PLAN["fps"]*PLAN["seconds"]

# Every path has a separate location and point of interest, both in world space.
SHOTS=[
    (1,"Карусель во дворе",31,(2.82,-4.40,1.30),(.80,.0,.94),(2.28,-3.39,1.43),(.79,.04,1.13)),
    (114,"Димон у парапета",44,(-2.20,-3.70,1.52),(-1.88,-.80,1.52),(-2.36,-3.16,1.53),(-1.88,-.80,1.55)),
    (202,"Меловая крошка",55,(-.59,-2.69,1.21),(-.28,-1.91,.73),(-.48,-2.54,1.17),(-.27,-1.91,.73)),
    (274,"Санька замечает школу",51,(-.01,-2.66,1.52),(-.85,-.87,1.56),(-.02,-2.30,1.58),(-.85,-.87,1.59)),
    (405,"Фасад и свет в окне",37,(-3.30,-1.04,1.84),(-1.46,5.48,2.14),(-2.67,.20,2.13),(-1.58,5.46,2.15)),
    (470,"Вован над чертежом",45,(24.73,-.60,1.52),(25.12,.52,1.47),(24.53,-.42,1.55),(25.11,.58,1.51)),
    (632,"Чертёж и карандаш",50,(25.39,1.11,1.50),(25.09,1.66,.794),(25.30,1.21,1.43),(25.12,1.62,.80)),
    (749,"Димон видит карандаш",44,(-2.56,-3.29,1.50),(-1.76,-.81,1.55),(-2.65,-3.03,1.53),(-1.77,-.81,1.56)),
    (805,"Тёплый кинескоп",48,(25.47,1.08,1.50),(25.81,3.30,1.39),(25.52,1.64,1.47),(25.80,3.30,1.36)),
    (934,"Санька одёргивает друга",55,(-.07,-2.63,1.60),(-.85,-.85,1.59),(-.12,-2.37,1.54),(-.82,-.84,1.61)),
    (988,"Вован собирается выйти",40,(24.23,-.52,1.61),(25.13,.53,1.39),(24.34,-.40,1.64),(25.17,.54,1.42)),
    (1115,"Приоткрытая дверь кабинета",37,(29.22,.31,1.60),(30.18,2.91,1.70),(29.50,.65,1.61),(30.21,2.92,1.68)),
    (1190,"Минута у двери",40,(-2.71,-3.40,1.49),(-1.50,-.81,1.38),(-2.43,-3.20,1.52),(-1.39,-.81,1.45)),
    (1303,"Камера поднимается над крышей",26,(-11,-9,4.3),(-1.4,4.8,2.9),(-10.2,-6.8,9.3),(-.9,5.9,3.35)),
    (1482,"Санька и кассета",52,(-.14,-2.61,1.53),(-.92,-.9,1.45),(-.22,-2.27,1.49),(-.89,-.88,1.39)),
    (1530,"Лента в кармане",60,(-.57,-1.80,1.25),(-.77,-1.02,1.06),(-.59,-1.62,1.20),(-.77,-1.03,1.06)),
]


def add_cast(s):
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
    jacket=actors[0].head.parent
    cassette=s.pivot("Кассета / верх кармана",(.112,-.157,1.055),jacket)
    plastic=material("Кассета Вована / корпус","554744")
    tape=material("Синяя изолента","2265a8")
    s.box((0,0,0),(.125,.043,.051),plastic,parent=cassette)
    s.box((-.039,-.021,.001),(.027,.006,.054),tape,parent=cassette)
    thread=material("Край кармана у Саньки","a36352",weather=22)
    pocket=s.box((.112,-.174,1.033),(.151,.022,.031),thread,parent=jacket,name="Устье кармана")
    cover=pocket.modifiers.new("Закруглённый край кармана","BEVEL")
    cover.width=.007
    cover.segments=2
    for dx in (-.023,.022):
        s.tube((dx,-.024,.007),(dx,-.028,.007),.011,tape,sides=12,parent=cassette)
        reel=s.pivot("Бобина у кармана",(dx,-.030,.007),cassette)
        s.box((.004,0,.002),(.012,.002,.003),plastic,parent=reel)
        for f in (1,1471,1500,1530,1560):
            reel.rotation_euler.y=.15*max(f-1471,0)
            reel.keyframe_insert(data_path="rotation_euler",frame=f)
    for f,angle in ((1,0),(1452,0),(1468,.05),(1488,-.13),(1504,.12),(1517,-.09),(1538,0),(1552,.07),(1560,-.02)):
        cassette.rotation_euler.y=angle
        cassette.keyframe_insert(data_path="rotation_euler",frame=f)
    for i,rig in enumerate(actors):
        for f in sorted({1,TOTAL,*range(1,TOTAL+1,7)}):
            t=f*.031+i*1.89
            speaking=sum(beat(f,round(a*30)-5,round(a*30)+9,round(b*30)-10,round(b*30)+7)
                         for a,b,who,_ in PLAN["dialogue"] if who==("sanka","dimon","vovan")[i])
            notice=beat(f,300,340,399,458) if i==0 else 0
            react=beat(f,1450,1488,1531,1562) if i==0 else 0
            leave=ramp(f,1073,1118) if i==2 else 0
            glance=beat(f,1070,1086,1121,1134) if i==2 else 0
            lean=.025+.044*speaking
            rig.torso(Vector((.017*sin(t*.71)+.24*leave,.012*cos(t*.57)+.043*leave,.906+.009*cos(t*.82)+.012*sin(pi*leave))),
                      lean,.038*sin(t*.72),.064*sin(t*.45),f)
            rig.head.rotation_euler=(.036*cos(t*.51)+.21*notice+.19*react,
                                     .027*sin(t*.59),.075*cos(t*.43)-.48*notice-.57*glance)
            rig.head.keyframe_insert(data_path="rotation_euler",frame=f)
            for sign in (-1,1):
                step=(ramp(f,1073,1096) if sign==1 else ramp(f,1097,1118)) if i==2 else 0
                rig.limb(sign,False,Vector((sign*.144+.24*step,sign*.028+.043*step,.094+.047*sin(pi*step))),Vector((sign*.15,-1,0)),Quaternion(),f)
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
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.105,.171,.29,1)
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
    s.light("Свет первого этажа","AREA",(-1.80,5.24,2.15),(-1.35,1.0,.2),"ffd398",124,2.9)
    add_cast(s)
    for i,(first,label,lens,eye,aim,end_eye,end_aim) in enumerate(SHOTS):
        last=SHOTS[i+1][0]-1 if i+1<len(SHOTS) else TOTAL
        poses=[]
        for f in sorted({*range(first,last,6),last}):
            t=(f-first)/(last-first)
            ease=.65*t+.35*t*t*(3-2*t)
            poses.append((f,Vector(eye).lerp(Vector(end_eye),ease),Vector(aim).lerp(Vector(end_aim),ease)))
        cam=s.camera(f"{i+1:02d} · {label}",lens,poses)
        if i==0: scene.camera=cam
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
