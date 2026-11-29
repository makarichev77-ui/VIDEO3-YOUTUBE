"""Original two-colour garage piece painted on the end wall, in local wall coordinates."""
from math import cos, sin, tau
from random import Random

from ep01_geometry import material


def garage_piece(stage):
    navy=material("Paint / Prussian blue","283747",weather=45)
    aqua=material("Paint / faded mint","79bfaf",weather=38)
    pink=material("Paint / vermilion","e57e63",weather=32)
    bone=material("Paint / chalk","f1ddb5")
    # Looking south, screen-right follows negative world X.
    def polygon(points,mat,depth):
        stage.mesh("Garage paint",[(5.02-u,2.555+depth,z) for u,z in points],
                   [tuple(range(len(points)))],mat)
    def mark(points,width,mat,depth):
        for (u,v),(x,z) in zip(points,points[1:]):
            a,b=x-u,z-v
            length=(a*a+b*b)**.5
            du,dv=-b*width/(2*length),a*width/(2*length)
            polygon([(u+du,v+dv),(u-du,v-dv),(x-du,z-dv),(x+du,z+dv)],mat,depth)
        for u,v in points:
            polygon([(u+width*.50*cos(k*tau/8),v+width*.50*sin(k*tau/8))
                     for k in range(8)],mat,depth+.00005)
    letters=[
       [(-.95,1.24),(-.79,1.50),(-.46,1.54),(-.35,1.36),(-.48,.99),(-.71,.86),(-.92,.93)],
       [(-.66,1.21),(-.40,1.23)],
       [(-.21,1.49),(.15,.89)], [(-.29,.93),(.25,1.53)],
       [(.35,1.04),(.45,1.42),(.69,1.57),(.92,1.44),(.81,1.04),(.56,.90),(.35,1.04)]]
    polygon([(-1.20,.78),(-.77,1.68),(-.46,1.49),(.21,1.76),
             (.31,1.54),(1.18,1.66),(.99,1.07),(1.21,1.15),(.87,.74),(-.46,.77)],navy,.001)
    for points in letters:
        mark([(u+.045,v-.04) for u,v in points],.143,pink,.003)
        mark(points,.116,aqua,.005)
    mark([(-1.06,.69),(-.23,.77),(.70,.71),(1.09,.89)],.025,bone,.008)
    rng=Random(99)
    for i in range(21):
        u=rng.uniform(-1.2,1.12)
        z=rng.choice((.73,1.57))+rng.uniform(-.15,.14)
        r=rng.uniform(.005,.017)
        polygon([(u-r,z),(u,z+r),(u+r,z),(u,z-r)],pink,.006)
    for u,z,h in ((-.71,.88,.15),(.14,.90,.12),(.54,.89,.21)):
        mark([(u,z),(u-.005,z-h)],.013,aqua,.007)
