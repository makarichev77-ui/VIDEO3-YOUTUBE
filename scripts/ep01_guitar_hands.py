"""Guitarist's hands in instrument space: X crosses the strings and Z follows the neck."""
from math import cos, pi, radians, sin

from mathutils import Vector

from ep01_geometry import material


def finger(stage, name, points, skin, parent, radius):
    for i,(a,b) in enumerate(zip(points,points[1:])):
        r = radius*(1-.12*i)
        stage.tube(a,b,r,skin,end_radius=r*.85,sides=8,parent=parent,name=name)
        stage.oval(b,(r*.85,)*3,skin,sides=8,parent=parent,name=name+" joint")


def picking_hand(stage, wrist, skin):
    # Metacarpals fan from the cuff. The index curls under the thumb to hold the pick.
    stage.loft("Picking palm",[(0,0,0,.030,.020),(.010,.001,.023,.040,.023),
               (.028,.003,.052,.044,.022),(.041,.004,.066,.034,.019)],
               skin,sides=10,parent=wrist)
    for i in range(4):
        x=.060-i*.018
        z=.061+(2-i)*.004
        finger(stage,"Picking finger",[(x,.004,z),(x+.019,.009,z+.022),
               (x+.032,.026,z+.017-i*.003),(x+.031,.031,z+.005-i*.003)],
               skin,wrist,.010-i*.0006)
    finger(stage,"Picking thumb",[(.041,.007,.041),(.066,.015,.047),
           (.080,.028,.065),(.085,.032,.076)],skin,wrist,.014)
    pick = stage.pivot("Plectrum",(.088,.032,.073),wrist)
    shell = material("Guitar / tortoiseshell pick","d59652",metal=.12)
    stage.mesh("Plectrum tip",[(0,-.002,-.009),(-.012,.001,.004),(-.002,.003,.013),
               (.020,.015,.002)],[(0,1,2,3)],shell,pick)


def fretting_hand(stage, wrist, skin):
    # Crook the fingertips back over the treble edge. The opposing thumb
    # stays against the rear of the neck, leaving the palm clear of the wood.
    stage.loft("Fretting palm",[(0,0,0,.030,.023),(.009,-.010,.029,.034,.029),
               (.003,-.018,.055,.030,.033),(-.007,-.021,.073,.024,.031)],
               skin,sides=10,parent=wrist)
    finger(stage,"Fretting thumb",[(-.004,.006,.029),(-.020,.047,.046),
           (-.051,.058,.065),(-.081,.034,.086)],skin,wrist,.013)
    joints=[]
    for i,(length,tip_x) in enumerate(((.113,-.084),(.078,-.091),(.074,-.067),(.029,-.046))):
        start=Vector((-.014,-.022,.076-i*.017))
        joint=stage.pivot("Fretting knuckle",start,wrist)
        points=[start,Vector((-.023,-.050,length+.001)),
                Vector((tip_x+.017,-.066,length+.008)),
                Vector((tip_x,-.052 if i<3 else -.064,length))]
        finger(stage,"Fretting finger",[tuple(p-start) for p in points],skin,joint,.0105-i*.0005)
        joints.append(joint)
    return joints


def animate_player(instrument, right, left):
    basis = instrument.matrix_basis.copy()
    neck_angle = instrument.rotation_euler.y
    grip = Vector((.071,-.042,.354))
    for f in range(451,1502,2):
        phase=(f-1051)*2*pi/24
        # Make the downstroke broader and the return stroke a little lighter.
        sweep=sin(phase)+.14*sin(2*phase-.36)
        wrist=Vector((-.094+.055*sweep,-.1345-.001*abs(sin(phase)),-.028+.008*cos(phase)))
        right(f, basis@wrist, .003*sin(phase), wrist_angle=neck_angle+radians(-5+9*sweep))
        cycle=((f-1051)%192)/96
        slide=min(1,max(0,(cycle-.83)/.15)) if cycle<1 else 1-min(1,max(0,(cycle-1.83)/.15))
        slide=slide*slide*(3-2*slide)
        release=4*slide*(1-slide)
        left(f,basis@(grip+Vector((0,-.003*release,.055*slide))),
             .002*sin(phase/2),release,wrist_angle=neck_angle)
