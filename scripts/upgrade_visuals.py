"""Post-production visual upgrade & motion design pipeline for Episode 01.

Reads out/episode_01_video.mp4 (1080x1920, 30 fps, 1500 frames), applies:
  - Era-specific color grading (cool 2026 storeroom -> VHS portal -> warm 1999 film)
  - Organic handheld micro-shake + kinetic impact shake
  - Nano Banana texture overlays (cassette_label.png, notice_board.png) with smooth easing
  - Framed inserts for the cassette and hoodie prints
  - Mastered audio mix (audio/episode_01_mix.wav)

Outputs:
  out/episode_01_visual_upgraded.mp4
"""

import math
import os
import subprocess
import tempfile
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ep01_motion_cards import GRAPHITE, LIME, angular_box

ROOT = Path(__file__).resolve().parents[1]
VIDEO_IN = ROOT / "out" / "episode_01_video.mp4"
AUDIO_IN = ROOT / "audio" / "episode_01_mix.wav"
VIDEO_OUT = ROOT / "out" / "episode_01_visual_upgraded.mp4"
ASSETS_DIR = ROOT / "assets" / "nanobanana" / "ep01"

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")

W, H = 1080, 1920
FPS = 30
TOTAL_FRAMES = 1500


def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def prepare_card(img_path, target_w, border_color):
    if not img_path.is_file():
        print(f"Missing overlay {img_path.name}; using the 3D shot.")
        return None
    with Image.open(img_path) as source:
        target_h = round(source.height*target_w/source.width)
        photo = source.convert("RGBA").resize((target_w,target_h),Image.Resampling.LANCZOS)
    card = Image.new("RGBA",(target_w+32,target_h+43))
    draw = ImageDraw.Draw(card)
    angular_box(draw,target_w+22,target_h+33,17,(*GRAPHITE,125),offset=(9,9))
    angular_box(draw,target_w+22,target_h+33,17,(*GRAPHITE,244))
    card.alpha_composite(photo,(11,11))
    underline_y = target_h+20
    draw.rounded_rectangle((11,underline_y,65,underline_y+4),radius=2,fill=border_color)
    for x in range(target_w-44,target_w+4,10):
        draw.line(((x,underline_y+4),(x+4,underline_y)),fill=(*border_color,164),width=2)
    return card


