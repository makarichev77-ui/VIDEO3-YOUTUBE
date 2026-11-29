"""Street furniture, sagging cable spans and the parked five-door hatchback."""
from math import sin, pi
from mathutils import Vector
from ep01_geometry import material


def hatchback(stage,font):
    car=stage.pivot("ВАЗ-2109",(-1.79,-3.49,0))
    car.rotation_euler.z=-0.11
    paint=material("Samara / cherry enamel","953b39",metal=0.33)
    trim=material("Samara / graphite rubber","282c32")
    glass=material("Samara / evening glazing","435c70",metal=0.48)
    wheel=material("Samara / stamped steel","938f81",metal=0.48)
    plate=material("Samara / plate","dfd7b9")
    lamps=material("Samara / dipped lamps","ffd89a",glow=2)
    levels=[(0.35,0.73,-1.90,1.91),(0.66,0.79,-1.90,1.96),
            (0.82,0.77,-1.72,1.88),(0.87,0.74,-0.87,1.82),
            (1.36,0.62,-0.29,1.34),(1.39,0.59,-0.25,1.27)]
    vertices=[(sx*w,y,z) for z,w,front,back in levels for sx,y in
              ((-1,front),(1,front),(1,back),(-1,back))]
    for i in range(len(levels)-1):
        for j in range(4):
            k=(j+1)%4
            stage.mesh("Bodywork", [vertices[n] for n in (4*i+j,4*i+k,4*i+4+k,4*i+4+j)],
                       [(0,1,2,3)],glass if i==3 else paint,car)
    stage.mesh("Roof",vertices[-4:],[(0,1,2,3)],paint,car)
    for side in (-1,1):
        for y in (-1.17,1.13):
            stage.tube((side*0.68,y,0.31),(side*0.812,y,0.31),0.31,trim,sides=16,parent=car)
            stage.tube((side*0.814,y,0.31),(side*0.823,y,0.31),0.178,wheel,sides=12,parent=car)
            stage.tube((side*0.823,y,0.31),(side*0.835,y,0.31),0.075,trim,parent=car)
        for y,yt in ((-0.87,-0.29),(0.34,0.36),(1.24,1.17),(1.82,1.34)):
            stage.tube((side*0.74,y,0.87),(side*0.623,yt,1.36),0.031,paint,parent=car)
        stage.box((side*0.78,0.26,0.70),(0.028,2.95,0.042),trim,parent=car)
        for y in (0.21,1.05):
            stage.box((side*0.766,y,0.804),(0.029,0.14,0.037),trim,parent=car)
        stage.box((side*0.795,-0.55,0.95),(0.16,0.13,0.092),trim,parent=car)
        stage.box((side*0.52,-1.908,0.638),(0.36,0.024,0.142),lamps,parent=car)
    stage.box((0,-1.916,0.448),(1.55,0.104,0.135),trim,parent=car)
    stage.box((0,-1.909,0.636),(0.62,0.026,0.112),trim,parent=car)
    stage.box((0,-1.974,0.461),(0.46,0.022,0.105),plate,parent=car)
    stage.text("Registration","К 219 МА 77",font,trim,(0,-1.99,0.461),0.41,
               size=0.066,depth=0.0006,parent=car,wall=True)


def utility_details(stage,font,iron,paper,rust,bulb):
    spans=[((-2.35,-1.4,3.74),(2.54,2.47,3.74)),((2.54,2.47,3.74),(4.0,4.56,5.13)),
           ((-2.35,-1.4,3.74),(-5.4,4.56,5.6))]
    for a,b in spans:
        previous=Vector(a)
        for i in range(1,13):
            t=i/12
            p=Vector(a).lerp(Vector(b),t)
            p.z-=0.42*sin(pi*t)
            stage.tube(previous,p,0.011,iron,sides=5)
            previous=p
    for x,y in ((-2.35,-1.4),(2.54,2.47)):
        stage.light("Sodium pool","POINT",(x+0.49,y,3.85),(x,y,0),"ffab61",155,0.19)
        stage.box((x,y-0.06,1.53),(0.15,0.012,0.23),paper)
        stage.text("Flyer","КЛЮЧИ",font,iron,(x,y-0.068,1.55),0.13,size=0.032,depth=0.0003,wall=True)
    for x,y in ((1.57,-3.6),(2.10,-6.22),(-1.27,1.41)):
        for i in range(7):
            end=(x+0.09+0.08*sin(i*4),y+0.13, -0.014)
            stage.tube((x,y,-0.014),end,0.008,iron,sides=4)
            x,y,_=end
