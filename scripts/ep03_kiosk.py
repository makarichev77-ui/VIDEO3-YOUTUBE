"""Winter bread kiosk, serving ledge and staggered blocks of flats."""
from math import sin, cos
from random import Random
from ep01_geometry import material


def winter(s, font):
    rng = Random(31)
    snow = material("Наст", "c0cccf", weather=4)
    ice = material("Утоптанная тропа","90969b",weather=9)
    teal = material("Эмаль ларька","476263",weather=6)
    trim = material("Оконная рама","34514e")
    enamel = material("Вывеска","254447")
    amber = material("Медовые буквы","ffdc94",glow=.55)
    wood = material("Столешница","997050",weather=4)
    back = material("Доска за прилавком","bd8b5e")
    shadow = material("Сумрак в киоске","685851")
    glass = material("Стекло в сумерках","485467")
    flour = material("Бумага","e6cca2")
    crust = material("Хрустящая корочка","c98542",weather=6)
    cuts = material("Мука в надрезах","eac18a")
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
            s.oval((-1.11+j*.44,1.27,z+.11),(.181,.105,.086),crust,sides=14)
    s.box((0,1.31,2.63),(3.88,1.20,.41),enamel)
    s.text("Световые буквы","Л А К О М К А",font,amber,(0,.692,2.65),3.14,size=.36,wall=True)
    s.box((0,1.87,2.88),(4.13,2.60,.14),snow)
    s.box((0,1.02,1.01),(3.06,.87,.10),wood)
    for x in (-1.73,1.72):
        s.box((x,.787,1.61),(.28,.019,.37),flour)
        s.text("Ценник","ХЛЕБ",font,enamel,(x,.769,1.65),.23,size=.065,wall=True)
    # Low packing table. Its top is the exact support plane for the hero loaf.
    s.box((0,-.415,.881),(1.13,.35,.044),wood)
    for x in (-.50,.50):
        for y in (-.54,-.29):
            s.box((x,y,.44),(.045,.045,.88),trim)
    s.box((0,.82,2.246),(2.65,.083,.045),amber)
    lead=s.pivot("Последний батон / общая траектория",(0,0,0))
    shell=s.loft("Низ и корочка",[(0,0,z,rx,ry) for z,rx,ry in
           ((-.065,.114,.058),(-.054,.155,.072),(-.022,.171,.081),(.010,.168,.083),(.037,.155,.077),(.058,.132,.065),(.072,.091,.045))],
           crust,sides=24,parent=lead)
    # Conform each score to the actual triangulated crust, including the near side
    # that the camera sees when Natka lifts it. The slit tapers at both ends.
    from math import pi
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    surface=BVHTree.FromPolygons([v.co.copy() for v in shell.data.vertices],
                                 [p.vertices[:] for p in shell.data.polygons])
    toast=material("Подпечённый край надреза","a35e32")
    for poly in shell.data.polygons:
        poly.use_smooth=True
    for cx in (-.082,0,.082):
        for width,offset,mat in ((.013,.0007,toast),(.008,.0016,cuts)):
            vertices=[]
            for j in range(19):
                t=j/18
                y=-.058+.101*t
                x=cx+(t-.5)*.045
                for sign in (-1,1):
                    edge=x+sign*width*(.015+.985*sin(pi*t)**.68)
                    point,normal,_,_=surface.ray_cast(Vector((edge,y,.16)),Vector((0,0,-1)))
                    vertices.append(point+offset*normal)
            faces=[(j,j+1,j+3,j+2) for j in range(0,len(vertices)-2,2)]
            s.mesh("Запечённый надрез",vertices,faces,mat,lead)
    wall=[material("Панель "+str(i),c) for i,c in enumerate(("928686","738089","697888"))]
    lamp=material("Кухни", "ffd6a2",glow=1.2)
    sill=material("Переплёты","4d5961")
    for i,(cx,y,width,h) in enumerate(((-7.8,8,11,7.6),(5,11,13,11.3),(-17,15,8,11),(14,20,10,14))):
        s.box((cx,y,h/2),(width,3.8,h),wall[i%3])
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
    s.light("Мягкое небо","AREA",(-3,-5,6),(0,0,1),"d9e7ff",550,6)
    s.light("Лампа в окошке","AREA",(.2,.62,2.32),(0,-.65,1.10),"ffbd78",190,1.45)
    s.light("Низкое зимнее солнце","SUN",(-6,4,7),(0,0,0),"ffe1bc",2,.23)
    return lead
