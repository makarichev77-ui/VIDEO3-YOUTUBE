"""Footfalls, sightlines and a push door shared by the set and the performance."""
from math import atan2, cos, pi, sin, sqrt

from mathutils import Quaternion, Vector
from ep02_performance import beat, ramp

V=Vector
Z=(0,0,1)
HINGE=V((26.986,3.523,.025))
# x, y and yaw of the body's path at successive footfalls. +Y is the exit.
MARKS=[
    (470,25.08,2.38,-.15),(685,25.08,2.38,-.15),
    (706,25.16,2.35,.67),(722,25.42,2.32,1.28),(738,25.79,2.26,1.46),
    (754,26.17,2.21,1.46),(770,26.53,2.18,1.44),(787,26.79,2.13,1.30),
    (806,26.91,2.10,1.27),(1036,26.91,2.10,1.27),
    (1049,26.98,2.14,1.94),(1061,27.15,2.39,2.57),(1074,27.32,2.68,2.65),
    (1088,27.48,3.11,2.93),(1099,27.50,3.34,3.12),(1111,27.49,3.61,3.21),
    (1122,27.47,3.84,3.20),(1134,27.47,4.07,3.13),(1147,27.54,4.23,2.68),
    (1159,27.75,4.35,2.10),(1173,28.07,4.39,1.68),(1190,28.43,4.4,1.58),
    (1204,28.56,4.4,1.58)
]


def door_angle(f):
    return 1.31*ramp(f,1091,1118)


def grip(f):
    q=Quaternion(Z,door_angle(f))
    return HINGE+q@V((.744,-.079,1.033))


def approach(f):
    if f<470:return V((-.12,6.00,.07)),-.53
    for (a,x,y,yaw),(b,xx,yy,next_yaw) in zip(MARKS,MARKS[1:]):
        if f<=b:
            t=max(0,(f-a)/(b-a))
            return V((x+(xx-x)*t,y+(yy-y)*t,0)),yaw+(next_yaw-yaw)*ramp(f,a,b)
    _,x,y,yaw=MARKS[-1]
    return V((x,y,0)),yaw


def foot_mark(f,side):
    p,yaw=approach(f)
    return p+Quaternion(Z,yaw)@V((side*.133,side*.022,.095)),yaw


def planted(f,side):
    # Between heel strikes the supporting ankle stays fixed in world coordinates.
    for a,b in ((685,806),(1036,1204)):
        if not a<=f<=b:continue
        dates=[v[0] for v in MARKS if a<=v[0]<=b]
        steps=[a,*dates[1:-1][0 if side==-1 else 1::2],b]
        for k,(lo,hi) in enumerate(zip(steps,steps[1:])):
            if lo<=f<=hi:
                start=(lo+hi)/2 if not (k==0 and side==-1) else lo
                t=ramp(f,start,hi)
                def landing(date):
                    # A foot lands ahead of the pelvis and remains there as the weight passes it.
                    lead=0 if date in (a,b) else (b-a)*.040
                    return foot_mark(min(b,date+lead),side)
                p,yaw=landing(lo);q,angle=landing(hi)
                lift=.074*sin(pi*t)
                return p.lerp(q,t)+V((0,0,lift)),yaw+(angle-yaw)*t
    return foot_mark(f,side)


def actor_location(rig,p,yaw,f):
    rig.obj.location=p
    rig.obj.rotation_euler.z=yaw
    for channel in ("location","rotation_euler"):rig.obj.keyframe_insert(data_path=channel,frame=f)


