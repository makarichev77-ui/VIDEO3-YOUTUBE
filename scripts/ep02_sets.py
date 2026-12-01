"""An unfinished concrete frame, a cooperative and a snow-covered waste lot."""
from math import sin, pi
from random import Random
from ep01_geometry import material, textured_material
from ep01_yard import facade, tree
from ep01_weather import sky, flurries


def motion(obj, prop, values):
    for frame, value in values:
        setattr(obj, prop, value)
        obj.keyframe_insert(data_path=prop,frame=frame)


def lot(stage,font):
    rng=Random(1999)
    concrete=material("Precast concrete","81838b",weather=19)
    trim=material("Chalk","c1c5bb",weather=12)
    snow=material("First snow","d3d9df",weather=19)
    steel=material("Ironwork","414756",metal=.4,weather=12)
    rust=material("Oxidized steel","975440",metal=.25,weather=28)
    dark=material("Garage night blue","283c51",weather=13)
    mint=material("Garage teal","437874",weather=30)
    lit=material("Sodium window","f6be80",glow=1.5)
    cold=material("Blue window","4c647c",metal=.3)
    earth=textured_material("Frozen earth","assets/nanobanana/ep01/asphalt_cracked.png","625b58",scale=(14,14,1))
    stage.box((0,0,-.17),(74,75,.32),earth)
    for i in range(220):
        x,y=rng.uniform(-22,22),rng.uniform(-13,19)
        stage.oval((x,y,-.012),(rng.uniform(.24,1.05),rng.uniform(.17,.57),rng.uniform(.018,.049)),snow,sides=8)
    for cx,cy in ((-9.2,6.6),(-5.4,6.6),(-1.6,6.6),(2.2,6.6),(6.0,6.6),(9.8,6.6)):
        stage.box((cx,cy+1.6,1.34),(3.68,3.54,2.68),concrete)
        stage.box((cx,cy-.20,1.25),(3.30,.12,2.44),mint if cx<0 else dark)
        for j in range(15):
            stage.box((cx+(j-7)*.213,cy-.279,1.25),(.045,.07,2.35),steel)
        for z in (.36,1.90):
            stage.box((cx,cy-.30,z),(3.28,.074,.047),rust)
        stage.box((cx,cy+1.57,2.72),(3.78,3.80,.16),rust)
        stage.box((cx,cy+1.57,2.818),(3.71,3.76,.043),snow)
        stage.box((cx+.12,cy-.35,1.12),(.17,.06,.10),steel)
    for x,y,n in ((-12,18,6),(2,19,7),(15,21,5),(-22,7,5)):
        facade(stage,x,y,n,(concrete,trim,steel,trim,cold,dark,lit,steel),rng)
    for x in (-8.7,-5.7):
        for y in (-1.9,1.3,4.5):
            stage.box((x,y,3.0),(.38,.38,6.0),concrete)
            for dx in (-.11,.11):
                stage.tube((x+dx,y,6),(x+dx,y,6.63),.016,rust)
    for z in (2.9,5.83):
        for x in (-8.7,-5.7):
            stage.box((x,1.3,z),(.32,6.75,.39),concrete)
        for y in (-1.9,1.3,4.5):
            stage.box((-7.2,y,z),(3.38,.33,.41),concrete)
        stage.box((-7.24,2.87,z+.23),(3.52,3.3,.16),concrete)
    for i in range(19):
        x=-9.2+i*.18
        stage.box((x,-2.62,.76),(.16,.10,1.5+rng.uniform(-.1,.12)),rust)
    for i in range(36):
        x,y=rng.uniform(-6,-3.3),rng.uniform(-1.8,4.4)
        stage.box((x,y,.10),(.36,.20,.16),rust if i%3 else concrete,yaw=rng.uniform(-.7,.7))
    for x in (2.55,4.63):
        stage.tube((x,3.9,0),(x,3.9,3.2),.067,steel)
    stage.box((3.59,3.9,2.69),(3.28,.18,1.43),steel)
    stage.box((3.59,3.79,2.69),(3.13,.035,1.29),mint)
    stage.text("Местный автосервис","АВТОСЕРВИС",font,trim,(3.59,3.752,3.03),2.40,size=.21,wall=True)
    stage.text("Вывеска","У МИХАЛЫЧА",font,lit,(3.59,3.75,2.71),2.85,size=.35,wall=True)
    stage.text("Подпись","ЧИНИМ ДАЖЕ ИНОПЛАНЕТНЫЕ КОРЫТА",font,trim,(3.59,3.75,2.36),2.9,size=.112,wall=True)
    bark=material("Bare birch","a39689",weather=18)
    for x,y,h in ((-3.8,3.9,4.7),(7.7,.4,5.2),(8.3,10,5.3),(-11.2,-4.8,5.1)):
        tree(stage,rng,x,y,h,bark,[rust])
    for x in (-6.6,6.8):
        stage.tube((x,5.2,0),(x,5.2,5.4),.072,steel)
        stage.box((x,5.0,5.41),(.31,.52,.11),steel)
        stage.box((x,4.94,5.34),(.23,.37,.036),lit)
    last=(-6.6,5.2,5.25)
    for i in range(1,28):
        t=i/27
        at=(-6.6+13.4*t,5.2,5.25-.82*sin(pi*t))
        stage.tube(last,at,.013,steel,sides=5)
        last=at
    stage.light("November sun","SUN",(-6,-6,5),(0,0,0),"ffc39a",1.9,.13)
    stage.light("Winter bounce","AREA",(2,-4,4),(0,0,1.0),"b5d8ff",650,6)
    stage.light("Orange rim","AREA",(1,4,4),(0,0,1.5),"ffc083",480,3.5)
    sky(stage)
    flurries(stage)
