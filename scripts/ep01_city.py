"""Background panel-house districts with distance-based atmospheric perspective."""
from random import Random

from ep01_geometry import Set, material, rgb

AERIAL_START = 1371
SKY_REACH = 445


def hazed(name, hex_color, *, glow=0):
    mat=material("City / "+name,hex_color,glow=glow)
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    camera=nodes.new("ShaderNodeCameraData")
    mist=nodes.new("ShaderNodeMapRange")
    mist.interpolation_type="SMOOTHERSTEP"
    mist.inputs["From Min"].default_value=26
    mist.inputs["From Max"].default_value=216
    mist.inputs["To Min"].default_value=.06
    mist.inputs["To Max"].default_value=.97
    links.new(camera.outputs["View Distance"],mist.inputs["Value"])
    air=nodes.new("ShaderNodeEmission")
    air.inputs["Color"].default_value=(*rgb("d1aea5"),1)
    air.inputs["Strength"].default_value=1.18
    mix=nodes.new("ShaderNodeMixShader")
    links.new(mist.outputs["Result"],mix.inputs[0])
    links.new(nodes.get("Principled BSDF").outputs[0],mix.inputs[1])
    links.new(air.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],nodes.get("Material Output").inputs["Surface"])
    return mat


def apartment_block(stage, x, y, width, length, floors, palette, rng):
    sections, caps, trim, dark, lit = palette
    level=2.62
    top=floors*level
    front=y-length/2
    west=x-width/2
    stage.box((x,y,top/2),(width,length,top),rng.choice(sections))
    stage.box((x,y,top+.13),(width+.24,length+.18,.26),caps)
    for side in (-1,1):
        stage.box((x,y+side*(length*.5-.08),top+.31),(width,.15,.25),trim)
    offsets=(.26*width,-.18*width) if width>15 else (.04*width,)
    for dx in offsets:
        stage.box((x+dx,y+.5,top+.70),(2.2,2.56,1.40),trim)
        stage.box((x+dx,y+.5,top+1.42),(2.34,2.70,.14),caps)
    if y<75:
        stage.tube((x+width*.29,y+.5,top),(x+width*.29,y+.5,top+1.75),.032,caps,sides=6)
        stage.tube((x+width*.29-.32,y+.5,top+1.45),(x+width*.29+.32,y+.5,top+1.45),.018,caps,sides=6)
    count=max(3,round(width/2.44))
    for f in range(floors):
        z=.93+f*level
        if y<118:
            stage.box((x,front-.019,z-.84),(width,.029,.045),trim)
            for column in range(count):
                wx=x+width*((column+.5)/count-.5)
                pane=rng.choice(lit) if rng.random()<.28 else dark
                stage.box((wx,front-.062,z),(1.06,.057,.96),pane)
                if f>0 and y<74 and column in (1,count-2):
                    stage.box((wx,front-.53,z-.49),(1.44,.95,.10),trim)
                    stage.box((wx,front-.955,z-.22),(1.45,.09,.55),sections[0])
            for side_x,sign in ((west,-1),(x+width/2,1)):
                for sy in (-.29,.29):
                    stage.box((side_x+sign*.033,y+sy*length,z),(.062,.96,.96),
                              rng.choice(lit) if rng.random()<.22 else dark)
        elif f%2==1:
            stage.box((x,front-.018,z),(width*.85,.031,.31),dark)


def skyline(scene, offset):
    rng=Random(897)
    stage=Set(scene,"1999 / City districts fading into haze",offset=offset)
    palette=(
        tuple(hazed(name,color) for name,color in (("beige panels","9a8d83"),
              ("warm precast","91847b"),("slate panels","7b8087"),
              ("sand brick","a39580"),("pink plaster","958184"))),
        hazed("flat roofs","515b64"),
        hazed("panel joints","a39b93"),
        hazed("dark glazing","535b68"),
        (hazed("warm lit panes","c59a72",glow=.55),hazed("cool lit panes","adb6bb",glow=.08)),
    )
    earth=hazed("thawing outer ground","77776d")
    tarmac=hazed("cross streets","6a6d71")
    stage.box((-70,104,-.17),(580,630,.22),earth)
    rows=((27,-77,43,20),(48,-108,53,24),(73,-137,72,23),(99,-156,60,27),
          (130,-175,74,29),(173,-211,80,32),(224,-235,115,35),(282,-270,116,43))
    for i,(y,left,right,stride) in enumerate(rows):
        stage.box(((left+right)/2,y-9.0,-.062),(right-left+26,6.20,.019),tarmac)
        for j,x in enumerate(range(left,right,stride)):
            if (i,j) in ((0,1),(1,4),(2,2),(4,5),(5,0),(6,3)):
                continue
            width=rng.uniform(stride*.49,stride*.76)
            length=rng.uniform(6.7,10.8)
            heights=(4,5,5,6) if i==0 else (5,5,6,7,8,9)
            floors=rng.choice(heights)
            if i>=2 and (i+2*j)%7==0:
                floors+=3
                width*=.72
            apartment_block(stage,x+rng.uniform(-2.2,2.2),y+rng.uniform(-1.9,1.9),
                            width,length,floors,palette,rng)
    stage.finish()
    for obj in tuple(stage.collection.objects):
        if obj.type!="MESH":
            continue
        for f,hidden in ((1,True),(AERIAL_START-1,True),(AERIAL_START,False)):
            obj.hide_render=hidden
            obj.keyframe_insert(data_path="hide_render",frame=f)
