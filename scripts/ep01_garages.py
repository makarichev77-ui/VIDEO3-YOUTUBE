"""The cooperative garages, with hinged leaves and an occupied repair bay."""
from math import radians

from ep01_geometry import material, textured_material


def parked_car(stage, y, rubber, chrome):
    enamel = material("Workshop / faded sea-green enamel","5b8981",metal=.32)
    glass = material("Workshop / windshield","344951",metal=.52)
    ivory = material("Workshop / headlamps","e6cf96",glow=.27)
    stage.box((6.48,y,.52),(3.32,1.45,.56),enamel)
    stage.box((5.29,y,.805),(.98,1.41,.085),enamel)
    for sy in (-1,1):
        stage.tube((4.78,y+sy*.49,.60),(4.75,y+sy*.49,.60),.129,chrome,sides=12)
        stage.tube((4.746,y+sy*.49,.60),(4.731,y+sy*.49,.60),.105,ivory,sides=12)
        for x in (5.47,7.55):
            stage.tube((x,y+sy*.67,.34),(x,y+sy*.79,.34),.30,rubber,sides=14)
            stage.tube((x,y+sy*.792,.34),(x,y+sy*.803,.34),.15,chrome,sides=12)
    stage.box((4.795,y,.585),(.065,.61,.16),rubber)
    for i in range(5):
        stage.box((4.753,y,.527+i*.03),(.028,.58,.012),chrome)
    stage.box((4.77,y,.37),(.16,1.51,.085),chrome)
    stage.box((4.674,y,.40),(.012,.35,.11),ivory)
    stage.mesh("Windshield",[(5.72,y-.65,.83),(5.72,y+.65,.83),
               (6.15,y+.53,1.30),(6.15,y-.53,1.30)],[(0,3,2,1)],glass)
    stage.box((6.76,y,1.32),(1.26,1.10,.067),enamel)
    for sy in (-1,1):
        stage.tube((5.72,y+sy*.65,.83),(6.15,y+sy*.53,1.30),.039,enamel)
        stage.mesh("Rear side glass",[(5.72,y+sy*.67,.82),(6.14,y+sy*.54,1.3),
                   (7.39,y+sy*.54,1.3),(7.84,y+sy*.67,.82)],[(0,1,2,3)],glass)