def apply_grade_and_shake(frame_np, idx):
    t = idx / FPS

    # 1. Handheld micro-shake (overscan 1.014x so no border artifacts)
    amp = 2.2
    if 4.0 <= t < 8.0:
        amp = 3.5  # Dimon nervous
    elif 11.0 <= t < 16.0:
        amp = 6.5  # Portal vortex
    elif 35.0 <= t < 40.0:
        amp = 4.2  # Aunt Zina balcony yell

    dx = int(round(amp * (math.sin(t * 2.7) + 0.5 * math.cos(t * 6.3))))
    dy = int(round(amp * (math.cos(t * 2.1) + 0.5 * math.sin(t * 5.1))))

    pad_x, pad_y = 10, 18
    # Crop with offset from padded/zoomed frame
    pil = Image.fromarray(frame_np)
    zoomed = pil.resize((W + pad_x * 2, H + pad_y * 2), Image.Resampling.BILINEAR)
    cx = max(0, min(pad_x * 2, pad_x + dx))
    cy = max(0, min(pad_y * 2, pad_y + dy))
    cropped = zoomed.crop((cx, cy, cx + W, cy + H))
    arr = np.asarray(cropped, dtype=np.float32)

    # 2. Era Color Grading
    if t < 11.0:
        # 2026 Storeroom: Cool crisp contrast, slight cyan-blue shadow tint
        arr[..., 0] = arr[..., 0] * 0.94 + 2.0
        arr[..., 1] = arr[..., 1] * 0.98 + 2.0
        arr[..., 2] = arr[..., 2] * 1.05 + 4.0
        # Slight S-curve contrast
        arr = (arr - 128.0) * 1.07 + 128.0
    elif t < 16.0:
        # Portal Wormhole: Chromatic aberration RGB split + scanlines
        shift = int(4 + 8 * math.sin((t - 11.0) * math.pi / 5.0))
        if shift > 0:
            r = np.roll(arr[..., 0], shift, axis=1)
            b = np.roll(arr[..., 2], -shift, axis=1)
            arr[..., 0] = r
            arr[..., 2] = b
        # Subtle VHS scanlines
        arr[::4, :, :] *= 0.88
        arr = (arr - 128.0) * 1.10 + 128.0
    else:
        # 1999 Courtyard: Warm nostalgic amber/golden-hour filmic grade
        arr[..., 0] = arr[..., 0] * 1.06 + 6.0
        arr[..., 1] = arr[..., 1] * 1.01 + 3.0
        arr[..., 2] = arr[..., 2] * 0.91 - 2.0
        arr = (arr - 128.0) * 1.06 + 128.0
        # Subtle warm 35mm grain
        rng = np.random.default_rng(idx)
        grain = rng.normal(0.0, 2.2, (H // 2, W // 2, 1)).astype(np.float32)
        grain = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)
        arr += grain

    # Subtle vignette (edges -14% brightness)
    if idx == 0:
        yy, xx = np.ogrid[:H, :W]
        dist = ((xx - W / 2) / (W * 0.58)) ** 2 + ((yy - H / 2) / (H * 0.58)) ** 2
        apply_grade_and_shake.vignette = np.clip(1.0 - 0.14 * np.clip(dist - 0.35, 0, 1.5), 0.78, 1.0)[..., None].astype(np.float32)
    arr *= apply_grade_and_shake.vignette

    return np.clip(arr, 0, 255).astype(np.uint8)


def main(video_in=VIDEO_IN, video_out=VIDEO_OUT, audio_in=AUDIO_IN):
    if not video_in.is_file():
        sys.exit(f"Missing input video: {video_in}")

    cassette_card = prepare_card(ASSETS_DIR / "cassette_label.png", 400, border_color=LIME)
    dimon_card = prepare_card(ASSETS_DIR / "dimon_hoodie.png", 290, border_color=(156, 205, 244))
    seryoga_card = prepare_card(ASSETS_DIR / "seryoga_hoodie.png", 290, border_color=(245, 163, 126))

    # Decode input video to raw RGB24 stream
    dec_cmd = [
        str(FFMPEG), "-hide_banner", "-loglevel", "error",
        "-i", str(video_in),
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ]
    dec_proc = subprocess.Popen(dec_cmd, stdout=subprocess.PIPE)

    # Encode processed RGB24 stream + mux audio
    work = tempfile.TemporaryDirectory(prefix=".grade-", dir=video_out.parent)
    temp_video = Path(work.name) / "graded.mp4"
    enc_cmd = [
        str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "17",
        "-maxrate", "12M", "-bufsize", "4M", "-movflags", "+faststart",
        str(temp_video)
    ]
    enc_proc = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE)

    frame_bytes = W * H * 3
    idx = 0
    print(f"Upgrading {TOTAL_FRAMES} frames with Nano Banana textures, grading, and motion design...")

    while True:
        raw = dec_proc.stdout.read(frame_bytes)
        if len(raw) < frame_bytes:
            break
        frame_np = np.frombuffer(raw, dtype=np.uint8).reshape((H, W, 3))
        graded = apply_grade_and_shake(frame_np, idx)

        canvas = Image.fromarray(graded).convert("RGBA")
        t = idx / FPS

        # --- Nano Banana Overlay 1: Rotating Cassette Warning Label (0.2s - 3.9s) ---
        if cassette_card is not None and 0.72 <= t <= 2.2:
            prog = min(ease_out_cubic((t - .72) / .24), ease_out_cubic((2.2 - t) / .20))
            # Rotate smoothly in sync with the 3D cassette (subtle rhythmic wobble + spin)
            angle_deg = math.sin(t*2.4)*10 + t*28
            rot_card = cassette_card.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
            y_pos = int(1590 - 170 * prog - rot_card.height // 2 + 120)
            x_pos = (W - rot_card.width) // 2
            if prog < 1.0:
                a = rot_card.getchannel("A").point(lambda v: int(v * prog))
                rot_card.putalpha(a)
            canvas.alpha_composite(rot_card, (max(0, x_pos), max(0, y_pos)))

        # Bring the print in after the 2026 title, on Dimon's close-up.
        dimon_in = 158/FPS
        if dimon_card is not None and dimon_in <= t <= 7.8:
            prog = min(ease_out_cubic((t-dimon_in)/.30), ease_out_cubic((7.8-t)/.30))
            x_pos = int(36 - (1.0 - prog) * 120)
            y_pos = 1480
            alpha_card = dimon_card.copy()
            if prog < 1.0:
                a = alpha_card.getchannel("A").point(lambda v: int(v * prog))
                alpha_card.putalpha(a)
            canvas.alpha_composite(alpha_card, (max(0, x_pos), y_pos))

        # --- Nano Banana Overlay 1c: Seryoga Hoodie Gag (8.1s - 10.9s) ---
        if seryoga_card is not None and 8.1 <= t <= 10.9:
            prog = ease_out_cubic((t - 8.1) / 0.30) if t < 10.5 else ease_out_cubic((10.9 - t) / 0.30)
            x_pos = int(W - seryoga_card.width - 36 + (1.0 - prog) * 120)
            y_pos = 1480
            alpha_card = seryoga_card.copy()
            if prog < 1.0:
                a = alpha_card.getchannel("A").point(lambda v: int(v * prog))
                alpha_card.putalpha(a)
            canvas.alpha_composite(alpha_card, (min(W - seryoga_card.width, x_pos), y_pos))

        enc_proc.stdin.write(canvas.convert("RGB").tobytes())
        idx += 1
        if idx % 300 == 0:
            print(f"  Processed {idx}/{TOTAL_FRAMES} frames...")

    dec_proc.wait()
    enc_proc.stdin.close()
    enc_proc.wait()

    if dec_proc.returncode != 0 or enc_proc.returncode != 0:
        sys.exit("FFmpeg pipe failed during visual upgrade.")

    # Mux with mastered audio if available
    if idx != TOTAL_FRAMES:
        raise ValueError(f"Expected {TOTAL_FRAMES} frames, got {idx}")
    if audio_in and audio_in.is_file():
        print(f"Muxing upgraded video with {audio_in.name} -> {video_out.name}...")
        mux_cmd = [
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(temp_video), "-i", str(audio_in),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
            "-shortest", "-movflags", "+faststart",
            str(Path(work.name) / "with-audio.mp4")
        ]
        subprocess.run(mux_cmd, check=True)
        (Path(work.name) / "with-audio.mp4").replace(video_out)
    else:
        temp_video.replace(video_out)

    work.cleanup()
    print(f"Done! Saved {video_out} ({video_out.stat().st_size / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    main()
