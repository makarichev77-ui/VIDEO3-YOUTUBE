"""Render the photographic cliffhanger plate with a glass jar and a courtyard backplate."""
from math import cos, pi, sin
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
FRAME = ROOT / "assets/previews/before_28,3s.png"
OUTPUT = ROOT / "assets/nanobanana/ep01/inserts/insert_04_pickles_render.jpg"


def surface(name, color, roughness, *, metal=0, transmission=0, ior=1.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get("Principled BSDF")
    for node, value in (("Base Color",(*color,1)),("Roughness",roughness),
                        ("Metallic",metal),("Transmission Weight",transmission),("IOR",ior)):
        bsdf.inputs[node].default_value=value
    return mat


def lathe(name, profile, mat, count=128, grain=0):
    vertices=[]
    for j,(r,z) in enumerate(profile):
        for k in range(count):
            a=2*pi*k/count
            radius=max(.0001,r*(1+grain*sin(k*2.39+j*4.23)*cos(k*1.73-j*1.25)))
            vertices.append((radius*cos(a),radius*sin(a),z))
    faces=[tuple(reversed(range(count)))]
    for j in range(len(profile)-1):
        for k in range(count):
            a=j*count+k
            b=j*count+(k+1)%count
            faces.append((a,b,b+count,a+count))
    faces.append(tuple(range(len(vertices)-count,len(vertices))))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth=len(face.vertices)==4
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def box(name, at, dimensions, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    item=bpy.context.object
    item.name=name
    item.dimensions=dimensions
    item.data.materials.append(mat)
    return item


def light(name, at, energy, color, size, height):
    data=bpy.data.lights.new(name,"AREA")
    data.shape="RECTANGLE"
    data.size,data.size_y=size,height
    data.color=color
    data.energy=energy
    obj=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.location=at
    obj.rotation_euler=(Vector((0,0,.73))-obj.location).to_track_quat("-Z","Y").to_euler()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.samples=40
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=14
    scene.cycles.transmission_bounces=12
    scene.cycles.glossy_bounces=6
    scene.render.resolution_x=900
    scene.render.resolution_y=1600
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG"
    scene.render.image_settings.quality=94
    scene.render.filepath=str(OUTPUT.with_stem(OUTPUT.stem + ".new"))
    scene.view_settings.look="AgX - Medium High Contrast"
    world=bpy.data.worlds.new("Dusk")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs[0].default_value=(.28,.38,.53,1)
    world.node_tree.nodes["Background"].inputs[1].default_value=.27
    scene.world=world

    glass=surface("Moulded emerald soda glass",(.91,.99,.92),.055,transmission=1,ior=1.48)
    brine=surface("Dill brine",(.86,.93,.69),.065,transmission=1,ior=1.33)
    lid=surface("Lacquered stamped brass lid",(.56,.37,.12),.24,metal=.72)
    table=surface("Painted dark windowsill",(.057,.044,.031),.41)
    wall=surface("Dark window mullion",(.027,.021,.017),.46)
    lathe("Jar walls",[(.01,.055),(.355,.055),(.392,.075),(.407,.13),(.409,1.13),
                        (.405,1.18),(.386,1.23),(.303,1.37),(.272,1.398),(.270,1.48),
                        (.253,1.482),(.250,1.411),(.283,1.372),(.368,1.225),(.391,1.173),
                        (.391,.146),(.371,.111),(.340,.102),(.01,.102)],glass)
    lathe("Brine and meniscus",[(.001,.107),(.340,.107),(.380,.15),(.386,1.115),
                                  (.387,1.125),(.374,1.114),(.001,1.111)],brine)
    lathe("Crimped metal cover",[(.272,1.423),(.280,1.428),(.282,1.450),(.282,1.498),
                                 (.270,1.518),(.252,1.525),(.01,1.527)],lid,160,.009)
    for z in (.078,.127,1.402):
        r=.405 if z<1 else .273
        lathe("Pressed glass seam",[(r-.003,z-.008),(r+.001,z-.003),
                                     (r+.002,z+.004),(r-.002,z+.009)],glass)
    pickle=surface("Pickle skin",(.088,.154,.025),.34)
    nodes=pickle.node_tree.nodes
    link=pickle.node_tree.links.new
    noise=nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=38
    noise.inputs["Detail"].default_value=4
    ramp=nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.19
    ramp.color_ramp.elements[0].color=(.020,.037,.007,1)
    ramp.color_ramp.elements[1].position=.84
    ramp.color_ramp.elements[1].color=(.25,.32,.062,1)
    link(noise.outputs["Fac"],ramp.inputs[0])
    bsdf=nodes.get("Principled BSDF")
    link(ramp.outputs[0],bsdf.inputs["Base Color"])
    bump=nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.32
    bump.inputs["Distance"].default_value=.028
    link(noise.outputs["Fac"],bump.inputs["Height"])
    link(bump.outputs[0],bsdf.inputs["Normal"])
    rng=Random(80199)
    for n in range(9):
        a=n*2*pi/8
        r=.259 if n<8 else .032
        length=rng.uniform(.64,.90)
        width=rng.uniform(.086,.102)
        cuts=[(.13,0),(.64,.025),(.91,.09),(1,.22),(.99,.41),(.95,.57),
              (.91,.71),(.84,.86),(.65,.95),(.15,1)]
        p=lathe("Pickled cucumber",[(w*width,t*length) for w,t in cuts],pickle,40,.066)
        p.location=(r*cos(a),r*sin(a),rng.uniform(.16,.22))
        p.rotation_euler=(rng.uniform(-.11,.11),rng.uniform(-.10,.10),a)
    pepper=surface("Pepper and mustard seeds",(.22,.122,.036),.48)
    garlic=surface("Garlic clove",(.61,.49,.31),.36)
    for n in range(11):
        a=rng.random()*2*pi
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=rng.uniform(.010,.022),
                 location=(.357*cos(a),.357*sin(a),rng.uniform(.145,.25)))
        bpy.context.object.data.materials.append(pepper)
    for a in (4.5,5.8):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=14,radius=.057,
                                           location=(.28*cos(a),.28*sin(a),.169))
        obj=bpy.context.object
        obj.scale=(.93,.66,1.27)
        obj.rotation_euler.y=.43
        obj.data.materials.append(garlic)
    box("Wooden window ledge",(0,-1.55,.012),(4.8,6.42,.084),table)
    box("Window frame",(-.97,1.2,1.25),(.094,.13,3.36),wall)
    light("Cool exterior reflection",(-2.8,1.0,2.45),480,(.58,.73,1),1.8,3.2)
    light("Warm kitchen reflection",(1.7,-1.9,1.95),100,(1,.68,.39),.68,3.2)
    light("Soft face light",(-1.7,-2.0,2.30),84,(.86,.9,1),1.8,1.4)

    bpy.ops.object.camera_add(location=(.12,-4.2,1.21))
    cam=bpy.context.object
    aim=Vector((0,0,.87))
    cam.rotation_euler=(aim-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO"
    cam.data.ortho_scale=3.0
    cam.data.sensor_fit="VERTICAL"
    scene.camera=cam
    backdrop=bpy.data.materials.new("Defocused 1999 courtyard")
    backdrop.use_nodes=True
    nodes=backdrop.node_tree.nodes
    links=backdrop.node_tree.links
    emit=nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value=.53
    texture=nodes.new("ShaderNodeTexImage")
    texture.image=bpy.data.images.load(str(FRAME))
    texture.image.scale(64,114)
    texture.interpolation="Cubic"
    uv=nodes.new("ShaderNodeTexCoord")
    links.new(uv.outputs["UV"],texture.inputs["Vector"])
    links.new(texture.outputs["Color"],emit.inputs["Color"])
    links.new(emit.outputs[0],nodes["Material Output"].inputs["Surface"])
    look=(aim-cam.location).normalized()
    bpy.ops.mesh.primitive_plane_add(size=2,location=cam.location+look*8)
    card=bpy.context.object
    card.rotation_euler=cam.rotation_euler
    card.scale=(.85,1.57,1)
    card.data.materials.append(backdrop)
    card.visible_shadow=False
    card.visible_diffuse=False
    bpy.ops.render.render(write_still=True)
    Path(scene.render.filepath).replace(OUTPUT)


if __name__ == "__main__":
    main()
