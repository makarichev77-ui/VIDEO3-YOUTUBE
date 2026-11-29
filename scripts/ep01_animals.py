"""Courtyard animals. Each beat has a distinct silhouette and a screen direction."""
from math import cos, pi, radians, sin

from ep01_geometry import material


def ears(stage, root, x, y, z, size, fur, lining):
    for side in (-1,1):
        b=(x,y+side*size*.70,z)
        vertices=[(b[0]-.30*size,b[1]-size*.37,z),
                  (b[0]-.30*size,b[1]+size*.37,z),
                  (b[0]+.28*size,b[1]+side*.10*size,z),
                  (b[0]-.24*size,b[1]+side*.26*size,z+size)]
        stage.mesh("Pricked ear",vertices,[(0,1,3),(1,2,3),(2,0,3),(0,2,1)],fur,root)
        stage.mesh("Inner ear",[(x+.014,y,z+.009) for x,y,z in
                   (vertices[1],vertices[2],vertices[3])],[(0,1,2)],lining,root)


def yard_dog(stage):
    tan=material("Dog / cinnamon","bc8250")
    saddle=material("Dog / charcoal saddle","524338")
    cream=material("Dog / ruff","e1c7a4")
    nose=material("Dog / nose","251e20")
    root=stage.pivot("Дворовый пёс",(-.5,-1.38,.06))
    body=stage.pivot("Trot suspension",(0,0,0),root)
    stage.oval((0,0,.37),(.38,.128,.145),tan,parent=body)
    stage.oval((-.036,0,.433),(.28,.123,.094),saddle,parent=body)
    stage.oval((.24,0,.405),(.134,.131,.173),cream,parent=body)
    head=stage.pivot("Dog / listen",(.286,0,.494),body)
    stage.oval((.022,0,.071),(.125,.106,.131),tan,parent=head)
    stage.oval((.144,0,.046),(.105,.075,.062),cream,parent=head)
    stage.oval((.234,0,.055),(.029,.057,.034),nose,parent=head)
    ears(stage,head,.015,0,.157,.094,saddle,tan)
    for side in (-1,1):
        stage.oval((.089,side*.085,.105),(.018,.010,.018),nose,parent=head)
    tail=stage.pivot("Dog / tail",(-.307,0,.40),body)
    stage.tube((0,0,0),(-.17,0,.13),.053,tan,end_radius=.042,parent=tail)
    stage.tube((-.17,0,.13),(-.31,0,.22),.044,cream,end_radius=.009,parent=tail)
    legs=[]
    for x in (-.23,.23):
        for side in (-1,1):
            leg=stage.pivot("Dog / leg",(x,side*.083,.32),root)
            knee=-.038 if x<0 else .008
            stage.tube((0,0,0),(knee,0,-.158),.057,tan,end_radius=.035,parent=leg)
            shin=stage.pivot("Dog / hock",(knee,0,-.158),leg)
            stage.tube((0,0,0),(.012,0,-.127),.037,tan,end_radius=.024,parent=shin)
            stage.oval((.036,0,-.135),(.055,.035,.027),cream,parent=shin)
            legs.append((leg,shin,side*(1 if x>0 else -1)))
    root.rotation_euler.z = radians(164)
    for frame in range(580,715,2):
        t=(frame-580)/134
        phase=t*2*pi*5
        x = 2.47-2.31*t
        pavement = min(1, max(0, (.88-x)/.32))
        root.location=(x,.20+.59*t,-.020+.078*pavement)
        root.keyframe_insert(data_path="location",frame=frame)
        body.location.z=.011*(1-cos(2*phase))
        body.keyframe_insert(data_path="location",frame=frame)
        head.rotation_euler.y=.08*sin(2*phase)
        head.keyframe_insert(data_path="rotation_euler",frame=frame)
        tail.rotation_euler.z=.30*sin(phase)
        tail.keyframe_insert(data_path="rotation_euler",frame=frame)
        for leg,shin,diagonal in legs:
            leg.rotation_euler.y=diagonal*.44*cos(phase)
            shin.rotation_euler.y=.33*max(0,diagonal*sin(phase))
            # Lower the planted leg by its lost vertical reach during the stance.
            swing = max(0, diagonal*sin(phase))
            leg.location.z = .32 - .031*cos(phase)**2 + .029*swing
            leg.keyframe_insert(data_path="location",frame=frame)
            for joint in (leg,shin):
                joint.keyframe_insert(data_path="rotation_euler",frame=frame)

    for leg,shin,_ in legs:
        leg.location.z = .32
        leg.keyframe_insert(data_path="location",frame=722)
        for joint in (leg,shin):
            joint.rotation_euler.y = 0
            joint.keyframe_insert(data_path="rotation_euler",frame=722)
    for frame in range(725,1501,12):
        head.rotation_euler.z = .24*sin(frame/63)
        head.keyframe_insert(data_path="rotation_euler",frame=frame)
        tail.rotation_euler.z = .26*sin(frame/14)
        tail.keyframe_insert(data_path="rotation_euler",frame=frame)


