"""Schoolyard and classroom props built from the five SHORT_04 source images."""
from math import cos, sin, tau, pi
from pathlib import Path
from random import Random

import bpy
from ep01_geometry import material, textured_material

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/ep04/blender"


def image_mat(label, number, glow=0):
    path, = ASSETS.glob(f"ep04_blender_{number:02}_*.jpg")
    mat = material(label, "808994")
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    pic = nodes.new("ShaderNodeTexImage")
    pic.image = bpy.data.images.load(str(path), check_existing=True)
    bsdf = nodes.get("Principled BSDF")
    links.new(pic.outputs["Color"], bsdf.inputs["Base Color"])
    if glow:
        links.new(pic.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = glow
    return mat


def patch(s, name, positions, mat, coords=((0,1),(1,1),(1,0),(0,0)), parent=None):
    face = s.mesh(name, positions, [(3,2,1,0)], mat, parent or s.root)
    uv = face.data.uv_layers.new(name="Проекция")
    for item in face.data.loops:
        uv.data[item.index].uv = coords[item.vertex_index]


def front(s,name,x1,x2,y,z1,z2,mat,coords=((0,1),(1,1),(1,0),(0,0))):
    patch(s,name,[(x1,y,z2),(x2,y,z2),(x2,y,z1),(x1,y,z1)],mat,coords)


def carousel(s):
    steel = material("Трубы карусели / оголённое железо", "713f3d", weather=52, metal=.28)
    oxidized = material("Нижний обод / ржавчина", "673e31", weather=91, metal=.22)
    wood = material("Вытертые доски сиденья", "95806f", weather=32)
    photo = image_mat("Фрагмент реечной скамьи карусели",1)
    center = (1.00,-.05,0)
    moving = s.pivot("Карусель / вращающаяся рама",center)
    s.tube((1,-.05,0),(1,-.05,.26),.17,oxidized,sides=16)
    s.tube((0,0,.16),(0,0,.216),1.22,oxidized,sides=52,parent=moving)
    s.tube((0,0,.22),(0,0,1.08),.082,oxidized,sides=14,parent=moving)
    for i in range(32):
        a,b = tau*i/32,tau*(i+1)/32
        if i not in (7,8,9,23,24,25):
            for r,z in ((1.19,.29),(1.19,1.05)):
                s.tube((r*cos(a),r*sin(a),z),(r*cos(b),r*sin(b),z),.026,steel,sides=8,parent=moving)
    for i in range(4):
        a = i*tau/4+.22
        x,y = 1.16*cos(a),1.16*sin(a)
        s.tube((0,0,1.05),(x,y,1.05),.024,steel,parent=moving)
        s.tube((x,y,.23),(x,y,1.05),.029,steel,parent=moving)
        if i%2==0:
            s.tube((x*.66,y*.66,.27),(x*.84,y*.84,.55),.025,steel,parent=moving)
            for k in range(5):
                rad=.64+k*.087
                xx,yy=rad*cos(a),rad*sin(a)
                s.box((xx,yy,.548),(.078,.68,.038),wood,yaw=a,parent=moving)
                corners=[(xx+u*cos(a)-v*sin(a),yy+u*sin(a)+v*cos(a),.568)
                         for u,v in ((-.037,.33),(.037,.33),(.037,-.33),(-.037,-.33))]
                patch(s,"Шпон на рейке",corners,photo,((.70,.47),(.75,.49),(.71,.32),(.65,.39)),moving)
    for f, angle in ((1,-.22),(95,.24),(180,.52),(400,.65),(1560,.65)):
        moving.rotation_euler.z=angle
        moving.keyframe_insert(data_path="rotation_euler",frame=f)


def school(s,font):
    brick=material("Школа / кирпичная кладка", "69544f", weather=27)
    stone=material("Бетонные откосы", "88827b",weather=12)
    zinc=material("Кровельное железо", "465362",weather=15,metal=.38)
    frame=material("Окрашенная рама", "736f63",weather=28)
    warm=material("Тёплый свет кабинетов", "ffaa57",glow=1.8)
    dark=material("Неосвещённое стекло", "324958",metal=.37)
    wall=image_mat("Фронтальная проекция кирпичного фасада",2,.22)
    s.box((0,8.35,3.8),(13.8,5.80,7.60),brick)
    front(s,"Фотопроекция по лицевой кладке",-6.74,6.74,5.441,.26,7.47,wall)
    s.box((0,8.30,7.64),(14.04,5.97,.18),zinc)
    s.box((0,5.40,.17),(13.88,.27,.34),stone)
    s.box((0,5.36,5.00),(13.67,.17,.090),stone)
    # Match the projecting masonry and frames to pixel positions of the
    # three complete bays in the source, preserving depth under an oblique view.
    for top,bottom in ((28,130),(189,293),(352,458)):
        roof_z=.26+7.21*(1-top/500)
        sill_z=.26+7.21*(1-bottom/500)
        mid_z=(roof_z+sill_z)/2
        for left,right in ((53,146),(190,285),(318,411)):
            x1=-6.74+13.48*left/500
            x2=-6.74+13.48*right/500
            x=(x1+x2)/2
            width=x2-x1
            for edge in (x1,x2):
                s.box((edge,5.420,mid_z),(.056,.067,roof_z-sill_z),frame)
            s.box((x,5.364,sill_z),(width+.09,.207,.065),stone)
            s.box((x,5.410,roof_z+.10),(width+.30,.154,.110),stone)
        for x in (-2.28,4.90):
            s.tube((x,5.413,sill_z-.1),(x,5.413,roof_z+.25),.018,zinc,sides=8)
    for side in (-1,1):
        for bay in range(3):
            for floor,z in enumerate((1.43,3.65,6.07)):
                y=6.52+1.67*bay
                x=side*6.92
                s.box((x,y,z),(.045,1.11,1.44),warm if floor==0 and bay==1 else dark)
                s.box((x+side*.035,y,z-.72),(.18,1.28,.074),stone)
                s.box((x+side*.05,y,z),(.055,.055,1.44),frame)
    s.box((4.8,5.15,.89),(1.51,.60,1.78),zinc)
    for i in range(3):
        s.box((4.8,4.33+i*.15,.065+.08*i),(2.0,.41,.13+.16*i),stone)
    s.box((4.8,5.02,2.04),(2.00,1.06,.12),stone)
    s.text("Табличка","ШКОЛА",font,warm,(4.8,4.471,2.12),.89,size=.14,wall=True)
    for i in range(3):
        s.box((-4+i*3.6,8.6,7.96),(.66,1.30,.65),brick)
        s.box((-4+i*3.6,8.6,8.30),(.78,1.44,.095),zinc)


def courtyard(s):
    asphalt=material("Асфальт после оттепели","444956",weather=22)
    wet=material("Мокрый асфальт","485362",metal=.51,weather=27)
    kerb=material("Школьный парапет","666c69",weather=34)
    grass=material("Зимняя трава","65584c",weather=14)
    bark=material("Стволы в сумерках","4b3b37",weather=21)
    iron=material("Ограждения и трубы","57505a",metal=.35)
    bulb=material("Оранжевый фонарь","ffb664",glow=3)
    chalk=[material("Мел "+str(i),c,weather=79) for i,c in enumerate(("e9dfd4","d09b9a","a6babb"))]
    s.box((0,0,-.17),(110,95,.32),asphalt)
    s.box((.0,2.88,-.003),(12,1.12,.025),wet)
    s.box((-3.05,.70,-.007),(1.49,14,.026),wet)
    s.box((-.25,-1.92,.34),(1.30,.48,.68),kerb)
    s.box((-.25,-1.92,.698),(1.39,.54,.037),kerb)
    rng=Random(87)
    for i in range(8):
        x=rng.uniform(-.67,.18)
        y=rng.uniform(-2.10,-1.82)
        s.tube((x,y,.733),(x+rng.uniform(.028,.091),y+rng.uniform(-.037,.041),.733),
               rng.uniform(.020,.032),chalk[i%3],end_radius=.017,sides=7)
    for i in range(35):
        x,y=rng.uniform(-.66,.25),rng.uniform(-2.10,-1.79)
        s.oval((x,y,.722),(.009,.007,.004),chalk[i%3])
    for i in range(90):
        x,y=rng.uniform(-16,16),rng.uniform(-14,6)
        if abs(x+3.05)>.90 and abs(y-2.88)>.75:
            s.oval((x,y,.003),(rng.uniform(.1,.45),.10,.009),grass,sides=10)
    for x,y in ((-5.8,1.8),(3.8,2.8),(-9.1,3.5),(7.7,.1)):
        tip=(x+.11,y+.08,3.95)
        s.tube((x,y,0),tip,.114,bark,end_radius=.031)
        for j in range(9):
            a=2.4*j
            z=1.48+j*.245
            end=(x+cos(a)*(1.71-j*.14),y+sin(a)*(1.49-j*.12),z+.85)
            s.tube((x+.05,y+.04,z),end,.034,bark,end_radius=.008)
            s.tube(((end[0]+x)/2,(end[1]+y)/2,z+.43),(end[0]-.27,end[1]+.23,z+1.12),.016,bark,end_radius=.004)
    for x,y in ((-4.1,-.5),(5.65,2.46),(-10,6.3)):
        s.tube((x,y,0),(x,y,4.16),.054,iron,end_radius=.028)
        s.tube((x,y,4.13),(x+.44,y,4.35),.026,iron)
        s.oval((x+.44,y,4.31),(.123,.078,.042),bulb,sides=12)
        s.light("Янтарный свет двора","POINT",(x+.44,y,4.15),(x,y,0),"ffb66a",280,1.33)
    for i,(x,y) in enumerate(((-16,10),(-13,18),(14,17),(25,11),(0,25),(27,27),(-24,22))):
        concrete=material("Дальний дом "+str(i), ("535d72","4c5968","665d61")[i%3],weather=7)
        h=10+i%4*2.9
        s.box((x,y,h/2),(9.5,4.2,h),concrete)
        for z in range(1,int(h),2):
            for j in range(5):
                s.box((x-3.8+1.9*j,y-2.12,z),(.80,.048,.79),bulb if (z*j+i)%8 in (1,4) else iron)


def classroom(s,font):
    # Interior is placed independently of the exterior facade so both sets
    # are available in a single packed project without hidden replacement walls.
    x=25
    plaster=image_mat("Бирюзовая штукатурка коридора",5)
    cement=material("Торцы стен", "96917f", weather=15)
    sill=material("Крашеное дерево окон", "71695e",weather=25)
    floor=material("Крашеный школьный пол","644d44",weather=18)
    timber=material("Парта / древесина","785541",weather=32)
    metal=material("Сварные рамы парт","384849",metal=.30)
    desk=image_mat("Фото чертежа, верхняя проекция",3,.10)
    paper=material("Края бумаги","d9d4c3",weather=20)
    ruler=material("Линейка","b7976a",weather=19)
    yellow=material("Медовая эмаль КОНСТРУКТОР","dc9f44",weather=35)
    cedar=material("Очиненная древесина","c59968")
    graphite=material("Грифель","353132",metal=.13)
    rubber=material("Серый ластик","bfb1a5",weather=16)
    glass=material("Синий свет окна","6b90b2",glow=.36)
    s.box((x,2,-.061),(8,9,.12),floor)
    for i in range(32):
        s.box((x-4+i*.25,1.91,.001),(.003,8.9,.003),timber)
    for j in range(4):
        l=x-4+2*j
        s.box((l+1,4.49,1.59),(2,.21,3.18),cement)
        front(s,"Облупившаяся стена",l,l+2,4.381,.02,3.15,plaster)
    # Thick frame, bevel strips, mullions and deep recess of the TV window.
    s.box((x+.77,3.69,1.88),(2.12,.122,1.54),glass)
    for dx in (-1.05,0,1.05):
        s.box((x+.77+dx,3.57,1.88),(.075,.24,1.61),sill)
    for z in (1.08,1.99,2.67):
        s.box((x+.77,3.56,z),(2.23,.29,.085),sill)
    s.box((x+.77,3.44,1.05),(2.35,.55,.09),cement)
    s.box((x+.81,3.41,.671),(1.65,.46,.39),sill)
    for j in range(18):
        s.tube((x+.02+.089*j,3.17,.54),(x+.02+.089*j,3.17,.83),.016,cement)
    for y in (1.2,2.48):
        for dx in (-1.52,1.36):
            xx=x+dx
            s.box((xx,y,.728),(1.22,.65,.072),timber)
            for off in (-.48,.48):
                s.tube((xx+off,y-.20,0),(xx+off,y-.20,.69),.023,metal)
                s.tube((xx+off,y+.20,0),(xx+off,y+.20,.69),.023,metal)
    s.box((x,1.66,.764),(1.03,.82,.057),timber)
    patch(s,"Потёртая столешница",
          [(x-.50,2.06,.794),(x+.50,2.06,.794),(x+.50,1.26,.794),(x-.50,1.26,.794)],desk,
          ((.04,.26),(.93,.26),(.93,.035),(.04,.035)))
    s.box((x-.013,1.650,.796),(.47,.52,.0028),paper,yaw=-.06)
    patch(s,"Фото чистого участка чертежа",
          [(x-.24,1.91,.798),(x+.221,1.89,.798),(x+.202,1.389,.798),(x-.255,1.406,.798)],desk,
          ((.229,.638),(.571,.690),(.631,.295),(.264,.233)))
    s.box((x+.08,1.867,.808),(.326,.031,.015),ruler,yaw=-.28)
    for i in range(34):
        dx=-.134+i*.008
        s.box((x+.08+dx*cos(.28),1.871-dx*sin(.28),.816),
              (.00055,.009 if i%5==0 else .004,.0003),graphite,yaw=-.28)
    s.box((x+.16,1.731,.807),(.049,.030,.017),rubber,yaw=-.55)
    pencil=s.pivot("Гранёный карандаш / со стола",(x+.10,1.548,.805))
    along=pencil.rotation_euler
    along.z=-.66
    axis=s.pivot("Ось карандаша",(0,0,0),pencil)
    axis.rotation_euler=(0,pi/2,0)
    for a,b,r0,r1,mat in ((-.10,-.097,.0004,.0016,graphite),(-.097,-.078,.0016,.0062,cedar),
                          (-.078,.090,.0062,.0062,yellow),(.090,.094,.0062,.0057,yellow)):
        s.loft("Шестигранный профиль",[(0,0,a,r0,r0),(0,0,b,r1,r1)],mat,sides=6,parent=axis)
    s.text("Клеймо карандаша","КОНСТРУКТОР 2М",font,graphite,(0,0,.0063),.12,size=.008,depth=.00002,parent=pencil)
    crt(s,x+.80)
    corridor(s,x+5,font,plaster,sill,cement)
    s.light("Свет от окна класса","AREA",(x+.93,3.25,2.45),(x,.9,1),"b9d1ff",105,2.2)
    s.light("Потолочный свет класса","AREA",(x-.35,.65,2.90),(x,1.6,.65),"ffd19b",166,2.2)


def crt(s,x):
    photo=image_mat("Маска и рекламный свет кинескопа",4,.95)
    plastic=material("Графитовый кожух кинескопа","33363c",weather=30)
    feet=material("Чёрная резина","202938")
    y,z=3.36,1.36
    s.box((x,y+.15,z),(.69,.41,.54),plastic,parent=s.root,name="Глубокий корпус ЭЛТ").modifiers.new("Фаска корпуса","BEVEL").width=.030
    s.box((x,y+.32,z+.025),(.61,.21,.45),plastic)
    for j in range(8):
        s.box((x+.347,y+.078+j*.033,z+.075),(.008,.015,.19),feet)
    for side in (-1,1):
        s.box((x+side*.21,y+.045,z-.281),(.095,.16,.031),feet)
    # Actual convex shell. UV corners crop away the black studio backdrop.
    verts,faces=[],[]
    n=10
    for m in range(n+1):
        v=m/n
        for k in range(n+1):
            u=k/n
            verts.append((x+(u-.5)*.696,y-.062-.029*(sin(pi*u)*sin(pi*v)),z+(v-.5)*.536))
    for j in range(n):
        for i in range(n):
            a=j*(n+1)+i
            faces.append((a,a+1,a+n+2,a+n+1))
    screen=s.mesh("Выпуклый кинескоп",verts,faces,photo,s.root)
    uv=screen.data.uv_layers.new(name="Фронт ЭЛТ")
    for loop in screen.data.loops:
        i,j=loop.vertex_index%(n+1),loop.vertex_index//(n+1)
        uv.data[loop.index].uv=(.113+.77*i/n,.132+.71*j/n)
    for poly in screen.data.polygons:
        poly.use_smooth=True


def corridor(s,x,font,plaster,sill,cement):
    for j in range(4):
        a=3.1-1.6*j
        patch(s,"Стена коридора / штукатурка",[(x+.93,a,2.88),(x+.93,a-1.6,2.88),
              (x+.93,a-1.6,.04),(x+.93,a,.04)],plaster)
    s.box((x,2.84,.010),(2.30,6.9,.062),cement)
    for z in (.12,2.6):
        s.box((x+.888,.13,z),(.083,5.91,.06),sill)
    s.box((x,3.05,1.45),(1.98,.12,2.94),sill)
    glow_strip=material("Свет в проёме класса","ffbd68",glow=1.6)
    opening=material("Тень внутри кабинета","41474b")
    s.box((x,2.955,1.08),(1.10,.041,2.16),opening)
    door=s.pivot("Створка, приоткрытая в коридор",(x-.52,2.92,0))
    door.rotation_euler.z=-.66
    s.box((.48,0,1.06),(.96,.052,2.13),cement,parent=door)
    s.box((.85,-.040,.99),(.103,.027,.037),sill,parent=door)
    s.box((x+.48,2.922,1.09),(.019,.011,2.12),glow_strip)

    glow=material("Лампа школьного коридора","ffd696",glow=2.1)
    s.box((x,2.26,2.83),(.78,.28,.05),glow)
    s.text("Номер кабинета","ЧЕРЧЕНИЕ",font,glow,(x,2.886,2.36),.79,size=.12,wall=True)
    s.light("Дежурный свет коридора","AREA",(x,2.26,2.75),(x,.6,.35),"ffd79e",108,1.10)
