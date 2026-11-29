"""Check the animated arm surfaces against the hard props before rendering."""
from itertools import combinations

import bpy
from mathutils.bvhtree import BVHTree


def surface(objects):
    vertices, faces = [], []
    for obj in objects:
        if obj.type != "MESH":
            continue
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(offset+i for i in poly.vertices) for poly in obj.data.polygons)
    return BVHTree.FromPolygons(vertices, faces)


def arm_meshes(actor, side):
    meshes = []
    for link in ("humerus", "forearm", "wrist target"):
        pivot = bpy.data.objects[f"{actor} {side} {link}"]
        meshes.extend(obj for obj in pivot.children_recursive if obj.type == "MESH")
    return meshes


def verify_contacts(scene):
    frame = scene.frame_current
    scene.frame_set(1051)
    radio = surface(bpy.data.collections["Tape recorder"].objects)
    table = surface(o for o in bpy.data.collections["2026 / Кладовка"].objects
                    if o.name.startswith(("Room / bench plywood", "Room / cut plywood edges")))
    guitar = surface(o for o in bpy.data.objects["Acoustic guitar"].children
                     if not o.name.startswith("String"))
    tape = bpy.data.objects["Side A / rotating cassette"]
    for first, last, cast in ((1,450,("Димон","Серёга")), (1051,1500,("Молодой Вован",))):
        arms = {f"{actor} {side}": arm_meshes(actor, side)
                for actor in cast for side in ("left","right")}
        for index in range(first,last+1):
            scene.frame_set(index)
            hands = {name: surface(meshes) for name, meshes in arms.items()}
            props = {"guitar": guitar} if first==1051 else {
                "table": table, "tape recorder": radio, "cassette": surface(tape.children)}
            pairs = [(a, b, sa, sb) for a, sa in hands.items() for b, sb in props.items()]
            pairs.extend((a,b,hands[a],hands[b]) for a,b in combinations(hands,2))
            for a,b,sa,sb in pairs:
                if sa.overlap(sb):
                    raise ValueError(f"Frame {index}: {a} intersects {b}.")
    scene.frame_set(frame)