def bench_cat(stage):
    fur=material("Cat / ginger","c2753e")
    bib=material("Cat / pale muzzle","f0cea0")
    stripe=material("Cat / stripes","71432d")
    pupil=material("Cat / pupil","24251f")
    green=material("Cat / iris","b8c785")
    cat=stage.pivot("Кошка на лавке",(2.26,3.76,.506))
    cat.rotation_euler.z=radians(-97)
    stage.oval((-.047,0,.14),(.144,.098,.135),fur,parent=cat)
    stage.oval((.035,0,.211),(.085,.080,.145),fur,parent=cat)
    for side in (-1,1):
        stage.tube((.07,side*.040,.19),(.091,side*.047,.036),.033,bib,parent=cat)
        stage.oval((.103,side*.049,.026),(.045,.031,.024),bib,parent=cat)
    head=stage.pivot("Cat / follows the pick",(.065,0,.342),cat)
    stage.oval((0,0,0),(.080,.091,.076),fur,parent=head)
    ears(stage,head,-.02,0,.043,.074,stripe,fur)
    for side in (-1,1):
        stage.oval((.064,side*.047,.012),(.016,.024,.013),green,parent=head)
        stage.oval((.078,side*.047,.012),(.006,.006,.012),pupil,parent=head)
        stage.oval((.071,side*.024,-.022),(.025,.030,.021),bib,parent=head)
        for j in range(2):
            stage.tube((.072,side*.033,-.020),(.086,side*(.093+j*.008),-.010-j*.012),
                       .0017,bib,parent=head)
    stage.oval((.093,0,-.010),(.010,.012,.009),stripe,parent=head)
    tail=stage.pivot("Cat / curled tail",(-.12,-.035,.084),cat)
    for a,b,r,mat in [((0,0,0),(-.09,-.08,-.04),.028,fur),
                      ((-.09,-.08,-.04),(-.02,-.14,-.053),.026,stripe),
                      ((-.02,-.14,-.053),(.10,-.15,-.034),.024,fur)]:
        stage.tube(a,b,r,mat,end_radius=r*.83,parent=tail)
    for f in range(985,1502,9):
        head.rotation_euler.z=.32*sin(f/34)-.27
        head.rotation_euler.y=.09*cos(f/17)
        head.keyframe_insert(data_path="rotation_euler",frame=f)
        tail.rotation_euler.z=.21*sin(f/21)
        tail.keyframe_insert(data_path="rotation_euler",frame=f)


def flight(stage):
    back=material("Pigeon / slate","536076")
    ash=material("Pigeon / breast","8b99a0")
    tips=material("Pigeon / primaries","303748")
    for i in range(5):
        root=stage.pivot("Голубь %02d"%i,(0,0,0))
        stage.oval((0,0,0),(.147,.061,.065),ash,parent=root)
        stage.oval((.095,0,.061),(.061,.054,.062),back,parent=root)
        stage.tube((.138,0,.059),(.183,0,.053),.016,tips,end_radius=.002,parent=root)
        stage.mesh("Fan tail", [(-.07,-.035,0),(-.245,-.062,.015),
                   (-.252,.062,.015),(-.07,.035,0)],[(0,1,2,3)],tips,root)
        wings=[]
        for side in (-1,1):
            wing=stage.pivot("Pigeon / wing",(0,side*.043,.014),root)
            stage.mesh("Secondaries",[(.083,0,0),(.041,side*.18,.031),
                       (-.113,side*.16,.021),(-.108,0,0)],[(0,1,2,3)],back,wing)
            stage.mesh("Primaries",[(.041,side*.18,.031),(-.072,side*.32,0),
                       (-.16,side*.275,0),(-.113,side*.16,.021)],[(0,1,2,3)],tips,wing)
            wings.append((side,wing))
        for f in range(681,813,3):
            t=(f-681)/132
            root.location=(2.55+.20*i+.64*t, -3.00+.29*i+4.5*t,
                           2.44+.13*(i%3)+1.68*t+.09*sin(7*t+i))
            root.rotation_euler.z=radians(83)
            for channel in ("location","rotation_euler"):
                root.keyframe_insert(data_path=channel,frame=f)
            for side,wing in wings:
                wing.rotation_euler.x=side*(.13+.83*sin(f*.53+i))
                wing.keyframe_insert(data_path="rotation_euler",frame=f)
        for f,hidden in ((680,True),(681,False),(812,True)):
            for mesh in root.children_recursive:
                if mesh.type=="MESH":
                    mesh.hide_render=hidden
                    mesh.keyframe_insert(data_path="hide_render",frame=f)
