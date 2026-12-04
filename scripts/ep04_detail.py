"""Close-up props and trim for the forbidden classroom sequence."""
from math import cos, sin, pi, tau
from pathlib import Path
from random import Random

import bpy
from ep01_cassette import perforated
from ep01_geometry import material
from ep03_costumes import spun_wool

ROOT=Path(__file__).resolve().parents[1]


def hoodie(s,actor,font,total):
    chest=actor.head.parent
    fleece=material("Трикотаж кармана Саньки","874c40")
    spun_wool(fleece)
    edge=material("Шов кармана","a26757")
    tape=material("Кассета / графитовый корпус","262a30")
    ivory=material("Кассета / кремовая бумага","dcc8a8")
    red=material("Кассета / красная полоска","a73c31")
    blue=material("Синяя изолента","2563a5")
    ink=material("Рукописная этикетка","2b2829")
    recess=material("Устье кармана / внутренняя сторона","442d2e")

    profile=[(.890,.115,.151),(.904,.144,.163),(.950,.156,.174),
             (.999,.126,.168),(1.044,.088,.155),(1.052,.083,.151)]
    columns=13
    verts=[]
    for z,half,depth in profile:
        for i in range(columns):
            u=2*i/(columns-1)-1
            verts.append((half*u,-depth-.039*(1-u*u),z))
    faces=[(r*columns+i,r*columns+i+1,(r+1)*columns+i+1,(r+1)*columns+i)
           for r in range(len(profile)-1) for i in range(columns-1)]
    bag=s.mesh("Центральный карман худи",verts,faces,fleece,chest)
    for poly in bag.data.polygons:
        poly.use_smooth=True
    thick=bag.modifiers.new("Толщина ткани","SOLIDIFY")
    thick.thickness=.003
    for side in (-1,1):
        for row in range(len(profile)-1):
            a=verts[row*columns+(0 if side==-1 else columns-1)]
            b=verts[(row+1)*columns+(0 if side==-1 else columns-1)]
            s.tube(a,b,.0025,edge,sides=6,parent=chest)
    for i in range(columns-1):
        a,b=verts[-columns+i],verts[-columns+i+1]
        s.tube(a,b,.0032,recess,sides=6,parent=chest)

    carry=s.pivot("Кассета в кармане / проявление",(0,-.153,.995),chest)
    prop=s.pivot("Кассета из первой серии",(0,0,0),carry)
    prop.scale=(.34,)*3
    prop.rotation_euler.x=pi/2
    for x in (-.08,.08):
        perforated(s,prop,x,.081,.090,.032,.011,tape)
        reel=s.pivot("Вращение открытой бобины",(x,0,0),prop)
        for i in range(32):
            a,b=i*tau/32,(i+1)*tau/32
            s.tube((.027*cos(a),.027*sin(a),.012),(.027*cos(b),.027*sin(b),.012),
                   .003,ivory,sides=4,parent=reel)
        for i in range(6):
            a=i*tau/6
            s.tube((.027*cos(a),.027*sin(a),.013),(.020*cos(a+.10),.020*sin(a+.10),.013),
                   .0032,ivory,sides=4,parent=reel)
        for frame in (1,1500,1530,1560,1590,total):
            reel.rotation_euler.z=.125*max(0,frame-1500)
            reel.keyframe_insert(data_path="rotation_euler",frame=frame)
    s.box((0,.059,.012),(.300,.044,.002),ivory,parent=prop)
    s.box((0,.079,.014),(.298,.008,.002),red,parent=prop)
    s.box((0,-.055,.012),(.299,.035,.002),ivory,parent=prop)
    s.box((-.128,.014,.014),(.036,.131,.003),blue,parent=prop)
    s.text("Та же записка на кассете","НЕ ВКЛЮЧАТЬ, БАТЯ УБЬЁТ",font,ink,(.028,.051,.014),.232,
           size=.019,depth=.0001,parent=prop)
    for f,z,y,angle in ((1,.990,-.161,0),(1488,.990,-.161,0),(1511,1.016,-.176,-.04),
                        (1537,1.066,-.174,.025),(1565,1.080,-.173,-.062),
                        (1586,1.082,-.172,.028),(total,1.078,-.171,-.02)):
        carry.location=(.004 if f>=1511 else 0,y,z)
        carry.rotation_euler.y=angle
        carry.keyframe_insert(data_path="location",frame=f)
        carry.keyframe_insert(data_path="rotation_euler",frame=f)


