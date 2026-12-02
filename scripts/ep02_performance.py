"""Body acting for the lot. Targets and poles live in each actor's rig space."""
from math import sin, pi
from mathutils import Quaternion, Vector
from ep02_rig import Performer

V = Vector
DOWN = V((0, 0, -1))


def ramp(f, a, b):
    t = min(1., max(0., (f-a)/(b-a)))
    return t*t*(3-2*t)


def beat(f, a, b, c, d):
    return ramp(f,a,b)*(1-ramp(f,c,d))


def blocking(i,f):
    phase=f*.035+i*1.83
    dx=.022*sin(phase*.50)
    dy=.009*sin(phase*.71)
    z=.898+.009*sin(phase*.9)
    lean=.033+.024*sin(phase*.7)
    roll=.035*sin(phase*.51)
    twist=.09*sin(phase*.44)
    if i==2:
        fall=ramp(f,1050,1069)
        rise=ramp(f,1192,1299)
        seated=fall*(1-rise)
        wind=beat(f,1104,1152,1216,1287)
        brace=beat(f,1200,1232,1258,1303)
        dy+=.43*seated-.11*brace
        z-=.75*seated+.09*brace
        z+=.115*wind
        lean-=1.65*seated
        lean+=.99*wind+.50*brace
        roll+=.09*seated
    if i==3:
        dx-=.72*ramp(f,953,1018)
        dy+=.12*ramp(f,953,1018)
    if i==4:
        lunge=beat(f,998,1046,1054,1104)
        dy-=.50*lunge
        z-=.06*lunge
        lean+=.22*lunge
        twist+=.32*beat(f,1036,1044,1046,1053)-.28*beat(f,1047,1052,1054,1064)
    return V((dx,dy,z)),lean,roll,twist


def feet(i,side,f):
    p=V((side*.154,side*.040,.094))
    if i==2:
        down=beat(f,1053,1077,1180,1244)
        p.y-= (.30 if side==-1 else .46)*down
        p.x+=side*.055*down
        p.z+=.08*sin(pi*ramp(f,1052,1077))
        p.y-=.088*beat(f,1185,1220,1650,1660)
    if i==3:
        # Clear the landing before the fall. Step into the space behind Vovan
        # only after he has rolled upright; each shoe travels on its own arc.
        for start,end,delta in ((952,1019,(-.72,.12)),(1109,1171,(.74,-.08)),
                                (1215,1298,(-.12,-.48))):
            half=(end-start)/2
            start+=0 if side==-1 else half
            step=ramp(f,start,start+half)
            p+=V((delta[0]*step,delta[1]*step,.083*sin(pi*step)))
        p.x+=side*.102*ramp(f,1110,1170)
    if i==4:
        a,b=((995,1020) if side==1 else (1018,1044))
        c,d=((1062,1082) if side==-1 else (1083,1106))
        advance=ramp(f,a,b)
        retreat=ramp(f,c,d)
        p.y-=.42*(advance-retreat)
        p.z+=.067*(sin(pi*advance)+sin(pi*retreat))
    return p


