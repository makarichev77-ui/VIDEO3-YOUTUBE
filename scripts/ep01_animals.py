"""Courtyard animals. Each beat has a distinct silhouette and a screen direction."""
from math import cos, hypot, pi, radians, sin, sqrt

from ep01_geometry import material
from ep01_timeline import FRAME_COUNT
from ep01_animal_timing import DOG_TROT_END, DOG_TROT_START, trot_phase, wing_angle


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


# Horizontal sections run from the upper leg down through the sole.
DOG_SECTIONS = ((.088,.055),(.065,.048),(.048,.038),(.033,.027),(.062,.037),(.054,.031))


def section_points(section):
    rx, ry = section
    outline = [(-.72,-1),(-1,0),(-.72,1),(.72,1),(1,0),(.72,-1)]
    return [(rx*x,ry*y) for x,y in outline]


def dog_ground(x):
    return -.020 + .078*min(1,max(0,(.87-x)/.16))


def dog_joints(hip, foot_x, foot_z):
    # Solve the planar elbow or stifle from the planted ankle. The front and
    # hind knees fold in opposite directions, as in a real trotting dog.
    dx, dz = foot_x-hip, foot_z-.35
    dist = max(.001,hypot(dx,dz))
    bend = sqrt(max(0,.176**2-(dist/2)**2)) * (1 if hip<0 else -1)
    knee_x = hip + dx/2 - dz*bend/dist
    knee_z = .35 + dz/2 + dx*bend/dist
    return ((hip,.321),((hip+knee_x)/2,(.321+knee_z)/2),(knee_x,knee_z),
            (foot_x,foot_z+.023),(foot_x+.022,foot_z-.009),(foot_x+.024,foot_z-.043))


def dog_skin(stage, body, fur, socks):
    # Omit four patches of the rib cage and continue their actual boundary
    # vertices down each leg. The shoulder and hip seams cannot separate.
    verts, faces, legs, sock_faces = [], [], [], []
    ribs = [(-.37,.056,.079),(-.298,.116,.133),(-.142,.139,.150),
            (.123,.130,.137),(.298,.126,.154),(.359,.080,.103)]
    sides = 12
    for x,width,height in ribs:
        for k in range(sides):
            a = 2*pi*k/sides
            verts.append((x,width*sin(a),.38-height*cos(a)))
    faces.append(tuple(reversed(range(sides))))
    for row in range(len(ribs)-1):
        for k in range(sides):
            if row in (1,3) and k in (1,2,9,10):
                continue
            a,b = row*sides+k,row*sides+(k+1)%sides
            faces.append((a,b,b+sides,a+sides))
    faces.append(tuple(range((len(ribs)-1)*sides,len(ribs)*sides)))
    for row in (1,3):
        hip = (ribs[row][0]+ribs[row+1][0])/2
        for side,first in ((1,1),(-1,9)):
            rim = [row*sides+k for k in range(first,first+3)]
            rim += [(row+1)*sides+k for k in range(first+2,first-1,-1)]
            rings = []
            for j,((cx,cz),section) in enumerate(zip(dog_joints(hip,hip,.043), DOG_SECTIONS)):
                start = len(verts)
                verts.extend((cx+dx,side*.095+dy,cz) for dx,dy in section_points(section))
                ring = list(range(start,start+6))
                for k in range(6):
                    n=(k+1)%6
                    if j>=4:
                        sock_faces.append(len(faces))
                    faces.append((rim[k],rim[n],ring[n],ring[k]))
                rings.append(ring)
                rim = ring
            sock_faces.append(len(faces))
            faces.append(tuple(rim))
            legs.append((hip,side,rings))
    skin=stage.mesh("Dog / continuous coat and paws",verts,faces,fur,body)
    skin.data.materials.append(socks)
    for index in sock_faces:
        skin.data.polygons[index].material_index=1
    return skin,legs


def yard_dog(stage):
    tan=material("Dog / cinnamon","bc8250")
    saddle=material("Dog / charcoal saddle","524338")
    cream=material("Dog / ruff","e1c7a4")
    nose=material("Dog / nose","251e20")
    root=stage.pivot("Дворовый пёс",(-.5,-1.38,.06))
    body=stage.pivot("Trot suspension",(0,0,0),root)
    skin, legs = dog_skin(stage, body, tan, cream)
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
    yaw = radians(164)
    root.rotation_euler.z = yaw
    skin.shape_key_add(name="Standing")
    keys = skin.data.shape_keys
    keys.use_relative = False
    keys.eval_time = 0
    keys.keyframe_insert(data_path="eval_time", frame=DOG_TROT_START-1)
    for frame in range(DOG_TROT_START,DOG_TROT_END+1,2):
        t = (frame-DOG_TROT_START)/(DOG_TROT_END-DOG_TROT_START)
        phase = trot_phase(frame)
        stride = min(1, t*14, (1-t)*14)
        x = 2.47-2.31*t
        ground = dog_ground(x)
        root.location = (x, .20+.59*t, ground)
        root.keyframe_insert(data_path="location",frame=frame)
        bob = stride*.006*(1-cos(2*phase))
        body.location.z = bob
        body.keyframe_insert(data_path="location",frame=frame)
        head.rotation_euler.y = stride*.065*sin(2*phase)
        head.keyframe_insert(data_path="rotation_euler",frame=frame)
        tail.rotation_euler.z = .30*sin(phase)
        tail.keyframe_insert(data_path="rotation_euler",frame=frame)
        pose = skin.shape_key_add(name=f"Trot {frame}", from_mix=False)
        pose.interpolation = 'KEY_LINEAR'
        for hip, side, rings in legs:
            diagonal = side if hip>0 else -side
            ankle_x = hip + stride*.118*diagonal*cos(phase)
            world_x = x + ankle_x*cos(yaw) - side*.095*sin(yaw)
            ankle_z = .043 + dog_ground(world_x)-ground-bob + stride*.075*max(0,diagonal*sin(phase))
            for ids, (cx,cz), section in zip(rings, dog_joints(hip,ankle_x,ankle_z), DOG_SECTIONS):
                for index,(dx,dy) in zip(ids, section_points(section)):
                    pose.data[index].co = (cx+dx, side*.095+dy, cz)
        keys.eval_time = pose.frame
        keys.keyframe_insert(data_path="eval_time",frame=frame)

    for frame in range(725,FRAME_COUNT+1,12):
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
    for f in range(985,FRAME_COUNT+9,9):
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
                wing.rotation_euler.x=side*wing_angle(f,i)
                wing.keyframe_insert(data_path="rotation_euler",frame=f)
        for f,hidden in ((680,True),(681,False),(812,True)):
            for mesh in root.children_recursive:
                if mesh.type=="MESH":
                    mesh.hide_render=hidden
                    mesh.keyframe_insert(data_path="hide_render",frame=f)
