"""Winter bread kiosk, serving ledge and staggered blocks of flats."""
from math import sin, cos
from random import Random
from ep01_geometry import material, textured_material
from ep03_street import tape_deck, apartments, lane
from ep03_bread import split_loaf
from ep03_reference_props import rye_loaf, shop_skin


def winter(s, font):
    rng = Random(31)
    snow = material("Наст", "bbcbdc", weather=4)
    ice = material("Утоптанная тропа","90969b",weather=9)
    teal = material("Эмаль ларька","476263",weather=6)
    trim = material("Оконная рама","34514e")
    amber = material("Медовые буквы","ffdc94",glow=.55)
    wood = material("Столешница","997050",weather=4)
    back = material("Доска за прилавком","bd8b5e")
    glass = material("Стекло в сумерках","485467")
    flour = material("Бумага","e6cca2")
    crust = material("Хрустящая корочка","c98542",weather=6)
    s.box((0,3,-.17),(90,110,.34),snow)
    s.oval((-1.9,-.08,.005),(5.4,1.08,.016),ice,sides=36)
    for i in range(63):
        x=rng.uniform(-7.3,1.1); y=rng.uniform(-1,.34)
        s.oval((x,y,.019),(.045,.109,.005),ice,sides=8)
    # A recessed shop window with visible depth and bread racks behind the frame.
    s.box((0,2.4,1.38),(3.8,1.65,2.76),teal)
    s.box((0,1.23,.54),(3.82,.81,1.08),teal)
    for x in (-1.68,1.68):
        s.box((x,1.20,1.65),(.46,.79,1.36),teal)
    s.box((0,1.38,2.41),(3.82,1.10,.28),teal)
    s.box((0,1.56,1.67),(2.89,.12,1.27),back)
    for x in (-1.4,0,1.4):
        s.box((x,.818,1.67),(.055,.085,1.29),trim)
    for z in (1.04,1.66,2.30):
        s.box((0,.824,z),(2.85,.08,.048),trim)
    for z in (1.16,1.67):
        s.box((0,1.28,z),(2.78,.40,.047),back)
        for j in range(6):
            x=-1.11+j*.44
            if (j+round(z*4))%3==0:
                s.loft("Формовой ржаной",[(x,1.27,z+h,rx,ry) for h,rx,ry in
                       ((.022,.123,.078),(.090,.14,.088),(.14,.125,.082),(.157,.09,.062))],wood,sides=8)
            else:
                s.oval((x,1.27,z+.094),(.175,.105,.080),crust,sides=24)
            if j in (0,3,5):
                s.box((x,1.066,z-.003),(.19,.012,.070),flour)
                s.text("Цена",("2-40","3-10","1-85")[j%3],font,trim,(x,1.057,z-.002),.164,size=.048,wall=True)
    s.box((0,1.91,2.72),(3.86,2.44,.78),teal)
    s.box((0,1.02,1.01),(3.06,.87,.10),wood)
    # Low packing table. Its top is the exact support plane for the hero loaf.
    s.box((0,-.415,.881),(1.13,.35,.044),wood)
    for x in (-.50,.50):
        for y in (-.54,-.29):
            s.box((x,y,.44),(.045,.045,.88),trim)
    s.box((0,.82,2.246),(2.65,.083,.045),amber)
    shop_skin(s)
    tape_deck(s,font)
    lane(s)
    lead=s.pivot("Ржаная буханка / общая траектория",(0,0,0))
    rye_loaf(s,lead)
    split_loaf(s,lead)
    wall=[material("Панель "+str(i),c,weather=3) for i,c in enumerate(("ae9480","a3a99f","808c90"))]
    # Tiled in metres: individual brick courses keep a consistent size on the
    # front, projecting balconies and side elevations.
    brick=textured_material("Кирпич / соседняя пятиэтажка","assets/nanobanana/ep01/khrushchevka_brick.png",
                            "a28c78",scale=(.54,.54,.54))
    nodes=brick.node_tree.nodes
    coords=next((n for n in nodes if n.type=="TEX_COORD"),None)
    if coords:
        mapping=next(n for n in nodes if n.type=="MAPPING")
        brick.node_tree.links.new(coords.outputs["Object"],mapping.inputs["Vector"])
    wall[0]=brick
    lamp=material("Кухни", "ffd6a2",glow=1.2)
    sill=material("Переплёты","4d5961")
    for i,(cx,y,width,h) in enumerate(((-7.8,8,11,7.6),(5,11,13,11.3),(-17,15,8,11),(14,20,10,14))):
        s.box((cx,y,h/2),(width,3.8,h),wall[i%3])
        apartments(s,cx,y,width,h,i,snow,wall[i%3],font)
        s.box((cx,y,h+.03),(width+.16,3.94,.09),snow)
        for floor in range(int(h/1.82)):
            for bay in range(int(width/1.55)):
                x=cx-width/2+.92+bay*1.55; z=1.03+floor*1.86
                s.box((x,y-1.91,z),(.88,.09,.92),sill)
                m=lamp if (bay*3+floor*7+i)%9<4 else glass
                for off in (-.197,.197):
                    s.box((x+off,y-1.965,z),(.35,.03,.77),m)
                if bay%4==1:
                    s.box((x,y-2.13,z-.34),(1.28,.45,.36),wall[i%3])
    for x,y in ((-5.3,2.8),(3.9,5),(7.7,4.5),(-8.3,5.9)):
        bark=trim
        s.tube((x,y,0),(x+.08,y,3.2),.12,bark,end_radius=.045)
        for j in range(7):
            a=j*2.39
            base=(x+.05,y,1.55+j*.21)
            tip=(x+cos(a)*(1.12-j*.05),y+sin(a)*.78,2.61+j*.19)
            s.tube(base,tip,.052,bark,end_radius=.012)
    s.light("Мягкое небо","AREA",(-3,-5,6),(0,0,1),"b6ceff",310,6)
    s.light("Лампа в окошке","AREA",(.2,.62,2.32),(0,-.65,1.10),"ffc37e",190,1.6)
    s.light("Низкое зимнее солнце","SUN",(-6,4,7),(0,0,0),"a9c5ec",1.24,.18)
    return lead