def father(rig,f):
    p,yaw=approach(f)
    actor_location(rig,p,yaw,f)
    rot=Quaternion(Z,yaw); inv=rot.inverted()
    phase=f*.112
    write=1-ramp(f,602,642)
    walk=beat(f,685,698,786,806)+beat(f,1036,1049,1183,1204)
    contact=beat(f,1073,1090,1102,1114)
    hip=V((.012*walk*sin(phase),.006*cos(f*.056),.90-.035*write+.016*walk*cos(phase*2)))
    for side in (-1,1):
        ankle,_=planted(f,side)
        local=inv@(ankle-p)
        dx=local.x-hip.x-side*.118
        dy=local.y-hip.y
        hip.z=min(hip.z,local.z+sqrt(max(.01,.818**2-dx*dx-dy*dy)))
    rig.torso(hip,.042+.295*write+.073*walk,.016*sin(f*.048),.018*sin(f*.039),f)
    listening=beat(f,990,1004,1035,1046)
    rig.head.rotation_euler=(.035+.16*write+.29*listening,-.040*sin(f*.031),.14*listening+.069*cos(f*.034))
    rig.head.keyframe_insert(data_path="rotation_euler",frame=f)
    for side in (-1,1):
        ankle,shoe_yaw=planted(f,side)
        rig.limb(side,False,inv@(ankle-p),V((side*.08,-1,0)),Quaternion(Z,shoe_yaw-yaw),f)
        rest=V((side*.287,-.109+side*.12*walk*sin(phase),.91+.013*cos(phase)))
        rest=rest.lerp(V((side*.20,-.35+side*.016*sin(f*.12),.89)),write)
        end=Quaternion((1,0,0),-.20)
        if write:
            palm_down=Quaternion((1,0,0),-1.28)
            if not hasattr(rig,"rest_hand_floor"):
                # The lowest point of each actual skinned finger defines desk contact.
                rig.rest_hand_floor={}
                for sign in (-1,1):
                    bone="hand"+str(sign)
                    wrist=rig.rest[bone][0]
                    hand_vertices=[v.co for obj in rig.obj.children if obj.type=="MESH"
                                   and any(part in obj.name for part in (" / palm"," / thumb"," / fingers"))
                                   for v in obj.data.vertices if (v.co.x>0)==(sign==1)]
                    rig.rest_hand_floor[sign]=min((palm_down@(v-wrist)).z for v in hand_vertices)
            desktop=.999 if f<470 else .799
            rest.z+=(desktop+.002-p.z-rig.rest_hand_floor[side]-rest.z)*write
            end=end.slerp(palm_down,write)
        if side==-1:
            # Wrist to palm offset is taken from the same weighted rest hand used by the rig.
            press=Quaternion((1,0,0),-1.42)
            local_palm=V((0,-.013,-.064))
            target=inv@(grip(f)-p)-press@local_palm
            rest=rest.lerp(target,contact)
            end=end.slerp(press,contact)
        if side==1:
            gesture=beat(f,997,1010,1032,1044)
            rest=rest.lerp(V((.25,-.28,1.092)),gesture)
        rig.limb(side,True,rest,V((side*.55,.60,-.42)),end,f)


def seated(rig,f):
    t=f*.05
    attends=beat(f,970,1009,1089,1136)
    nod=beat(f,1022,1031,1033,1044)
    rig.torso(V((0,.018,.528+.003*sin(t))),.13-.09*attends,.010*sin(t*.4),.02*cos(t*.23),f)
    rig.head.rotation_euler=(.20-.38*attends+.17*nod,.025*sin(t*.50),.01-.15*attends+.02*cos(t))
    rig.head.keyframe_insert(data_path="rotation_euler",frame=f)
    for side in (-1,1):
        rig.limb(side,False,V((side*.128,-.370,.095)),V((side*.05,-1,.10)),Quaternion(),f)
        rest=V((side*.17,-.347,.809+.006*sin(t+side)))
        rig.limb(side,True,rest,V((side*.60,.29,-.45)),Quaternion((1,0,0),-1.20),f)


def boys_look(rig,i,f):
    base=(-.20,.37)[i]
    target=(atan2(-.12-rig.origin.x, -(6.00-rig.origin.y)))
    turn=beat(f,310+i*9,357+i*12,475,608)
    yaw=base+(target-base)*turn
    actor_location(rig,rig.origin,yaw,f)
    # Eyes and head lead the shoulders, then settle on the man behind the glass.
    lead=beat(f,302+i*9,323+i*9,330+i*9,362+i*9)
    return turn,lead


def turning_foot(rig,i,side,f,turn):
    base=(-.20,.37)[i]
    target=atan2(-.12-rig.origin.x,-(6.-rig.origin.y))
    shift=turn
    for a,b,reverse in ((310+i*9,357+i*12,False),(475,608,True)):
        if not a<=f<=b:continue
        phase=(f-a)/(b-a)
        dates=(0,.25,.68,1) if side==1 else (0,.48,.86,1)
        for start,end in zip(dates,dates[1:]):
            if start<=phase<=end:
                lift=ramp(phase,start+.12*(end-start),end)
                shift=start+(end-start)*lift
                shift=ramp(shift,0,1)
                if reverse:shift=1-shift
                z=.041*sin(pi*lift)
                break
        break
    else:z=0
    rel=Quaternion(Z,(target-base)*(shift-turn))
    return rel@V((side*.144,side*.028,.094+z)),rel
