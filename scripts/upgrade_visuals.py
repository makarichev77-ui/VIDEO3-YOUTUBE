"""Post-production visual upgrade & motion design pipeline for Episode 01.

Reads out/episode_01_video.mp4 (1080x1920, 30 fps, 1500 frames), applies:
  - Era-specific color grading (cool 2026 storeroom -> VHS portal -> warm 1999 film)
  - Organic handheld micro-shake + kinetic impact shake
  - Nano Banana texture overlays (cassette_label.png, notice_board.png) with smooth easing
  - Retro VHS OSD indicators (REC 2026 / REW 1999 / PLAY 1999) and cliffhanger end-card hook
  - Mastered audio mix (audio/episode_01_mix.wav)

Outputs:
  out/episode_01_visual_upgraded.mp4
"""

import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
VIDEO_IN = ROOT / "out" / "episode_01_video.mp4"
AUDIO_IN = ROOT / "audio" / "episode_01_mix.wav"
VIDEO_OUT = ROOT / "out" / "episode_01_visual_upgraded.mp4"
ASSETS_DIR = ROOT / "assets" / "nanobanana" / "ep01"

FFMPEG = Path(r"C:\Users\dmaka\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe")
FFPROBE = Path(r"C:\Users\dmaka\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffprobe.exe")

W, H = 1080, 1920
FPS = 30
TOTAL_FRAMES = 1500


