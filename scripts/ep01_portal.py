"""Pack the incoming shot into the free hub for the continuous camera pass."""
from math import sin, cos, tau
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy


def pack_portal(scene, folder):
    scene.frame_set(451)
    arrival=next(m.camera for m in scene.timeline_markers if m.frame==451)
    scene.camera=arrival
    # Match Blender's linear working space. Apply the show grade only on output.
    with TemporaryDirectory(dir=folder) as temp:
        path=Path(temp)/"courtyard.exr"
        scene.render.image_settings.file_format="OPEN_EXR"
        scene.render.image_settings.color_depth="16"
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        image=bpy.data.images.load(str(path))
        image.name="Courtyard arrival / linear plate"
        image.pack()
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    scene.render.filepath="//"
    mat=bpy.data.materials.new("Reel / view into 1999")
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    texture=nodes.new("ShaderNodeTexImage")
    texture.image=image
    coords=nodes.new("ShaderNodeTexCoord")
    mat.node_tree.links.new(coords.outputs["Window"],texture.inputs["Vector"])
    emit=nodes.new("ShaderNodeEmission")
    mat.node_tree.links.new(texture.outputs["Color"],emit.inputs["Color"])
    mat.node_tree.links.new(emit.outputs[0],nodes.get("Material Output").inputs["Surface"])
    # Window coordinates preserve the exact incoming framing as the opening grows.
    # The disc travels just ahead of the lens once it has crossed the shell.
    mesh=bpy.data.meshes.new("Circular aperture")
    mesh.from_pydata([(0.030*cos(tau*i/48),0.030*sin(tau*i/48),0)
                      for i in range(48)],[],[tuple(range(48))])
    obj=bpy.data.objects.new("Portal gate",mesh)
    scene.collection.objects.link(obj)
    for frame in range(423,451):
        scene.frame_set(frame)
        cam=scene.camera
        obj.location=(0.02,0.06,min(1.545,cam.location.z-0.004))
        obj.keyframe_insert(data_path="location",frame=frame)
    mesh.materials.append(mat)
    for f,hidden in ((422,True),(423,False),(451,True)):
        obj.hide_render=hidden
        obj.keyframe_insert(data_path="hide_render",frame=f)
