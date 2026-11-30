"""First snow in the golden hour. All positions are in courtyard metres."""
from math import cos, pi, sin, tau
from random import Random

import bpy
from mathutils import Vector
from ep01_geometry import material, rgb
from ep01_city import AERIAL_START, SKY_REACH
from ep01_timeline import FRAME_COUNT


def sky(stage):
    # Dome coordinates and light direction share the same sun vector.
    direction=Vector((1,.16,.36)).normalized()
    mat=bpy.data.materials.new("November / sunset sky")
    mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    geom=nodes.new("ShaderNodeNewGeometry")
    subtract=nodes.new("ShaderNodeVectorMath")
    subtract.operation="SUBTRACT"
    subtract.inputs[1].default_value=stage.root.location
    links.new(geom.outputs["Position"],subtract.inputs[0])
    norm=nodes.new("ShaderNodeVectorMath")
    norm.operation="NORMALIZE"
    links.new(subtract.outputs[0],norm.inputs[0])
    height=nodes.new("ShaderNodeSeparateXYZ")
    links.new(norm.outputs[0],height.inputs[0])
    def ramp(source, stops):
        node=nodes.new("ShaderNodeValToRGB")
        elements=node.color_ramp.elements
        elements.remove(elements[1])
        for i,(p,col) in enumerate(stops):
            e=elements[0] if i==0 else elements.new(p)
            e.position=p
            e.color=(*col,1)
        links.new(source,node.inputs[0])
        return node.outputs[0]
    atmosphere=ramp(height.outputs["Z"],[(0,rgb("f19d72")),(.23,rgb("e3a090")),
                                          (.53,rgb("8c90b0")),(1,rgb("4d6e95"))])
    stretch=nodes.new("ShaderNodeVectorMath")
    stretch.operation="MULTIPLY"
    stretch.inputs[1].default_value=(2.4,3.1,16.0)
    links.new(norm.outputs[0],stretch.inputs[0])
    cloud=nodes.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value=1.7
    cloud.inputs["Detail"].default_value=3.0
    links.new(stretch.outputs[0],cloud.inputs["Vector"])
    veil=ramp(cloud.outputs["Fac"],[(.47,(0,0,0)),(.67,(.54,.54,.54))])
    sky_color=nodes.new("ShaderNodeMixRGB")
    links.new(veil,sky_color.inputs[0])
    links.new(atmosphere,sky_color.inputs[1])
    sky_color.inputs[2].default_value=(*rgb("b59cb0"),1)
    dot=nodes.new("ShaderNodeVectorMath")
    dot.operation="DOT_PRODUCT"
    links.new(norm.outputs[0],dot.inputs[0])
    dot.inputs[1].default_value=direction
    sunshine=ramp(dot.outputs["Value"],[(.962,(0,0,0)),(.998,(.70,.30,.07)),
                       (.99968,(.93,.48,.12)),(.99971,(3.6,2.1,.71))])
    mix=nodes.new("ShaderNodeMixRGB")
    mix.blend_type="ADD"
    mix.inputs[0].default_value=1
    links.new(sky_color.outputs[0],mix.inputs[1])
    links.new(sunshine,mix.inputs[2])
    emit=nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value=1.29
    links.new(mix.outputs[0],emit.inputs[0])
    links.new(emit.outputs[0],nodes.get("Material Output").inputs["Surface"])
    verts=[]
    for h in (-.12,0,.20,.4,.65,.92,1.18,1.45,pi/2):
        for i in range(48):
            a=tau*i/48
            verts.append((83*cos(h)*cos(a),83*cos(h)*sin(a),83*sin(h)))
    faces=[(j*48+i,(j+1)*48+i,(j+1)*48+(i+1)%48,j*48+(i+1)%48)
           for j in range(8) for i in range(48)]
    dome=stage.mesh("Winter sky",verts,faces,mat,stage.root)
    dome.visible_shadow=False
    for frame, scale in ((1,1),(AERIAL_START-1,1),(AERIAL_START,SKY_REACH/83)):
        dome.scale=(scale,)*3
        dome.keyframe_insert(data_path="scale",frame=frame)


def flurries(stage):
    rng=Random(1199)
    flake=material("Snow / backlit crystals","d5e4f2",glow=.46)
    for layer in range(6):
        verts,faces=[],[]
        # Each level repeats the upwind level. A reset exchanges identical flakes.
        for i in range(66):
            x,y,z=rng.uniform(-5,2.68),rng.uniform(-8.5,4.1),rng.uniform(0,2)
            radius=rng.uniform(.003,.012)
            for level in range(-1,7):
                cx,cy,cz=x-.47*level,y-.12*level,z+2*level
                n=len(verts)
                verts.extend(((cx-radius,cy,cz),(cx,cy-radius*.7,cz+radius),
                              (cx+radius,cy,cz),(cx,cy+radius*.7,cz-radius)))
                faces.extend(((n,n+1,n+2),(n,n+2,n+3)))
        snow=stage.mesh("Windblown flakes",verts,faces,flake,stage.root)
        snow.visible_shadow=False
        length=92+layer*8
        start=420-layer*14
        for frame in range(start,FRAME_COUNT+1+length,length):
            for f,t in ((frame,0),(frame+length-1,1)):
                snow.location=(.47*t,.12*t,-2*t)
                snow.keyframe_insert(data_path="location",frame=f)


def snow_cover(stage):
    rng=Random(77)
    frost=material("Verges / thawing snow","cbd3d3",weather=9)
    for side in (-1,1):
        for j in range(62):
            x=side*rng.uniform(2.91,5.1)
            y=rng.uniform(-8.55,2.78)
            stage.oval((x,y,.033),(rng.uniform(.14,.73),rng.uniform(.15,.56),
                       rng.uniform(.012,.032)),frost,sides=9)
    for bay in range(5):
        y=-10.3+2.85*bay
        # Use the roof's pitched local plane so paint and snow meet the sheet.
        panel=[o for o in stage.collection.objects if o.name.startswith("Sheet roof / fall")
               and abs(o.location.y-y)<.01][0]
        stage.box((0,.01,.066),(5.23,2.73,.02),frost,parent=panel)
    for dx in (-.85,-.60,.65,.92):
        stage.oval((dx,4.01,2.749),(.14,.34,.015),frost,sides=9)
