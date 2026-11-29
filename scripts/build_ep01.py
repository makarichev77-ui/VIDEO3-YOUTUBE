"""Build the editable Eevee scene from procedural sets and animated cameras."""

import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ep01_geometry import material
from ep01_contacts import verify_contacts
from ep01_room import storeroom
from ep01_portal import pack_portal
from ep01_yard import courtyard


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--font", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=8, choices=range(1, 129),
                        metavar="1–128")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if bpy.app.version < (4, 2, 0):
        parser.error("Blender 4.2 or later is required for Eevee Next.")
    if not args.font.is_file():
        parser.error(f"Cannot find the supplied Cyrillic typeface: {args.font}")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Эхо спальных районов / Серия 01"
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = args.samples
    scene.eevee.use_raytracing = True
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.fps_base = 1
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 12
    scene.frame_start = 1
    scene.frame_end = 1500
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.3
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("Muted autumn sky")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.155, 0.214, 0.285, 1)
    background.inputs["Strength"].default_value = 0.65
    scene.world = world

    font = bpy.data.fonts.load(str(args.font.resolve()))
    ink = material("Titles / warm white", "f8ebcd", glow=1.45)
    plate = material("Titles / charcoal", "1d2633", glow=0.65)
    ochre = material("Titles / ochre", "e9aa5b", glow=1.25)
    mint = material("Titles / mint", "a8d7bd", glow=1.25)
    first_camera = storeroom(scene, font, (ink, plate, ochre))
    courtyard(scene, font, (ink, plate, mint))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    verify_contacts(scene)
    pack_portal(scene,args.output.resolve().parent)
    bpy.ops.file.pack_all()
    scene.camera = first_camera
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))


if __name__ == "__main__":
    main()