def garages(stage, font, concrete, iron, colors, steel, rust):
    brick = textured_material("Workshop / baked brick", "assets/nanobanana/ep01/khrushchevka_brick.png", "a26950", scale=(3.0, 3.0, 3.0))
    mortar = material("Workshop / mortar","817869",weather=22)
    tar = material("Workshop / black rubber","242728")
    chalk = material("Workshop / stencil","dfd5a6",weather=12)
    red = material("Workshop / oxide primer","99563f",weather=32)
    garage_door_tex = textured_material("Workshop / Nano Banana graffiti door", "assets/nanobanana/ep01/garage_graffiti_rust.png", "3a5248", scale=(1.0, 1.0, 1.0))
    worklamp = material("Workshop / tungsten bulb","ffd59a",glow=4)
    for bay in range(5):
        y = -10.3+bay*2.85
        open_bay = bay==4
        paint = garage_door_tex if bay in (0, 3) else colors[(1,0,2,1,0)[bay]]
        height = 2.39 if bay%2==0 else 2.30
        roof_panel=stage.pivot("Sheet roof / fall to rear",(5.98,y,height+.045))
        roof_panel.rotation_euler.y=.055
        stage.box((0,0,0),(5.35,2.88,.115),iron,parent=roof_panel)
        stage.box((-2.65,0,-.04),(.075,2.91,.16),steel,parent=roof_panel)
        stage.box((5.98,y,.039),(5.30,2.82,.10),concrete)
        stage.box((8.52,y,1.11),(.16,2.82,2.22),mortar)
        for sign in (-1,1):
            stage.box((5.99,y+sign*1.34,1.15),(5.10,.134,2.30),mortar)
            stage.box((3.46,y+sign*1.34,1.14),(.29,.19,2.28),mortar)
            for j in range(15):
                stage.box((3.315,y+sign*1.34,.077+j*.148),(.045,.18,.137),brick)
        if open_bay:
            for row in range(15):
                for col in range(15):
                    start=3.45+col*.35-(row%2)*.175
                    lo,hi=max(3.44,start),min(8.54,start+.34)
                    if hi>lo:
                        stage.box(((lo+hi)/2,y+1.419,.076+row*.15),(hi-lo,.031,.139),brick)
        stage.box((3.48,y,2.244),(.24,2.71,.137),concrete)
        stage.box((3.37,y,2.146),(.12,2.62,.080),iron)
        stage.box((3.24,y,.066),(.53,2.66,.135),concrete)
        # The approach is a wedge, flush with the road at its outer edge.
        pts=[(2.76,y+d,.001) for d in (-1.25,1.25)]
        pts += [(3.03,y+d,z) for z in (.006,.13) for d in (-1.25,1.25)]
        stage.mesh("Ramped threshold",pts,[(0,4,5,1),(0,2,4),(1,5,3),(2,3,5,4)],concrete)
        for sign in (-1,1):
            hinge=stage.pivot("Garage / gate hinge",(3.40,y+sign*1.255,.135))
            angle=(84 if sign==1 else 66) if open_bay else 0
            hinge.rotation_euler.z=radians(-sign*angle)
            cy=-sign*.621
            stage.box((0,cy,.985),(.071,1.226,1.97),paint,parent=hinge)
            for h in (.06,.977,1.925):
                stage.box((.060,cy,h),(.065,1.195,.059),iron,parent=hinge)
            stage.tube((.063,-sign*.056,.10),(.063,-sign*1.16,1.88),.027,iron,parent=hinge)
            for n in range(8):
                stage.box((-.043,-sign*(.09+.148*n),.98),(.028,.037,1.80),paint,parent=hinge)
            for z in (.30,1.67):
                stage.box((-.066,-sign*.17,z),(.039,.31,.060),iron,parent=hinge)
                stage.tube((-.067,0,z-.08),(-.067,0,z+.08),.045,iron,parent=hinge)
            for j in range(3):
                stage.box((-.064,-sign*(.13+j*.29),.095+.035*j),
                          (.012,.031,.15+.05*j),red,parent=hinge)
            if sign==-1:
                stage.box((-.064,cy,1.47),(.036,.39,.195),iron,parent=hinge)
                number=stage.text("Garage number",str(21+bay),font,chalk,
                                  (-.091,cy,1.47),.31,size=.16,depth=.001,parent=hinge,wall=True)
                number.rotation_euler.z=radians(-90)
                stage.box((-.058,-sign*1.16,.95),(.052,.14,.087),steel,parent=hinge)
                if not open_bay:
                    for oy in (-.025,.025):
                        stage.tube((-.10,-sign*1.15+oy,.888),(-.10,-sign*1.15+oy,.943),.011,steel,parent=hinge)
                    stage.box((-.104,-sign*1.15,.869),(.062,.099,.088),iron,parent=hinge)
            else:
                stage.box((-.062,cy,1.66),(.041,.32,.18),tar,parent=hinge)
                for j in range(4):
                    stage.box((-.088,cy,1.594+j*.041),(.035,.30,.013),steel,parent=hinge)
        if open_bay:
            parked_car(stage,y,tar,steel)
            for z in (.77,1.42):
                stage.box((7.06,y-1.13,z),(2.12,.34,.066),rust)
                for j in range(5):
                    stage.tube((6.28+j*.32,y-1.13,z+.035),(6.28+j*.32,y-1.13,z+.22),.076,
                               red if j%2 else paint)
            stage.tube((5.23,y,2.09),(5.23,y,2.31),.015,iron)
            stage.oval((5.23,y,2.045),(.14,.14,.055),worklamp)
            stage.light("Workshop practical","POINT",(5.1,y,1.86),(5.3,y,.6),"ffbf7d",105,.25)