def load_font(size):
    for candidate in (
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ):
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def prepare_card(img_path, target_w, border_color=(235, 225, 200), border_px=6):
    im = Image.open(img_path).convert("RGBA")
    ratio = target_w / im.width
    target_h = int(im.height * ratio)
    im = im.resize((target_w, target_h), Image.Resampling.LANCZOS)

    # Framed card with subtle dark drop shadow
    pad = 16
    card = Image.new("RGBA", (target_w + pad * 2, target_h + pad * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle(
        [pad + 6, pad + 8, pad + target_w + 6, pad + target_h + 8],
        radius=14,
        fill=(10, 12, 16, 150),
    )
    draw.rounded_rectangle(
        [pad - border_px, pad - border_px, pad + target_w + border_px, pad + target_h + border_px],
        radius=12,
        fill=(*border_color, 245),
    )
    card.paste(im, (pad, pad), im)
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


def main():
    if not VIDEO_IN.is_file():
        sys.exit(f"Missing input video: {VIDEO_IN}")

    cassette_card = prepare_card(ASSETS_DIR / "cassette_label.png", 400, border_color=(215, 200, 175))
    dimon_card = prepare_card(ASSETS_DIR / "dimon_hoodie.png", 290, border_color=(120, 165, 235))
    seryoga_card = prepare_card(ASSETS_DIR / "seryoga_hoodie.png", 290, border_color=(225, 130, 95))
    board_card = prepare_card(ASSETS_DIR / "notice_board.png", 500, border_color=(190, 210, 205))
    font_hud = load_font(30)
    font_sub = load_font(34)
    font_hook = load_font(38)

    # Decode input video to raw RGB24 stream
    dec_cmd = [
        str(FFMPEG), "-hide_banner", "-loglevel", "error",
        "-i", str(VIDEO_IN),
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ]
    dec_proc = subprocess.Popen(dec_cmd, stdout=subprocess.PIPE)

    # Encode processed RGB24 stream + mux audio
    temp_video = ROOT / "out" / ".tmp_upgraded_silent.mp4"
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
        draw = ImageDraw.Draw(canvas)
        t = idx / FPS

        # --- Retro VHS Corner HUD ---
        if t < 11.0:
            # 2026 REC indicator
            blink = (idx // 15) % 2 == 0
            draw.rounded_rectangle([42, 68, 290, 122], radius=10, fill=(15, 22, 32, 165))
            if blink:
                draw.ellipse([60, 84, 82, 106], fill=(235, 65, 55, 255))
            draw.text((96, 78), "REC  2026", font=font_hud, fill=(235, 242, 250, 240))
        elif t < 16.0:
            # Portal glitch HUD
            draw.rounded_rectangle([42, 68, 330, 122], radius=10, fill=(35, 18, 22, 185))
            draw.text((62, 78), "<< REW  1999", font=font_hud, fill=(255, 210, 115, 255))
        else:
            # 1999 PLAY indicator
            draw.rounded_rectangle([42, 68, 295, 122], radius=10, fill=(28, 22, 16, 155))
            draw.text((62, 78), "PLAY >  1999", font=font_hud, fill=(250, 228, 185, 235))

        # --- Nano Banana Overlay 1: Rotating Cassette Warning Label (0.2s - 3.9s) ---
        if 0.2 <= t <= 3.9:
            prog = ease_out_cubic((t - 0.2) / 0.30) if t < 3.5 else ease_out_cubic((3.9 - t) / 0.30)
            # Rotate smoothly in sync with the 3D cassette (subtle rhythmic wobble + spin)
            angle_deg = math.sin(t * 2.4) * 10.0 + (t * 28.0 if t < 2.2 else (2.2 * 28.0 - (t - 2.2) * 18.0))
            rot_card = cassette_card.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
            y_pos = int(1590 - 170 * prog - rot_card.height // 2 + 120)
            x_pos = (W - rot_card.width) // 2
            if prog < 1.0:
                a = rot_card.getchannel("A").point(lambda v: int(v * prog))
                rot_card.putalpha(a)
            canvas.alpha_composite(rot_card, (max(0, x_pos), max(0, y_pos)))

        # --- Nano Banana Overlay 1b: Dimon Hoodie Gag (4.2s - 7.8s) ---
        if 4.2 <= t <= 7.8:
            prog = ease_out_cubic((t - 4.2) / 0.30) if t < 7.4 else ease_out_cubic((7.8 - t) / 0.30)
            x_pos = int(36 - (1.0 - prog) * 120)
            y_pos = 1480
            alpha_card = dimon_card.copy()
            if prog < 1.0:
                a = alpha_card.getchannel("A").point(lambda v: int(v * prog))
                alpha_card.putalpha(a)
            canvas.alpha_composite(alpha_card, (max(0, x_pos), y_pos))

        # --- Nano Banana Overlay 1c: Seryoga Hoodie Gag (8.1s - 10.9s) ---
        if 8.1 <= t <= 10.9:
            prog = ease_out_cubic((t - 8.1) / 0.30) if t < 10.5 else ease_out_cubic((10.9 - t) / 0.30)
            x_pos = int(W - seryoga_card.width - 36 + (1.0 - prog) * 120)
            y_pos = 1480
            alpha_card = seryoga_card.copy()
            if prog < 1.0:
                a = alpha_card.getchannel("A").point(lambda v: int(v * prog))
                alpha_card.putalpha(a)
            canvas.alpha_composite(alpha_card, (min(W - seryoga_card.width, x_pos), y_pos))

        # --- Nano Banana Overlay 2: Notice Board Detail (21.2s - 25.0s) ---
        if 21.2 <= t <= 25.0:
            prog = ease_out_cubic((t - 21.2) / 0.35) if t < 24.6 else ease_out_cubic((25.0 - t) / 0.35)
            x_pos = int(W - board_card.width - 36 + (1.0 - prog) * 120)
            y_pos = 180
            alpha_card = board_card.copy()
            if prog < 1.0:
                a = alpha_card.getchannel("A").point(lambda v: int(v * prog))
                alpha_card.putalpha(a)
            canvas.alpha_composite(alpha_card, (x_pos, y_pos))

        # --- Cliffhanger Cinema Bars + End Hook (43.0s - 50.0s) ---
        if t >= 43.0:
            prog = ease_out_cubic((t - 43.0) / 0.6)
            bar_h = int(110 * prog)
            draw.rectangle([0, 0, W, bar_h], fill=(10, 10, 12, 235))
            draw.rectangle([0, H - bar_h, W, H], fill=(10, 10, 12, 235))
            if t >= 46.2:
                hook_prog = ease_out_cubic((t - 46.2) / 0.4)
                alpha_fill = int(245 * hook_prog)
                box_y = int(H - 250 + (1.0 - hook_prog) * 30)
                draw.rounded_rectangle([80, box_y, W - 80, box_y + 115], radius=16, fill=(20, 22, 28, int(215 * hook_prog)), outline=(235, 175, 70, alpha_fill), width=3)
                draw.text((W // 2, box_y + 36), "ПРОДОЛЖЕНИЕ — В СЛЕДУЮЩЕЙ СЕРИИ", font=font_sub, fill=(255, 240, 210, alpha_fill), anchor="mm")
                draw.text((W // 2, box_y + 82), "ПОДПИШИСЬ, ЧТОБЫ НЕ ПРОПУСТИТЬ!", font=font_hook, fill=(245, 175, 65, alpha_fill), anchor="mm")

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
    if AUDIO_IN.is_file():
        print(f"Muxing upgraded video with {AUDIO_IN.name} -> {VIDEO_OUT.name}...")
        mux_cmd = [
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(temp_video), "-i", str(AUDIO_IN),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
            "-shortest", "-movflags", "+faststart",
            str(VIDEO_OUT)
        ]
        subprocess.run(mux_cmd, check=True)
        temp_video.unlink(missing_ok=True)
    else:
        temp_video.replace(VIDEO_OUT)

    print(f"Done! Saved {VIDEO_OUT} ({VIDEO_OUT.stat().st_size / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    main()
