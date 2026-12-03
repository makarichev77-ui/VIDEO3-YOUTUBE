"""Hand-knit costume details for the winter episode, fitted in the rig's local space."""
from math import cos, sin, tau

import bpy
from ep01_geometry import material


def spun_wool(mat):
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    surface=nodes.get("Principled BSDF")
    surface.inputs["Sheen Weight"].default_value=.28
    surface.inputs["Roughness"].default_value=.94
    coord=nodes.new("ShaderNodeTexCoord")
    noise=nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=180
    noise.inputs["Detail"].default_value=2
    links.new(coord.outputs["Object"],noise.inputs["Vector"])
    bump=nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.19
    bump.inputs["Distance"].default_value=.003
    links.new(noise.outputs["Fac"],bump.inputs["Height"])
    links.new(bump.outputs["Normal"],surface.inputs["Normal"])


def winter_costume(s, actor, index):
    name=actor.name
    skull=next(o for o in actor.head.children if o.name.endswith(" skull"))
    torso=actor.head.parent
    trim=bpy.data.materials[name+" / trim"]
    jacket=bpy.data.materials[name+" / jacket"]
    spun_wool(jacket)
    spun_wool(trim)
    if index in (1,3,5):
        cap=next(o for o in skull.children if o.name.startswith("Beanie"))
        for poly in cap.data.polygons:
            poly.use_smooth=True
        band=material(name+" / шерстяной отворот",("444260" if index==1 else "a24b52" if index==3 else "545849"))
        spun_wool(band)
        s.loft("Отворот шапки",[(0,.001,.044,.175,.162),(0,.001,.053,.18,.166),
                                (0,.002,.095,.18,.167),(0,.002,.103,.175,.164)],band,sides=52,parent=skull)
        for k in range(52):
            a=tau*k/52
            s.tube((.179*cos(a),.002+.166*sin(a),.054),
                   (.180*cos(a+.024),.002+.167*sin(a+.024),.095),.0023,trim,sides=5,parent=skull)
    if index==3:
        yarn=material("Натька / пряжа и помпон","b95955")
        braid=material("Натька / косы","573b30")
        spun_wool(yarn)
        s.oval((.018,.015,.218),(.053,.051,.056),yarn,parent=skull,sides=16)
        for side in (-1,1):
            for j in range(4):
                s.oval((side*(.139+.006*sin(j*2.7)),.049+.008*j,-.036-.034*j),
                       (.021-.0017*j,.027-.002*j,.03),braid,parent=skull,sides=9)
            s.oval((side*.14,.072,-.152),(.018,.021,.009),yarn,parent=skull)
    if index in (0,1,2,3):
        tape=material(name+" / тесьма","705447" if index in (0,3) else "414c50")
        for a,b in zip(((0,-.116,1.442),(0,-.152,1.398),(0,-.170,1.346)),
                       ((0,-.152,1.398),(0,-.170,1.346),(0,-.155,1.25))):
            s.tube(a,b,.006,tape,parent=torso)
        s.oval((.006,-.156,1.397),(.010,.005,.017),trim,sides=8,parent=torso)
    if index==0:
        # Distinguish Sanka's hoodie from Vovan's zipped tracksuit.
        s.loft("Капюшон за воротом",[(0,.062,1.37,.158,.13),(0,.085,1.43,.166,.143),
                                   (0,.079,1.49,.148,.118),(0,.060,1.512,.106,.086)],
               jacket,sides=20,parent=torso)
        for side in (-1,1):
            path=[(side*.056,-.118,1.453),(side*.059,-.157,1.407),
                  (side*.064,-.174,1.351),(side*.071,-.172,1.299)]
            for a,b in zip(path,path[1:]):
                s.tube(a,b,.005,trim,parent=torso)
