"""Architectural details and the tape recorder at the bread counter."""
from math import cos, sin, tau
from random import Random
from ep01_geometry import material


def tape_deck(s,font):
    body=material("Магнитола / графитовый пластик","32383e")
    silver=material("Шкала приёмника","adb0a3",metal=.32)
    ivory=material("Наклейка кассеты","e1ce9b")
    blue=material("Синяя изолента","2265a8")
    black=material("Прорези динамика","111e28")
    x,y,z=.89,.76,1.063
    s.box((x,y+.055,z+.184),(.55,.17,.367),body)
    s.box((x,y-.035,z+.184),(.513,.025,.325),silver)
    s.box((x,y-.053,z+.276),(.446,.016,.051),black)
    for j in range(24):
        s.box((x-.20+j*.017,y-.063,z+.281),(.002,.003,.012 if j%4 else .022),ivory)
    s.box((x+.057,y-.067,z+.275),(.006,.004,.040),blue)
    s.box((x-.058,y-.058,z+.15),(.237,.017,.155),body)
    label=s.pivot("Кассета в деке до возврата",(0,0,0))
    label.keyframe_insert(data_path="location",frame=1650)
    label.location.z=-3
    label.keyframe_insert(data_path="location",frame=1651)
    s.box((x-.058,y-.070,z+.156),(.209,.008,.127),ivory,parent=label)
    s.box((x-.136,y-.077,z+.155),(.029,.006,.132),blue,parent=label)
    for xx in (x-.087,x-.026):
        s.tube((xx,y-.077,z+.159),(xx,y-.080,z+.159),.017,black,sides=20,parent=label)
        s.tube((xx,y-.081,z+.159),(xx,y-.083,z+.159),.007,silver,sides=9,parent=label)
        reel=s.pivot("Кассета / ход катушки",(xx,y-.083,z+.159))
        marker=s.box((.008,-.002,0),(.012,.002,.0035),ivory,parent=reel,name="Отблеск на бобине")
        for frame,value in ((1,True),(1278,False),(1450,True)):
            marker.hide_render=value
            marker.keyframe_insert(data_path="hide_render",frame=frame)
        for frame in range(1275,1454,6):
            reel.rotation_euler.y=(frame-1275)*.064
            reel.keyframe_insert(data_path="rotation_euler",frame=frame)
    lamp=s.box((x+.203,y-.068,z+.274),(.014,.007,.012),
               material("Индикатор ленты","f6ac54",glow=3.0),parent=s.root,name="Ход ленты")
    for frame,value in ((1,True),(1277,False),(1450,True)):
        lamp.hide_render=value
        lamp.keyframe_insert(data_path="hide_render",frame=frame)
    s.text("Сторона Б","Б",font,body,(x+.017,y-.078,z+.188),.043,size=.032,wall=True,parent=label)
    for j in range(12):
        s.box((x+.167,y-.058,z+.082+j*.012),(.087,.007,.004),black)
    for j in range(5):
        s.box((x-.16+j*.05,y+.012,z+.372),(.041,.062,.015 if j==1 else .024),silver)
    for xx in (x-.19,x+.19):
        s.box((xx,y+.106,z+.410),(.018,.021,.10),body)
    s.box((x,y+.106,z+.454),(.394,.023,.022),body)
    s.tube((x+.224,y+.11,z+.363),(x+.37,y+.11,z+.63),.004,silver)