def perform(stage,people):
    cast=[Performer(stage,*p,hat=i>=3) for i,p in enumerate(people)]
    frames=sorted({1,1650,*range(1,1651,10),*range(820,863,2),*range(1034,1082,2),*range(1150,1315,4)})
    from ep01_geometry import material
    husk=stage.oval((0,0,0),(.008,.015,.006),material("Split seed","705944"),sides=6,
                    parent=stage.root,name="Sunflower shell")
    for f in frames:
        for i,actor in enumerate(cast):
            hip,lean,roll,twist=blocking(i,f)
            if i==3:
                v=cast[2]
                support=beat(f,1110,1174,1305,1348)
                shoulders=(v.joint(-1,True)+v.joint(1,True))*.5
                follow=actor.yaw.inverted()@(v.origin+v.yaw@shoulders-actor.origin)
                hip=hip.lerp(follow+V((-.08,.76,-.34)),support)
                # After letting go he remains on the spot, beside his friend.
                settle=ramp(f,1305,1348)
                hip.x+=.42*settle
                hip.y-=.54*settle
                lean+=.40*support
            actor.torso(hip,lean,roll,twist,f)
            for side in (-1,1):
                knee=V((side*.12,-1,.02))
                if i==3:knee.x+=side*1.35*beat(f,1110,1164,1297,1332)
                actor.limb(side,False,feet(i,side,f),knee,Quaternion(),f)
            p=f*.032+i
            actor.head.rotation_euler=(.050*sin(p*.73)+(.14*beat(f,1125,1175,1240,1315) if i==3 else 0),
                .035*sin(p*.56),.13*sin(p*.48))
            if i==0:
                # The admission lands with his gaze on the ground. He looks
                # back to his father as the second thought arrives.
                shame=beat(f,1357,1390,1453,1493)
                pride=beat(f,1491,1525,1603,1630)
                actor.head.rotation_euler.x+=.165*shame-.048*pride
                actor.head.rotation_euler.z-=.105*shame
            if i==3:
                support=beat(f,1110,1172,1300,1340)
                actor.head.rotation_euler.x-=.20*support
                actor.head.rotation_euler.y-=.14*support
            if i==2:
                recoil=beat(f,1049,1054,1057,1068)
                actor.head.rotation_euler.x-=.29*recoil
                actor.head.rotation_euler.z+=.24*recoil
            if i==5:
                actor.head.rotation_euler.x+=.15*beat(f,812,831,848,866)
            if i==6:
                spit=beat(f,830,838,841,854)
                actor.head.rotation_euler.z-=.46*spit
                actor.head.rotation_euler.x+=.12*spit
            if i in (5,6):
                eating=beat(f,822,829,848,858) if i==5 else beat(f,829,837,841,847)
                actor.head["speech_open"]=eating*(.22+.12*sin(f*1.1))
                actor.head.keyframe_insert(data_path='["speech_open"]',frame=f)
            actor.head.keyframe_insert(data_path="rotation_euler",frame=f)
        if 826<=f<=865:
            extra=cast[6]
            t=max(0,(f-840)/30)
            lip=extra.origin+extra.yaw@(extra.spine+extra.chest@V((.045,-.18,.52)))
            husk.location=lip+extra.yaw@V((-.48*t,-.85*t,.18*t-4.9*t*t))
            husk.scale=(1,1,1) if 840<=f<=856 else (0,0,0)
            husk.keyframe_insert(data_path="location",frame=f)
            husk.keyframe_insert(data_path="scale",frame=f)
        v,k=cast[2:4]
        grip=beat(f,1142,1176,1298,1324)
        for i,actor in enumerate(cast):
            for side in (-1,1):
                p=f*.037+i*1.62+side
                lift=.5+.5*sin(p*.58)
                offset=V((side*(.06+.023*sin(p*.71)),-.090-.058*lift,-.47+.045*lift))
                speak={0:(170,230,298,321),1:(325,353,424,449),2:(530,561,664,692),3:(688,713,765,781)}.get(i)
                if speak and side==(1 if i%2==0 else -1):
                    gest=beat(f,*speak)
                    offset+=V((side*.07,-.19,.25))*gest
                if i==2:
                    falling=beat(f,1047,1065,1140,1198)
                    offset+=V((side*.20,-.10,.17))*falling
                    balance=beat(f,1140,1174,1288,1320)
                    offset+=V((side*.13,-.14,.20))*balance
                if i==4:
                    guard=beat(f,998,1034,1059,1091)
                    hit=0 if side==1 else beat(f,1047,1053,1054,1063)
                    offset+=V((-side*.09,-.13,.37))*guard
                    offset+=V((0,-.37,.11))*hit
                pole=actor.chest@V((side*.60,.80,-.23))
                target=actor.joint(side,True)+actor.chest@offset
                end=None
                if i==3 and grip>0:
                    # Each palm cups the corresponding upper arm from behind.
                    shoulder=v.joint(side,True)+v.chest@V((side*.044,.021,-.078))
                    local=k.yaw.inverted()@(v.origin+v.yaw@shoulder-k.origin)
                    contact=beat(f,1141+(side+1)*3,1172+(side+1)*3,1298,1324)
                    hand_dir=V((side*.05,-.90,.43)).normalized()
                    target=target.lerp(local-hand_dir*.078,contact)
                    end=actor.chest.slerp(DOWN.rotation_difference(hand_dir),contact)
                    pole=pole.lerp(V((side*.9,.16,-.6)),contact)
                if i==4 and side==-1:
                    # Screen-space overlap at the cut sells the impact; the hand
                    # passes on the camera side of the face.
                    strike=beat(f,1042,1050,1052,1061)
                    mark=v.spine+v.chest@V((.125,-.27,.55))
                    near=actor.yaw.inverted()@(v.origin+v.yaw@mark-actor.origin)
                    target=target.lerp(near,strike)
                    target+=actor.yaw.inverted()@V((-.145*ramp(f,1045,1049),-.12-.065*beat(f,1039,1043,1046,1049),0))*beat(f,1040,1045,1058,1062)
                    direction=(near-actor.joint(side,True)).normalized()
                    end=actor.chest.slerp(DOWN.rotation_difference(direction),strike) if strike else None
                if i==5 and side==1:
                    packet=V((.15,-.21,1.15))
                    target=target.lerp(packet,beat(f,771,796,976,992))
                if i==5 and side==-1:
                    snack=beat(f,805,825,845,869)+beat(f,941,957,973,994)
                    mouth=actor.spine+actor.chest@V((-.045,-.166,.52))
                    up=V((.12,-.38,.92)).normalized()
                    target=target.lerp(mouth-up*.10,snack)
                    pole=pole.lerp(V((side*.38,-.72,-.91)),snack)
                    end=actor.chest.slerp(DOWN.rotation_difference(up),snack) if snack else None
                actor.limb(side,True,target,pole,end,f)
