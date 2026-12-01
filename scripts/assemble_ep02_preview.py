"""Assemble and verify the full episode 02 workprint."""

import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path
from PIL import Image, ImageOps
from ep01_motion_cards import composite_opening
from ep01_timeline import OPENING_FRAMES, OPENING_FADE
from apply_photo_inserts import photo_frame

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=ROOT/"out/ep02_lot")
    parser.add_argument("--output", type=Path, default=ROOT/"out/episode_02_workprint.mp4")
    args = parser.parse_args()
    work = args.work.resolve()
    output = args.output.resolve()
    assemble(work, output, work/"frames", work/"guide_mix.wav")


def assemble(work, output, frames, audio, release=False):
    plan = json.loads((ROOT/"handoff/ep02_workprint.json").read_text(encoding="utf-8"))
    fps, seconds = plan["fps"], plan["seconds"]
    count = fps*seconds
    missing = [frame for frame in range(1,count+1)
               if not (frames/f"frame_{frame:04}.jpg").is_file()]
    if missing:
        raise FileNotFoundError(f"Missing {len(missing)} rendered frames, starting at {missing[0]}.")
    output.parent.mkdir(parents=True,exist_ok=True)
    draft = output.with_name(output.stem+".encoding.mp4")
    intro = work/"opening"
    intro.mkdir(exist_ok=True)
    with Image.open(ROOT/"assets/nanobanana/ep01/intro_cold_open.png") as original:
        plate=ImageOps.fit(original.convert("RGBA"),(1080,1920))
    for frame in range(OPENING_FRAMES):
        overlay=photo_frame(plate,"intro",frame,0,OPENING_FRAMES-1)
        composite_opening(overlay,frame,"02",plan["title"])
        opacity=min(1.,(OPENING_FRAMES-1-frame)/OPENING_FADE)
        overlay.putalpha(round(255*opacity))
        overlay.save(intro/f"title_{frame:04d}.png",compress_level=1)
    quality = ["-crf","18","-maxrate","12M","-bufsize","12M"] if release else ["-crf","17"]
    subprocess.run(["ffmpeg","-v","error","-nostdin","-y",
                    "-framerate",str(fps),"-start_number","1","-i",str(frames/"frame_%04d.jpg"),
                    "-i",str(audio),
                    "-framerate",str(fps),"-i","opening/title_%04d.png",
                    "-filter_complex","[0:v]scale=1080:1920:flags=lanczos,setsar=1[v];[v][2:v]overlay=eof_action=pass,ass=guide.ass[final]",
                    "-map","[final]","-map","1:a:0","-t",str(seconds),
                    "-c:v","libx264","-preset","fast",*quality,"-pix_fmt","yuv420p",
                    "-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709",
                    "-af","loudnorm=I=-16:TP=-1.4:LRA=10","-ar","48000","-ac","2",
                    "-c:a","aac","-b:a","192k","-movflags","+faststart",str(draft)],
                   cwd=work,check=True)
    result = subprocess.run(["ffprobe","-v","error","-show_streams","-show_format",
                             "-of","json",str(draft)],check=True,capture_output=True,text=True)
    report = json.loads(result.stdout)
    video,audio = report["streams"]
    if (video["codec_name"],video["width"],video["height"],int(video["nb_frames"]),
            Fraction(video["avg_frame_rate"])) != ("h264",1080,1920,count,Fraction(fps)):
        raise ValueError(f"Unexpected video parameters: {video}")
    if audio["codec_name"] != "aac" or audio["channels"] != 2:
        raise ValueError(f"Unexpected audio parameters: {audio}")
    for stream in (video,audio):
        if abs(Fraction(stream["duration"])-seconds) > Fraction(1,fps):
            raise ValueError(f"Unexpected duration for {stream['codec_type']}: {stream['duration']}")
    draft.replace(output)
    print(f"Verified: {seconds} s, {count} frames, {fps} fps, 1080x1920, stereo AAC.")


if __name__ == "__main__":
    main()
