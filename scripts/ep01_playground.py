"""An older courtyard playground tucked behind the cooperative garages."""
from math import cos, radians, sin, tau
from random import Random

from ep01_geometry import material
from ep01_timeline import FRAME_COUNT


def swings(stage, x, y, blue, red, steel, wood, cement):
    top = 2.43
    for side in (-1, 1):
        rail = x+side*1.48
        for sign in (-1, 1):
            foot = (rail+side*.15,y+sign*.81,.05)
            stage.box((foot[0],foot[1],.035),(.34,.32,.13),cement)
            stage.tube(foot,(rail,y,top),.065,blue,sides=8)
        stage.tube((rail+side*.085,y-.46,1.10),(rail+side*.085,y+.46,1.10),
                   .035,red,sides=8)
        stage.oval((rail,y,top),(.09,.085,.077),steel)
    stage.tube((x-1.58,y,top),(x+1.58,y,top),.067,red,sides=10)
    for seat, dx in enumerate((-.71,.71)):
        hanger=stage.pivot("Swing / suspended seat", (x+dx,y,top))
        for dx_chain in (-.24,.24):
            stage.tube((dx_chain,0,-.045),(dx_chain,0,-1.91),.018,steel,sides=6,parent=hanger)
            stage.oval((dx_chain,0,-.08),(.045,.026,.057),steel,parent=hanger)
        stage.box((0,0,-1.94),(.58,.27,.078),wood,parent=hanger)
        for side in (-1,1):
            stage.box((side*.243,0,-1.885),(.038,.24,.046),blue,parent=hanger)
        for f in range(1371,FRAME_COUNT+18,18):
            hanger.rotation_euler.x=radians((3.3 if seat==0 else 2.25)*sin((f-1371)/35+seat*1.77))
            hanger.keyframe_insert(data_path="rotation_euler",frame=f)


def horizontal_bars(stage, x, y, blue, yellow, steel, cement):
    heights = (2.14,2.14,1.60)
    rails = (x-1.16,x,x+1.15)
    for rail,h in zip(rails,heights):
        stage.box((rail,y,.045),(.30,.30,.14),cement)
        stage.tube((rail,y,.08),(rail,y,h+.12),.065,blue,sides=8)
        stage.oval((rail,y,h+.118),(.067,.067,.041),steel)
    for left,right,h in zip(rails,rails[1:],(2.10,1.57)):
        stage.tube((left,y,h),(right,y,h),.034,yellow,sides=8)
        for rail in (left,right):
            stage.tube((rail,y,h-.051),(rail,y,h+.051),.077,steel,sides=8)


def sandbox(stage, x, y, sand, timber, blue, yellow, snow, rng):
    stage.box((x,y,.075),(2.36,2.10,.14),sand)
    for side, color in ((-1,blue),(1,yellow)):
        stage.box((x+side*1.23,y,.141),(.15,2.25,.25),timber)
        stage.box((x,y+side*1.09,.141),(2.31,.14,.25),timber)
        stage.box((x+side*1.23,y,.281),(.29,2.27,.063),color)
        stage.box((x,y+side*1.09,.281),(2.24,.27,.063),color)
        stage.oval((x+side*1.02,y-side*.56,.149),(.104,.32,.018),snow,sides=9)
    for i in range(5):
        stage.oval((x+rng.uniform(-.68,.56),y+rng.uniform(-.66,.59),.137),
                   (.24,.21,.057),sand,sides=7)
    stage.tube((x+.08,y-.17,.177),(x+.39,y-.32,.205),.023,yellow,sides=7)
    stage.oval((x+.47,y-.35,.188),(.128,.074,.025),blue,sides=8)


def bench(stage, x, y, yaw, wood, steel, bolts):
    root=stage.pivot("Playground / timber bench",(x,y,0))
    root.rotation_euler.z=yaw
    for sign in (-1,1):
        leg=sign*.75
        for side in (-1,1):
            stage.tube((leg,side*.19,.007),(leg,side*.18,.45),.034,steel,parent=root)
        stage.tube((leg,.17,.41),(leg,.28,.93),.033,steel,parent=root)
    for i in range(4):
        stage.box((0,-.177+i*.122,.472),(2.06,.107,.067),wood,parent=root)
    for i in range(3):
        stage.box((0,.231+i*.028,.65+i*.108),(2.06,.056,.084),wood,parent=root)
        for sign in (-1,1):
            stage.oval((sign*.75,.201+i*.028,.65+i*.108),(.019,.007,.019),bolts,parent=root)


def playground(stage):
    rng=Random(72)
    yard=material("Playground / frozen earth","81786a",weather=26)
    grit=material("Playground / aggregate speckles","8b8270",weather=20)
    cement=material("Playground / split concrete edging","b0a694",weather=18)
    sand=material("Playground / ochre sand","a28960",weather=24)
    blue=material("Playground / worn sky-blue enamel","648fa4",weather=32,metal=.18)
    red=material("Playground / old oxide-red paint","bb644c",weather=30,metal=.16)
    yellow=material("Playground / faded ochre paint","d6b054",weather=32,metal=.14)
    timber=material("Playground / weathered timber","89715b",weather=21)
    steel=material("Playground / brackets and suspensions","505860",weather=25,metal=.35)
    frost=material("Playground / melting snow","cbd2d5",weather=23)
    stage.mesh("Trampled play court",[(8.82,-2.16,.007),(15.83,-2.20,.007),(16.4,.51,.007),
               (16.15,4.85,.007),(9.05,4.92,.007),(8.83,2.72,.007)],
               [(0,1,2,3,4,5)],yard)
    for i in range(18):
        x=9.09+i*.395
        for y in (-2.23,4.94):
            if y>0 and i<4:
                continue
            stage.box((x,y,.043),(.376,.15,.13),cement)
    for i in range(10):
        stage.box((16.27,-1.79+i*.66,.049),(.16,.635,.13),cement)
    for i in range(8):
        stage.box((6.95+i*.419,3.40,.029),(.399,1.02,.089),cement)
    for i in range(42):
        x=rng.uniform(9.02,16.0)
        y=rng.choice((-1,1))*rng.uniform(1.86,2.25)+1.26
        stage.oval((x,y,.012),(.16*rng.uniform(.25,2.9),rng.uniform(.056,.29),.014),
                   frost if i%4 else grit,sides=7)
    swings(stage,10.66,.47,blue,red,steel,timber,cement)
    horizontal_bars(stage,12.82,3.44,blue,yellow,steel,cement)
    sandbox(stage,10.14,3.48,sand,timber,blue,yellow,frost,rng)
    bench(stage,12.94,-1.37,radians(13),timber,blue,steel)
    bench(stage,12.62,4.63,radians(188),timber,blue,steel)
    for x,y in ((15.64,3.9),(14.58,-1.61),(8.82,4.9)):
        stage.tube((x,y,.05),(x,y,.58),.135,blue,sides=8)
        stage.oval((x,y,.59),(.133,.133,.023),steel,sides=8)