def rounded_box(s,name,at,size,mat,radius,parent=None):
    piece=s.box(at,size,mat,name=name,parent=parent or s.root)
    modifier=piece.modifiers.new("Скруглённые рёбра","BEVEL")
    modifier.width=radius
    modifier.segments=2
    return piece


def door(s,font,x,y,opening,placard=False,reverse_plate=False):
    surround=material("Косяк / тёмная морилка","493a33",weather=19)
    wood=material("Лакированный шпон","876047",weather=31)
    panel=material("Шпонированные филёнки","6e4a36",weather=26)
    rim=material("Светлая потёртая фаска","a17a55",weather=21)
    brass=material("Патинированная латунь","be9b63",metal=.62)
    bolts=material("Фурнитура / загрязнение","4c4438",metal=.41)
    enamel=material("Школьная табличка / молочная эмаль","d8ccb4")
    for side in (-1,1):
        rounded_box(s,"Наличник",(x+side*.506,y,1.085),(.078,.173,2.17),surround,.013)
        rounded_box(s,"Фальц",(x+side*.461,y+.025,1.064),(.026,.093,2.11),rim,.006)
    rounded_box(s,"Верхний наличник",(x,y,2.160),(1.064,.172,.095),surround,.014)
    rounded_box(s,"Порог",(x,y,.011),(1.03,.22,.025),rim,.005)
    hinge=s.pivot("Дверная створка / настоящая ось",(x-.459,y-.027,.025))
    hinge.rotation_euler.z=opening
    rounded_box(s,"Полотно",(.440,0,1.02),(.88,.057,2.04),wood,.017,hinge)
    for z,h in ((.46,.60),(1.49,.78)):
        rounded_box(s,"Обвязка филёнки",(.442,-.029,z),(.68,.018,h+.082),rim,.012,hinge)
        rounded_box(s,"Углублённая филёнка",(.442,-.043,z),(.628,.014,h),panel,.012,hinge)
    for z in (.23,1.76):
        s.tube((.018,-.044,z-.049),(.018,-.044,z+.049),.010,bolts,sides=10,parent=hinge)
    rounded_box(s,"Планка замка",(.778,-.039,1.0),(.051,.013,.126),brass,.012,hinge)
    s.tube((.779,-.044,1.032),(.779,-.079,1.032),.012,brass,parent=hinge)
    s.tube((.779,-.078,1.032),(.693,-.080,1.034),.010,brass,parent=hinge)
    s.tube((.777,-.048,.968),(.777,-.052,.968),.006,bolts,parent=hinge)
    if reverse_plate:
        back=s.pivot("Коридорная сторона полотна",(.88,0,0),hinge)
        back.rotation_euler.z=pi
        for z,h in ((.46,.60),(1.49,.78)):
            rounded_box(s,"Филёнка снаружи",(.44,-.030,z),(.68,.021,h+.082),panel,.014,back)
        rounded_box(s,"Планка ручки снаружи",(.102,-.043,1.0),(.049,.016,.119),brass,.009,back)
        s.tube((.104,-.041,1.032),(.104,-.081,1.032),.012,brass,parent=back)
        s.tube((.104,-.081,1.032),(.193,-.081,1.032),.010,brass,parent=back)
        rounded_box(s,"Коридорная эмалевая табличка",(.44,-.046,1.59),(.249,.012,.084),enamel,.008,back)
        s.text("Название на двери","Класс",font,bolts,(.44,-.055,1.592),.167,size=.047,depth=.0004,parent=back,wall=True)
    if placard:
        rounded_box(s,"Табличка на створке",(.438,-.054,1.68),(.236,.008,.086),enamel,.008,hinge)
        s.text("Класс","Класс",font,bolts,(.438,-.059,1.679),.168,size=.047,depth=.0004,parent=hinge,wall=True)
        for xlocal in (.341,.536):
            s.tube((xlocal,-.059,1.676),(xlocal,-.063,1.676),.004,bolts,parent=hinge)
    return hinge


