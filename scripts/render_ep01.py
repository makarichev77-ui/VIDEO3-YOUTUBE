"""Build and render episode 01, or join its validated CI renders."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FPS = 30
FRAME_COUNT = 1500
OUTPUT = ROOT / "out" / "episode_01_video.mp4"
PARTS = tuple((str(i+1), i*150+1, (i+1)*150) for i in range(10))


def run(*args, **options):
    return subprocess.run([os.fspath(arg) if isinstance(arg, Path) else str(arg)
                           for arg in args], check=True, **options)


def validate(ffprobe, output, count):
    result = run(ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json",
                 output, capture_output=True, text=True, encoding="utf-8")
    report = json.loads(result.stdout)
    streams = report.get("streams", [])
    if len(streams) != 1:
        raise ValueError(f"Expected exactly one video stream in {output}. Found {len(streams)}.")
    stream = streams[0]
    expected = {"codec_type": "video", "codec_name": "h264",
                "width": 1080, "height": 1920, "pix_fmt": "yuv420p", "nb_frames": str(count)}
    for field, required in expected.items():
        if stream.get(field) != required:
            raise ValueError(f"{output}: {field} is {stream.get(field)!r}, expected {required!r}.")
    if Fraction(stream["avg_frame_rate"]) != FPS:
        raise ValueError(f"{output}: expected {FPS} fps, got {stream['avg_frame_rate']}.")
    duration = Fraction(stream["duration"])
    if abs(duration - Fraction(count, FPS)) > Fraction(1, 10000):
        raise ValueError(f"{output}: duration is {float(duration)} seconds for {count} frames.")
    if "mp4" not in report["format"]["format_name"].split(","):
        raise ValueError(f"{output}: expected an MP4 container.")
    print(f"Verified {count} frames at {FPS} fps, 1080x1920, silent H.264, "
          f"{float(duration):.3f} s, {output.stat().st_size:,} bytes.", flush=True)


def font_path(requested):
    if requested is not None:
        if not requested.is_file():
            raise FileNotFoundError(f"Cyrillic font does not exist: {requested}")
        return requested.resolve()
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for candidate in (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
                      Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"),
                      windows / "arialbd.ttf",
                      Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("Pass --font with a local Cyrillic TTF or OTF.")


def render(args, work, output):
    font = font_path(args.font)
    blend = work / "episode_01.blend"
    run(args.blender, "-b", "--factory-startup", "--python-exit-code", "1",
        "--python", ROOT / "scripts" / "build_ep01.py", "--",
        "--output", blend, "--font", font, "--samples", args.samples)
    run(args.blender, "-b", blend, "-o", work / "frame_####", "-F", "PNG",
        "-s", args.first, "-e", args.last, "-a")
    for frame in range(args.first, args.last + 1):
        png = work / f"frame_{frame:04d}.png"
        if not png.is_file() or not png.stat().st_size:
            raise ValueError(f"Missing rendered frame: {png.name}")

    run(args.ffmpeg, "-hide_banner", "-loglevel", "warning", "-nostdin", "-y",
        "-framerate", FPS, "-start_number", args.first, "-i", work / "frame_%04d.png",
        "-frames:v", args.last - args.first + 1, "-map", "0:v:0", "-an",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "17",
        "-maxrate", "12M", "-bufsize", "4M", "-movflags", "+faststart", output)


def join_parts(args, work, output):
    entries = []
    for part, first, last in PARTS:
        source = (args.parts / f"ep01-{part}" / f"{part}.mp4").resolve()
        validate(args.ffprobe, source, last - first + 1)
        quoted = source.as_posix().replace("'", r"'\''")
        entries.append(f"file '{quoted}'\n")
    listing = work / "parts.ffconcat"
    listing.write_text("ffconcat version 1.0\n" + "".join(entries), encoding="utf-8")
    run(args.ffmpeg, "-hide_banner", "-loglevel", "warning", "-nostdin", "-y",
        "-f", "concat", "-safe", "0", "-i", listing, "-map", "0:v:0", "-an",
        "-c:v", "copy", "-movflags", "+faststart", output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    parser.add_argument("--font", type=Path)
    parser.add_argument("--samples", type=int, default=8, choices=range(1, 129),
                        metavar="1–128")
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=FRAME_COUNT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--parts", type=Path, help="Join the downloaded CI artifacts.")
    parser.add_argument("--audio", type=Path, default=ROOT / "audio" / "episode_01_mix.wav",
                        help="Path to audio file to mux into final video. Set 'none' for silent.")
    args = parser.parse_args()
    if not 1 <= args.first <= args.last <= FRAME_COUNT:
        parser.error("Frame range must be contained in 1–1500.")
    if args.parts and (args.first != 1 or args.last != FRAME_COUNT):
        parser.error("Joining parts always produces the complete episode.")
    if args.output.suffix.lower() != ".mp4":
        parser.error("Output must have the .mp4 extension.")

    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".ep01-", dir=output.parent) as temp:
        work = Path(temp)
        candidate = work / "validated.mp4"
        if args.parts:
            join_parts(args, work, candidate)
        else:
            render(args, work, candidate)
        validate(args.ffprobe, candidate, args.last - args.first + 1)
        candidate.replace(output)

    # Optional audio multiplexing
    if args.audio and str(args.audio).lower() != "none" and args.audio.is_file():
        final_with_audio = output.parent / "episode_01_final.mp4"
        print(f"Multiplexing audio {args.audio.name} -> {final_with_audio.name}...", flush=True)
        run(args.ffmpeg, "-hide_banner", "-loglevel", "warning", "-nostdin", "-y",
            "-i", output, "-i", args.audio,
            "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
            "-shortest", "-movflags", "+faststart", final_with_audio)
        print(f"Generated synchronized video: {final_with_audio}", flush=True)

    print(output, flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Episode 01: {exc}")
