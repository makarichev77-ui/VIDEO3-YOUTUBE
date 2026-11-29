"""Geometry, lighting and typography shared by the episode's two sets."""

import math

import bpy
from mathutils import Vector


def rgb(hex_color):
    channels = (int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                 for c in channels)


def material(name, hex_color, *, weather=0, metal=0, glow=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb(hex_color), 1)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    surface = nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value = mat.diffuse_color
    surface.inputs["Roughness"].default_value = 0.84 - 0.40 * metal
    surface.inputs["Metallic"].default_value = metal
    if glow:
        surface.inputs["Emission Color"].default_value = mat.diffuse_color
        surface.inputs["Emission Strength"].default_value = glow
    if weather:
        coords = nodes.new("ShaderNodeTexCoord")
        snap = nodes.new("ShaderNodeVectorMath")
        snap.operation = "SNAP"
        snap.inputs[1].default_value = (0.012,) * 3
        links.new(coords.outputs["Object"], snap.inputs[0])
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = weather
        noise.inputs["Detail"].default_value = 1
        links.new(snap.outputs[0], noise.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        for index, (threshold, brightness) in enumerate(((0.0, 0.76), (0.34, 0.89),
                                                         (0.52, 1.0), (0.68, 1.10))):
            stops = ramp.color_ramp.elements
            stop = stops[index] if index < 2 else stops.new(threshold)
            stop.position = threshold
            stop.color = (*(c * brightness for c in rgb(hex_color)), 1)
        links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], surface.inputs["Base Color"])
    return mat


def textured_material(name, image_rel_path, fallback_hex, *, scale=(1.0, 1.0, 1.0),
                      metal=0, roughness=0.84, projection="BOX"):
    """Create a material backed by a Nano Banana texture asset, with graceful hex fallback."""
    from pathlib import Path
    tex_path = Path(__file__).resolve().parents[1] / image_rel_path
    if not tex_path.is_file():
        return material(name, fallback_hex, metal=metal)
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb(fallback_hex), 1)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    surface = nodes.get("Principled BSDF")
    surface.inputs["Roughness"].default_value = roughness
    surface.inputs["Metallic"].default_value = metal

    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = scale
    links.new(coords.outputs["Generated"], mapping.inputs["Vector"])

    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(tex_path), check_existing=True)
    tex.projection = projection
    tex.interpolation = "Linear"
    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], surface.inputs["Base Color"])
    return mat


