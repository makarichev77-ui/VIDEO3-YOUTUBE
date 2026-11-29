"""Perforated shell and two open hubs, modelled around the pencil axis."""
from math import atan2, cos, sin, pi

from ep01_geometry import material, textured_material


def perforated(stage, rig, center, hx, hy, radius, height, mat):
    angles = {i*pi/16 for i in range(32)}
    angles.update(atan2(y,x) % (2*pi) for x in (-hx,hx) for y in (-hy,hy))
    angles = sorted(angles)
    n = len(angles)
    verts = []
    for z in (-height,height):
        for inside in (False,True):
            for a in angles:
                r = radius if inside else min(hx/max(abs(cos(a)),1e-8),hy/max(abs(sin(a)),1e-8))
                verts.append((center+r*cos(a),r*sin(a),z))
    faces = []
    for i in range(n):
        j=(i+1)%n
        faces.extend(((i,j,2*n+j,2*n+i),(n+j,n+i,3*n+i,3*n+j),
                      (2*n+i,2*n+j,3*n+j,3*n+i),(j,i,n+i,n+j)))
    stage.mesh("Moulded cassette shell",verts,faces,mat,rig)


def cassette(stage,font,ink,ivory,aluminum):
    axis=(0.18,0.06,1.56)
    tape=stage.pivot("Side A / rotating cassette",axis)
    red=material("Cassette / vermilion", "ce5338")
    for x in (0,-0.16):
        perforated(stage,tape,x,0.08,0.097,0.032,0.012,ink)
        # Open reel with a scalloped inner edge.
        n=36
        loops=[]
        for radius,z in ((0.032,0.013),(0.021,0.013),(0.021,-0.012),(0.032,-0.012)):
            for i in range(n):
                a=2*pi*i/n
                r=radius+(0.003 if radius<0.03 and i%6 in (1,2,3) else 0)
                loops.append((x+r*cos(a),r*sin(a),z))
        faces=[(k*n+i,k*n+(i+1)%n,((k+1)%4)*n+(i+1)%n,((k+1)%4)*n+i)
               for k in range(4) for i in range(n)]
        stage.mesh("Ivory reel",loops,faces,ivory,tape)
    label_mat = textured_material(
        "Cassette / Nano Banana label",
        "assets/nanobanana/ep01/cassette_label.png",
        "e2dcc5",
        roughness=0.78,
        projection="FLAT",
    )
    for y in (-0.064,0.065):
        stage.box((-0.08,y,0.013),(0.298,0.041,0.002),label_mat,parent=tape)
    stage.box((-0.08,0.048,0.015),(0.297,0.008,0.002),red,parent=tape)
    stage.text("Handwritten mix","НЕ ВКЛЮЧАТЬ, БАТЯ УБЬЁТ",font,ink,(-0.08,0.069,0.015),0.27,
               size=0.016,depth=0.00025,parent=tape)
    stage.text("Handwritten mix bottom","НЕ ВКЛЮЧАТЬ, БАТЯ УБЬЁТ",font,ink,(-0.08,-0.064,0.015),0.27,
               size=0.016,depth=0.00025,parent=tape)
    stage.box((-0.08,0,0.013),(0.075,0.029,0.002),aluminum,parent=tape)
    for frame in list(range(1,402,20))+[423,450]:
        angle=2*pi*(frame-1)/80 if frame<=401 else 10*pi
        tape.rotation_euler.z=angle
        tape.keyframe_insert(data_path="rotation_euler",frame=frame)
    lacquer=material("Pencil / saffron","eab136")
    stage.tube((0.18,0.06,1.353),(0.18,0.06,1.62),0.0175,lacquer,sides=6)
    stage.tube((0.18,0.06,1.62),(0.18,0.06,1.654),0.0175,ivory,end_radius=0.003,sides=6)
    stage.tube((0.18,0.06,1.651),(0.18,0.06,1.66),0.004,ink,end_radius=0.0008,sides=6)
