"""Build the editable 55-second workprint for the second episode."""

import argparse
import json
import sys
import traceback
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ep01_faces
from ep01_geometry import Set
from ep02_sets import lot
from ep02_lot_cast import cast, cameras

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "handoff/ep02_workprint.json").read_text(encoding="utf-8"))


def build(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Эхо спальных районов / Разборка на пустыре"
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = args.samples
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = args.scale
    scene.render.fps = PLAN["fps"]
    scene.frame_start = 1
    scene.frame_end = PLAN["seconds"] * PLAN["fps"]
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 12
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .16
    world = bpy.data.worlds.new("Тёмно-синее предвечернее небо")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (.085,.12,.19,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .52
    scene.world = world
    lips = json.loads(args.lipsync.read_text(encoding="utf-8")) if args.lipsync else {}

    def episode_speech(head, actor):
        actor = "sanka" if actor == "seryoga" else actor
        for frame, opened, rounded in lips.get(actor, []):
            for channel, value in (("speech_open",opened), ("speech_round",rounded)):
                head[channel] = float(value)
                head.keyframe_insert(data_path=f'["{channel}"]',frame=frame)

    # Reuse the same cast geometry while replacing the first episode's track.
    ep01_faces.animate_speech = episode_speech
    font = bpy.data.fonts.load(str(args.font.resolve()))
    stage = Set(scene, "ГСК / заброшенная стройка")
    lot(stage,font)
    cast(stage)
    cameras(stage)
    stage.finish()
    scene.camera = next(marker.camera for marker in scene.timeline_markers if marker.frame == 1)
    scene.frame_set(1)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    if args.review:
        args.review.mkdir(parents=True,exist_ok=True)
        for frame in (42,172,278,382,473,583,723,828,838,846,984,1050,1053,1071,1089,1158,1183,1210,1270,1302,1410,1610):
            scene.frame_set(frame)
            scene.render.filepath = str(args.review.resolve()/f"{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
    if args.frames:
        args.frames.mkdir(parents=True,exist_ok=True)
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 94
        scene.render.filepath = str(args.frames.resolve()/"frame_")
        scene.frame_start = args.first
        scene.frame_end = args.last
        bpy.ops.render.render(animation=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--font",type=Path,required=True)
    parser.add_argument("--lipsync",type=Path)
    parser.add_argument("--review",type=Path)
    parser.add_argument("--frames",type=Path)
    parser.add_argument("--scale",type=int,default=50)
    parser.add_argument("--samples",type=int,default=8)
    parser.add_argument("--first",type=int,default=1)
    parser.add_argument("--last",type=int,default=PLAN["seconds"]*PLAN["fps"])
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not 1 <= args.first <= args.last <= PLAN["seconds"]*PLAN["fps"]:
        parser.error("Render range falls outside episode 02.")
    status = args.output.with_suffix(".status")
    status.parent.mkdir(parents=True,exist_ok=True)
    try:
        build(args)
    except Exception:
        status.write_text(traceback.format_exc(),encoding="utf-8")
        raise
    status.write_text("OK\n",encoding="utf-8")


if __name__ == "__main__":
    main()