class Set:
    """Batch stationary mesh faces by material and model moving parts in local space."""

    def __init__(self, scene, name, offset=(0, 0, 0)):
        self.scene = scene
        self.collection = bpy.data.collections.new(name)
        scene.collection.children.link(self.collection)
        self.root = self.object(name)
        self.root.location = offset
        self.batches = {}

    def object(self, name, data=None, parent=None):
        obj = bpy.data.objects.new(name, data)
        self.collection.objects.link(obj)
        if parent is not None:
            obj.parent = parent
        return obj

    def pivot(self, name, at, parent=None):
        obj = self.object(name, parent=self.root if parent is None else parent)
        obj.location = at
        return obj

    def mesh(self, name, verts, faces, mat, parent=None):
        if parent is None:
            vertices, polygons = self.batches.setdefault(mat, ([], []))
            base = len(vertices)
            vertices.extend(verts)
            polygons.extend(tuple(base + vertex for vertex in face) for face in faces)
            return
        data = bpy.data.meshes.new(name)
        data.from_pydata(verts, [], faces)
        data.materials.append(mat)
        return self.object(name, data, parent)

    def finish(self):
        for mat, (verts, faces) in self.batches.items():
            self.mesh(mat.name, verts, faces, mat, self.root)
        self.batches.clear()

    def box(self, at, size, mat, *, parent=None, yaw=0, name="Block"):
        c, s = math.cos(yaw), math.sin(yaw)
        sx, sy, sz = (value / 2 for value in size)
        x, y, z = at
        vertices = [(x + dx * c - dy * s, y + dx * s + dy * c, z + dz)
                    for dz in (-sz, sz)
                    for dx, dy in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy))]
        faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                 (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        return self.mesh(name, vertices, faces, mat, parent)

    def loft(self, name, rings, mat, *, sides=8, parent=None, transform=None):
        verts = [(x + rx * math.cos(2 * math.pi * j / sides + math.pi / sides),
                  y + ry * math.sin(2 * math.pi * j / sides + math.pi / sides), z)
                 for x, y, z, rx, ry in rings for j in range(sides)]
        if transform is not None:
            verts = [transform(v) for v in verts]
        last = len(verts) - sides
        faces = [tuple(reversed(range(sides))), tuple(range(last, len(verts)))]
        for start in range(0, last, sides):
            for j in range(sides):
                a, b = start + j, start + (j + 1) % sides
                faces.append((a, b, b + sides, a + sides))
        return self.mesh(name, verts, faces, mat, parent)

    def oval(self, at, radius, mat, *, sides=8, parent=None, name="Faceted solid"):
        x, y, z = at
        rx, ry, rz = radius
        return self.loft(name, [(x, y, z + h * rz, rx * w, ry * w)
                               for h, w in ((-1, 0.24), (-0.55, 0.83), (0, 1),
                                            (0.55, 0.83), (1, 0.24))],
                         mat, sides=sides, parent=parent)

    def tube(self, a, b, radius, mat, *, end_radius=None, sides=8, parent=None,
             name="Tube"):
        a, b = Vector(a), Vector(b)
        delta = b - a
        rotation = delta.to_track_quat("Z", "Y")
        tip = radius if end_radius is None else end_radius
        return self.loft(name, [(0, 0, 0, radius, radius),
                                (0, 0, delta.length, tip, tip)],
                         mat, sides=sides, parent=parent,
                         transform=lambda p: tuple(a + rotation @ Vector(p)))

    def light(self, name, kind, at, aim, color, energy, size):
        data = bpy.data.lights.new(name, kind)
        data.energy = energy
        data.color = rgb(color)
        if kind == "AREA":
            data.shape = "DISK"
            data.size = size
        elif kind == "SUN":
            data.angle = size
        else:
            data.shadow_soft_size = size
        obj = self.object(name, data, self.root)
        obj.location = at
        obj.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()

    def camera(self, name, lens, poses):
        data = bpy.data.cameras.new(name)
        data.sensor_fit = "VERTICAL"
        data.sensor_height = 36
        data.lens = lens
        data.clip_end = 140
        cam = self.object(name, data, self.root)
        previous = None
        for frame, at, target in poses:
            cam.location = at
            rotation = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y")
            cam.rotation_euler = rotation.to_euler("XYZ", previous) if previous is not None else rotation.to_euler()
            previous = cam.rotation_euler.copy()
            for property_name in ("location", "rotation_euler"):
                cam.keyframe_insert(data_path=property_name, frame=frame)
        if name.startswith("01 /"):
            for frame in range(1,76,3):
                # Keep the impact on the cassette, settle before the first cut.
                decay = (1-min(1,(frame-1)/65))**2
                cam.delta_rotation_euler = (decay*.0027*math.sin(frame*.45),
                                            decay*.0031*math.sin(frame*.37),
                                            decay*.0016*math.sin(frame*.52))
                cam.keyframe_insert(data_path="delta_rotation_euler",frame=frame)
        self.scene.timeline_markers.new(name, frame=poses[0][0]).camera = cam
        return cam

    def text(self, name, body, font, mat, at, width, *, size=0.18, depth=0.003,
             parent=None, wall=False):
        data = bpy.data.curves.new(name, "FONT")
        data.body = body
        data.font = font
        data.align_x = "CENTER"
        data.align_y = "CENTER"
        data.size = size
        data.extrude = depth
        data.bevel_depth = depth / 4
        data.resolution_u = 3
        data.materials.append(mat)
        obj = self.object(name, data, self.root if parent is None else parent)
        obj.location = at
        if wall:
            obj.rotation_euler.x = math.pi / 2
        # Text dimensions are resolved after dependency evaluation.
        bpy.context.view_layer.update()
        if obj.dimensions.x > width:
            obj.scale *= width / obj.dimensions.x
        return obj

    def title(self, camera, lines, font, ink, plate, accent, show, hide):
        screen_scale = 0.20
        rig = self.pivot("Extruded title / " + " ".join(lines),
                         (0, 0, -3 * screen_scale), camera)
        pitch = 3 * camera.data.sensor_height / camera.data.lens
        width, height = pitch * 0.48, pitch * 0.102
        self.box((0.011 * pitch, -0.008 * pitch, -0.033), (width, height, 0.04),
                 accent, parent=rig, name="Colored bevel backing")
        self.box((0, 0, 0), (width, height, 0.034), plate, parent=rig,
                 name="Title face")
        self.box((-width / 2 + 0.014 * pitch, 0, 0.021),
                 (0.006 * pitch, height * 0.67, 0.006), accent, parent=rig,
                 name="Title rule")
        for index, body in enumerate(lines):
            self.text(body, body, font, accent if index == 0 else ink,
                      (0.012 * pitch, (0.024 - index * 0.049) * pitch, 0.023),
                      width * 0.88, size=pitch * (0.024 if index == 0 else 0.035),
                      depth=0.003, parent=rig)
        rig.scale = (screen_scale,) * 3
        for frame, y in ((show - 12, -0.57), (show, -0.345),
                         (hide, -0.345), (hide + 12, -0.57)):
            rig.location.y = y * pitch * screen_scale
            rig.keyframe_insert(data_path="location", frame=frame)
        for obj in rig.children:
            for frame, hidden in ((show - 13, True), (show - 12, False), (hide + 12, True)):
                obj.hide_render = hidden
                obj.keyframe_insert(data_path="hide_render", frame=frame)
