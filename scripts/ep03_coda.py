"""Two practical inserts for the transition from the bread stall to the school."""
from math import cos, sin, tau, pi
from random import Random

from ep01_geometry import material


def counter_insert(s,font):
    # The insert begins after the shopkeeper has taken the cassette out. Keep
    # the new objects below the ledge until this cut, out of all earlier shots.
    holder=s.pivot("Кассета у окошка / возврат залога",(.68,.646,-2))
    holder.keyframe_insert(data_path="location",frame=1650)
    holder.location.z=1.061
    holder.keyframe_insert(data_path="location",frame=1651)
    black=material("Корпус кассеты / графит","2c3437")
    cream=material("Этикетка / бумага","d9cbb2")
    steel=material("Втулки и винты","888782",metal=.45)
    blue=material("Та же синяя изолента","246aa8")
    tape=material("Магнитный слой","412e27")
    card=material("Чек из кассы","e6d9bb")
    ink=material("Выцветшая краска на чеке","5e594c")
    brass=material("Мелочь на прилавке","b89b63",metal=.62)
    s.box((0,0,.009),(.223,.138,.016),black,parent=holder)
    s.box((0,.011,.018),(.199,.090,.002),cream,parent=holder)
    s.box((-.073,.001,.020),(.023,.132,.002),blue,parent=holder)
    s.box((0,-.039,.019),(.082,.010,.003),tape,parent=holder)
    for x in (-.033,.033):
        for r,z,m in ((.015,.021,black),(.010,.022,steel),(.006,.023,black)):
            s.tube((x,.004,z-.001),(x,.004,z),r,m,sides=12,parent=holder)
    for x in (-.102,.102):
        for y in (-.058,.058):
            s.tube((x,y,.017),(x,y,.018),.003,steel,sides=8,parent=holder)
    s.text("Маркировка кассеты","Б",font,black,(.081,.034,.021),.022,size=.020,depth=.0001,parent=holder)
    s.box((.185,.018,.001),(.113,.115,.002),card,parent=holder)
    for y,words in ((.054,"ЛАКОМКА"),(.025,"ХЛЕБ   1"),(.004,"ОПЛАЧЕНО")):
        s.text("Кассовый чек",words,font,ink,(.185,y,.003),.094,size=.014,depth=.0001,parent=holder)
    for x,y in ((.143,-.035),(.179,-.044)):
        s.tube((x,y,.002),(x,y,.006),.014,brass,sides=24,parent=holder)
        s.text("Монета","1",font,ink,(x,y,.0065),.008,size=.009,depth=.0001,parent=holder)