def apartments(s,cx,y,width,h,index,snow,wall,font):
    stone=material("Цоколь "+str(index),"6c7776",weather=4)
    joint=material("Межпанельные швы "+str(index),"777c7d")
    rail=material("Ограждения "+str(index),"596e72",metal=.25)
    door=material("Дверь подъезда "+str(index),"425757")
    porcelain=material("Таблички "+str(index),"e3d3b6")
    gold=material("Подъездный свет "+str(index),"ffd696",glow=2.2)
    face=y-1.9
    s.box((cx,face-.015,.32),(width,.09,.65),stone)
    for j in range(int(h/1.82)):
        s.box((cx,face-.037,1.90*j+.14),(width,.025,.028),joint)
    for j in range(1,int(width/3.1)+1):
        s.box((cx-width/2+j*3.1,face-.035,h/2),(.026,.026,h),joint)
    dx=cx-width*.27
    s.box((dx,face-.17,.94),(1.39,.33,1.88),stone)
    s.box((dx,face-.35,.91),(1.04,.06,1.78),door)
    s.box((dx+.24,face-.397,1),(.025,.055,.18),porcelain)
    for j in range(3):
        s.box((dx,face-.78+j*.16,.054+j*.093),(1.72,1.13-j*.26,.108+j*.18),stone)
    s.box((dx,face-.47,2.03),(2.20,1.28,.14),snow)
    s.box((dx,face-.37,1.82),(.32,.11,.08),gold)
    s.box((dx+.90,face-.085,1.69),(.29,.048,.24),door)
    s.text("Номер дома",str(12+index*2),font,porcelain,(dx+.90,face-.116,1.69),.23,size=.18,wall=True)
    for j in range(1,int(h/1.82)):
        z=1.03+j*1.86
        for bay in range(1,int(width/1.55),4):
            x=cx-width/2+.92+bay*1.55
            s.box((x,face-.29,z-.53),(1.47,.65,.10),stone)
            for k in range(9):
                xx=x-.63+k*.157
                s.box((xx,face-.60,z-.22),(.021,.021,.59),rail)
            s.box((x,face-.60,z+.075),(1.32,.035,.038),rail)
            s.box((x,face-.60,z+.105),(1.33,.038,.024),snow)
    curtain=material("Занавески "+str(index),"c9b9a2")
    frame=material("Окрашенные рамы "+str(index),"b3aba1")
    for j in range(int(h/1.82)):
        for bay in range(int(width/1.55)):
            x=cx-width/2+.92+bay*1.55
            z=1.03+j*1.86
            s.box((x,face-.072,z-.465),(1.02,.16,.047),snow)
            for dx in (-.45,.45):
                s.box((x+dx,face-.064,z),(.042,.05,.97),frame)
            s.box((x,face-.088,z+.209),(.88,.044,.026),frame)
            if (j+bay+index)%3==0:
                for side in (-1,1):
                    edge=x+side*.391
                    s.mesh("Занавеска",[(edge,face-.084,z+.366),(edge-side*.15,face-.084,z+.366),
                           (edge-side*.059,face-.084,z-.14),(edge-side*.10,face-.084,z-.36),
                           (edge,face-.084,z-.36)],[(0,1,2,3,4)],curtain)
            if (bay+j*3)%7==2:
                s.box((x+.21,face-.092,z-.308),(.093,.030,.096),door)
                for k in range(3):
                    s.tube((x+.21,face-.096,z-.27),(x+.12+.085*k,face-.096,z-.06-.034*abs(1-k)),.015,door)
    for x in (cx-width*.46,cx+width*.46):
        s.tube((x,face-.12,.2),(x,face-.12,h),.055,rail)
    for k in range(3):
        x=cx-width*.33+k*width*.30
        s.box((x,y+.3,h+.25),(.65,.60,.50),wall)
        s.box((x,y+.3,h+.54),(.78,.70,.09),snow)
    s.tube((cx+.34,y,h),(cx+.34,y,h+1.6),.022,rail)
    for i in range(5):
        s.tube((cx-.28+i*.22,y-.30,h+1.31),(cx-.28+i*.22,y+.30,h+1.31),.015,rail)
    s.tube((cx-.36,y,h+1.31),(cx+.72,y,h+1.31),.018,rail)


def lane(s):
    m=material("Фонарное железо","454d51",metal=.42)
    light=material("Матовое стекло фонарей","ffcb86",glow=2.8)
    wood=material("Дворовая лавка","985d44",weather=7)
    for x,y in ((-3.8,2.6),(3.6,3.8),(-9.5,4.1)):
        s.tube((x,y,.04),(x,y,3.64),.064,m,end_radius=.037)
        s.tube((x,y,3.62),(x+.43,y,3.83),.032,m)
        s.oval((x+.44,y,3.73),(.18,.15,.082),light,sides=14)
        s.oval((x+.44,y,3.81),(.20,.17,.073),m,sides=14)
    for x,y in ((-4.9,2.08),(3.35,2.34)):
        for dx in (-.68,.68):
            s.box((x+dx,y,.25),(.072,.40,.48),m)
        for j in range(4):
            s.box((x,y-.16+j*.112,.49),(1.75,.087,.07),wood)
        for j in range(3):
            s.box((x,y+.19,.67+j*.116),(1.75,.067,.088),wood)
        for dx in (-.68,.68):
            s.box((x+dx,y+.20,.64),(.053,.06,.58),m)