def glazing(s,x,front):
    # A distant plate behind the sash receives moving occlusion from real branches
    # and a separate gloss layer, so camera motion produces depth at the panes.
    distant=material("Вечерние дома за стеклом","587088")
    nodes,links=distant.node_tree.nodes,distant.node_tree.links
    pic=nodes.new("ShaderNodeTexImage")
    pic.image=bpy.data.images.load(str(ROOT/"assets/ep04/inserts/ep04_insert_05_school_roof_plan.jpg"),check_existing=True)
    bsdf=nodes.get("Principled BSDF")
    links.new(pic.outputs["Color"],bsdf.inputs["Base Color"])
    links.new(pic.outputs["Color"],bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value=.72
    wood=material("Оконная рама / старая слоновая кость","948a74",weather=32)
    seal=material("Замазка и тёмные пазы","534e45",weather=42)
    edge=material("Тонкая фаска оконного переплёта","b4a58a",weather=16)
    branch=material("Ветки за стеклом","303441",weather=13)
    reflection=material("След света на стекле","8696b2",metal=.38)
    fresnel=reflection.node_tree.nodes.new("ShaderNodeLayerWeight")
    opacity=reflection.node_tree.nodes.new("ShaderNodeMath")
    opacity.operation="MULTIPLY_ADD"
    opacity.inputs[1].default_value=.18
    opacity.inputs[2].default_value=.038
    reflection.node_tree.links.new(fresnel.outputs["Fresnel"],opacity.inputs[0])
    reflection.node_tree.links.new(opacity.outputs[0],reflection.node_tree.nodes["Principled BSDF"].inputs["Alpha"])
    front(s,"Вид из кабинета",-1.62+x,1.61+x,4.76,.81,2.91,distant,((.04,.92),(.96,.92),(.96,.53),(.04,.53)))
    for dx in (-.89,.33,.60):
        for i in range(5):
            z=1.44+.18*i
            s.tube((x+dx,4.35,z-.13),(x+dx-.21*cos(i*1.35),4.25,z+.178),.013-i*.0015,branch,end_radius=.003)
    for dx in (-1.032,-.336,.354,1.041):
        rounded_box(s,"Вертикальный переплёт",(x+dx,3.535,1.877),(.058,.123,1.545),wood,.007)
        s.box((x+dx+.035,3.594,1.877),(.012,.024,1.52),seal)
    for z in (1.105,2.189,2.641):
        rounded_box(s,"Поперечина рамы",(x,3.545,z),(2.15,.135,.068),wood,.007)
        s.box((x,3.477,z+.026),(2.14,.011,.010),edge)
    for dx in (-.684,.011,.697):
        front(s,"Полупрозрачное стекло",x+dx-.322,x+dx+.322,3.584,1.14,2.60,reflection)
    for dx in (-.348,.354):
        rounded_box(s,"Шпингалет",(x+dx,3.465,1.575),(.031,.020,.10),seal,.004)
        s.tube((x+dx,3.447,1.57),(x+dx-.047,3.447,1.566),.008,edge,sides=10)
    rounded_box(s,"Подоконник с фаской",(x,3.445,1.051),(2.34,.504,.086),wood,.014)