def school_insert(s,font):
    x,y=14.08,-8.60
    wood=material("Медовая школьная парта","956b48",weather=9)
    ivory=material("Чертёжная бумага","ded8bd")
    grid=material("Линовка","9fac9e")
    graphite=material("Мягкий графит","424344")
    ruler=material("Дерево линейки","c69960",weather=24)
    paint=material("Карандаш, бутылочная эмаль","21544c")
    cedar=material("Очиненная древесина","c99c68")
    ferrule=material("Клеймо","d5b875",metal=.52)
    s.box((x,y,.833),(2,1.52,.092),wood)
    top=.884
    for i in range(3):
        s.box((x,y+.01*i,.880+i*.0012),(.56,.41,.0012),ivory,yaw=.003*i)
    for i in range(-23,24):
        s.box((x+i*.011,y,top),(.00033,.393,.0002),grid)
    for i in range(-17,18):
        s.box((x,y+i*.011,top),(.54,.00033,.0002),grid)
    def line(ax,ay,bx,by):
        s.tube((x+ax,y+ay,top+.001),(x+bx,y+by,top+.001),.00065,graphite,sides=5)
    for pts in ((-.17,.13,-.04,.13),(-.04,.13,-.04,.061),(-.04,.061,-.17,.061),
                (-.17,.061,-.17,.13),(-.17,.13,-.142,.153),(-.142,.153,-.014,.153),
                (-.014,.153,-.04,.13),(-.014,.153,-.014,.086),(-.014,.086,-.04,.061)):
        line(*pts)
    for k in range(48):
        a,b=tau*k/48,tau*(k+1)/48
        line(.092+.040*cos(a),.089+.040*sin(a),.092+.040*cos(b),.089+.040*sin(b))
    s.text("Штамп листа","ЧЕРЧЕНИЕ   /   9 Б",font,graphite,
           (x+.153,y-.15,top+.002),.155,size=.014,depth=.00013)
    # His pencil rolls off the signature as the bell decays.
    s.text("Владелец чертежа","Вова, 9 «Б»",font,graphite,
           (x+.015,y+.025,top+.0018),.085,size=.013,depth=.00008)
    for i in range(14):
        line(-.166+i*.009,.061,-.150+i*.009,.083)
    # A dog-eared green exercise book and cedar shavings break the flat field.
    cover=material("Школьная тетрадь / зелёная обложка","65796c",weather=18)
    s.box((x-.10,y+.242,top+.005),(.26,.12,.009),ivory,yaw=-.06)
    s.box((x-.10,y+.242,top+.010),(.266,.125,.0018),cover,yaw=-.06)
    s.box((x-.098,y+.229,top+.0112),(.111,.046,.001),ivory,yaw=-.06)
    s.text("Этикетка тетради","ТЕТРАДЬ",font,graphite,(x-.098,y+.23,top+.013),.078,size=.015,depth=.0001)
    rng=Random(139)
    for i in range(3):
        cx=x-.16+.021*i
        cy=y-.107+rng.uniform(-.009,.007)
        strip=[]
        for j in range(11):
            a=.21+j*.235
            for radius,h in ((.006,.001),(.014,.004+.002*sin(j*.7))):
                strip.append((cx+cos(a)*radius,cy+sin(a)*radius,top+h))
        s.mesh("Завиток стружки",strip,[(2*k,2*k+1,2*k+3,2*k+2) for k in range(10)],cedar)
    s.box((x,y-.071,top+.004),(.328,.026,.008),ruler)
    for i in range(61):
        dx=-.150+i*.005
        tick=.008 if i%10==0 else .005 if i%2==0 else .003
        s.box((x+dx,y-.058-tick/2,top+.0082),(.0007,tick,.00025),graphite)
    pivot=s.pivot("Гранёный карандаш",(x,y,top+.009))
    # Six-sided barrel with its point towards the left edge of the notebook.
    pencil=s.pivot("Ось грифеля",(0,0,0),pivot)
    pencil.rotation_euler.y=pi/2
    for lo,hi,r1,r2,m in ((-.115,-.111,.0004,.0016,graphite),(-.111,-.093,.0016,.0065,cedar),
                          (-.093,.088,.0065,.0065,paint),(.088,.094,.0065,.0065,ferrule),
                          (.094,.100,.0065,.0058,paint)):
        s.loft("Грань карандаша",[(0,0,lo,r1,r1),(0,0,hi,r2,r2)],m,sides=6,parent=pencil)
    pivot.rotation_euler.z=.063
    for frame,dy,angle in ((2003,.028,0),(2013,.021,1.05),(2031,-.027,7.33),
                           (2041,-.045,10.47),(2048,-.043,10.13),(2057,-.044,10.47),(2100,-.044,10.47)):
        pivot.location.y=y+dy
        pivot.rotation_euler.x=angle
        pivot.keyframe_insert(data_path="location",frame=frame)
        pivot.keyframe_insert(data_path="rotation_euler",frame=frame)
    s.light("Окно класса","AREA",(x-.90,y+.34,2.38),(x,y,top),"adc9ee",27,1.40)
    s.light("Лампа школьной парты","AREA",(x+.50,y+.63,1.65),(x,y,top),"ffd096",18,.52)
