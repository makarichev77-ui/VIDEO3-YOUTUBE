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
        wind=beat(f,1150,1192,1228,1285)
        brace=beat(f,1200,1232,1258,1303)
        dy+=.43*seated-.11*brace
        z-=.75*seated+.09*brace
        lean-=1.65*seated
        lean+=.74*wind+.50*brace
        roll+=.09*seated
    if i==3:
        help=beat(f,1098,1170,1260,1320)
        dy-=.46*ramp(f,1090,1166)
        dx-=.53*ramp(f,1090,1166)
        lean+=.60*help
        z-=.33*help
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
        a,b=((1091,1127) if side==1 else (1126,1166))
        step=ramp(f,a,b)
        p+=V((-.53*step,-.46*step,.08*sin(pi*step)))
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
    frames=sorted({1,1650,*range(1,1651,10),*range(1034,1082,2),*range(1150,1315,4)})
    for f in frames:
        for i,actor in enumerate(cast):
            hip,lean,roll,twist=blocking(i,f)
            actor.torso(hip,lean,roll,twist,f)
            for side in (-1,1):
                actor.limb(side,False,feet(i,side,f),V((side*.12,-1,.02)),Quaternion(),f)
            p=f*.032+i
            actor.head.rotation_euler=(.050*sin(p*.73)+(.14*beat(f,1125,1175,1240,1315) if i==3 else 0),
                .035*sin(p*.56),.13*sin(p*.48))
            actor.head.keyframe_insert(data_path="rotation_euler",frame=f)
        v,k=cast[2:4]
        vs=v.origin+v.yaw@v.joint(-1,True)
        ks=k.origin+k.yaw@k.joint(1,True)
        center=(vs+ks)*.5+V((.015,-.09,-.09))
        grip=beat(f,1149,1186,1296,1320)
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
                    offset+=V((side*.26,-.12,.25))*falling
                if i==4:
                    guard=beat(f,998,1034,1059,1091)
                    hit=beat(f,1035,1043,1044,1050) if side==1 else beat(f,1047,1053,1054,1063)
                    offset+=V((-side*.09,-.13,.37))*guard
                    offset+=V((0,-.37,.11))*hit
                pole=actor.chest@V((side*.60,.80,-.23))
                target=actor.joint(side,True)+actor.chest@offset
                end=None
                if (i,side) in ((2,-1),(3,1)) and grip>0:
                    local=actor.yaw.inverted()@(center-actor.origin)
                    direction=(local-actor.joint(side,True)).normalized()
                    target=target.lerp(local-direction*.077,grip)
                    end=actor.chest.slerp(DOWN.rotation_difference(direction),grip)
                actor.limb(side,True,target,pole,end,f)
