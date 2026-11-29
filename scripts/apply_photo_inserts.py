"""Integrate 3 realistic photo inserts into Episode 01 with Ken Burns motion,
smooth crossfades, unified era color grading, and safe fallback generation.

Expected Nano Banana photo assets in assets/nanobanana/ep01/:
  - photo_01_cassette.png     (00:02.5 - 00:03.8, frames 75-114)
  - photo_02_garage_1999.png  (00:21.5 - 00:23.0, frames 645-690)
  - photo_03_cliffhanger.png  (00:46.5 - 00:49.5, frames 1395-1485)

If any photo is missing, a high-craft fallback is generated automatically from
existing Nano Banana textures and episode frames so the build never fails.

Reads:
  out/episode_01_visual_upgraded.mp4 (video + mastered audio)
Writes:
  out/episode_01_final.mp4 (1080x1920, 30 fps, 1500 frames, with audio)
"""

import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT / "assets" / "nanobanana" / "ep01"
PREVIEWS_DIR = ROOT / "assets" / "previews"
VIDEO_IN = ROOT / "out" / "episode_01_visual_upgraded.mp4"
VIDEO_OUT = ROOT / "out" / "episode_01_final.mp4"

FFMPEG = Path(r"C:\Users\dmaka\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe")
FFPROBE = Path(r"C:\Users\dmaka\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffprobe.exe")

W, H = 1080, 1920
FPS = 30
TOTAL_FRAMES = 1500


def load_font(size):
    for candidate in (
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ):
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def build_fallback_photo(name, dst_path):
    """Build a stylized cinematic fallback photo from existing Nano Banana assets & frames."""
    print(f"  Creating safe fallback for {name} -> {dst_path.name}")
    if name == "photo_01_cassette.png":
        bg = Image.open(ASSETS_DIR / "desk_2026_oak.png").convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
        bg = bg.filter(ImageFilter.GaussianBlur(radius=6))
        bg = ImageEnhance.Brightness(bg).enhance(0.55)
        frame = Image.open(PREVIEWS_DIR / "before_1s.png").convert("RGB")
        # Crop tight around cassette + pencil
        crop = frame.crop((180, 560, 980, 1460)).resize((880, 990), Image.Resampling.LANCZOS)
        bg.paste(crop, (100, 380))
        lbl = Image.open(ASSETS_DIR / "cassette_label.png").convert("RGB").resize((680, 380), Image.Resampling.LANCZOS)
        bg.paste(lbl, (200, 1340))
        bg = ImageEnhance.Contrast(bg).enhance(1.18)
        bg.save(dst_path, "PNG", optimize=True)

    elif name == "photo_02_garage_1999.png":
        brick = Image.open(ASSETS_DIR / "khrushchevka_brick.png").convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
        brick = ImageEnhance.Brightness(brick).enhance(0.42)
        door = Image.open(ASSETS_DIR / "garage_graffiti_rust.png").convert("RGB").resize((920, 920), Image.Resampling.LANCZOS)
        brick.paste(door, (80, 180))
        car = Image.open(PREVIEWS_DIR / "before_19s.png").convert("RGB").crop((40, 520, 1040, 1420)).resize((960, 864), Image.Resampling.LANCZOS)
        brick.paste(car, (60, 960))
        brick = ImageEnhance.Color(brick).enhance(1.15)
        brick.save(dst_path, "PNG", optimize=True)

    elif name == "photo_03_cliffhanger.png":
        asph = Image.open(ASSETS_DIR / "asphalt_cracked.png").convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
        asph = ImageEnhance.Brightness(asph).enhance(0.30).filter(ImageFilter.GaussianBlur(radius=5))
        # Dramatic suspense shot from courtyard + jar / crowbar silhouette accent
        court = Image.open(PREVIEWS_DIR / "before_28,3s.png").convert("RGB").crop((120, 260, 980, 1260)).resize((960, 1116), Image.Resampling.LANCZOS)
        court = ImageEnhance.Contrast(court).enhance(1.35)
        asph.paste(court, (60, 320))
        draw = ImageDraw.Draw(asph, "RGBA")
        # Stylized dramatic green pickle-jar silhouette & glint in foreground
        draw.rounded_rectangle([350, 740, 730, 1280], radius=56, fill=(45, 95, 55, 195), outline=(190, 235, 180, 220), width=6)
        draw.rounded_rectangle([395, 680, 685, 750], radius=16, fill=(195, 165, 95, 235), outline=(245, 225, 165, 240), width=4)
        for ox, oy, r in ((450, 890, 52), (590, 960, 58), (490, 1090, 55), (610, 1150, 48)):
            draw.ellipse([ox - r, oy - r * 1.3, ox + r, oy + r * 1.3], fill=(65, 130, 60, 220), outline=(40, 85, 35, 230), width=3)
        asph.save(dst_path, "PNG", optimize=True)


def load_insert_image(filename):
    path = ASSETS_DIR / filename
    if not path.is_file():
        build_fallback_photo(filename, path)
    im = Image.open(path).convert("RGB")
    # Cover-fit to 1080x1920
    scale = max(W / im.width, H / im.height)
    nw, nh = int(math.ceil(im.width * scale)), int(math.ceil(im.height * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    cx, cy = (nw - W) // 2, (nh - H) // 2
    return im.crop((cx, cy, cx + W, cy + H))


def ken_burns_frame(base_img, progress, zoom_start, zoom_end, pan_x, pan_y, era, frame_idx):
    """Apply smooth Ken Burns zoom/pan, era color grading, and subtle film grain."""
    z = zoom_start + (zoom_end - zoom_start) * progress
    cw, ch = int(W / z), int(H / z)
    cx = int((W - cw) * (0.5 + pan_x * (progress - 0.5)))
    cy = int((H - ch) * (0.5 + pan_y * (progress - 0.5)))
    cx = max(0, min(W - cw, cx))
    cy = max(0, min(H - ch, cy))
    cropped = base_img.crop((cx, cy, cx + cw, cy + ch)).resize((W, H), Image.Resampling.BICUBIC)
    arr = np.asarray(cropped, dtype=np.float32)

    if era == "2026":
        arr[..., 0] = arr[..., 0] * 0.94 + 2.0
        arr[..., 1] = arr[..., 1] * 0.98 + 2.0
        arr[..., 2] = arr[..., 2] * 1.05 + 4.0
        arr = (arr - 128.0) * 1.06 + 128.0
    elif era == "1999":
        arr[..., 0] = arr[..., 0] * 1.06 + 6.0
        arr[..., 1] = arr[..., 1] * 1.01 + 3.0
        arr[..., 2] = arr[..., 2] * 0.91 - 2.0
        arr = (arr - 128.0) * 1.06 + 128.0
    else:  # cliffhanger suspense
        arr[..., 0] = arr[..., 0] * 1.04 + 2.0
        arr[..., 1] = arr[..., 1] * 0.96
        arr[..., 2] = arr[..., 2] * 0.92 - 2.0
        arr = (arr - 128.0) * 1.14 + 128.0

    # Unified subtle film grain
    rng = np.random.default_rng(frame_idx)
    grain = rng.normal(0.0, 2.4, (H // 2, W // 2, 1)).astype(np.float32)
    grain = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)
    arr += grain
    return np.clip(arr, 0, 255).astype(np.uint8)


def main():
    if not VIDEO_IN.is_file():
        sys.exit(f"Missing upgraded base video: {VIDEO_IN}")

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    img_01 = load_insert_image("photo_01_cassette.png")
    img_02 = load_insert_image("photo_02_garage_1999.png")
    img_03 = load_insert_image("photo_03_cliffhanger.png")

    font_hud = load_font(30)
    font_sub = load_font(34)
    font_hook = load_font(38)

    # Insert windows: (start_frame, end_frame, image, zoom_start, zoom_end, pan_x, pan_y, era, fade_frames)
    inserts = [
        (75, 114, img_01, 1.00, 1.10, 0.05, -0.05, "2026", 6),
        (645, 690, img_02, 1.00, 1.09, -0.08, 0.04, "1999", 6),
        (1395, 1485, img_03, 1.00, 1.14, 0.00, -0.06, "cliff", 7),
    ]

    dec_cmd = [
        str(FFMPEG), "-hide_banner", "-loglevel", "error",
        "-i", str(VIDEO_IN),
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ]
    dec_proc = subprocess.Popen(dec_cmd, stdout=subprocess.PIPE)

    temp_silent = ROOT / "out" / ".tmp_final_silent.mp4"
    enc_cmd = [
        str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "17",
        "-maxrate", "12M", "-bufsize", "4M", "-movflags", "+faststart",
        str(temp_silent)
    ]
    enc_proc = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE)

    frame_bytes = W * H * 3
    idx = 0
    print("Compositing 3 realistic photo inserts into Episode 01...")

    while True:
        raw = dec_proc.stdout.read(frame_bytes)
        if len(raw) < frame_bytes:
            break
        base_np = np.frombuffer(raw, dtype=np.uint8).reshape((H, W, 3)).copy()

        active = None
        for ins in inserts:
            if ins[0] <= idx <= ins[1]:
                active = ins
                break

        if active is not None:
            s_f, e_f, img, zs, ze, px, py, era, fade_f = active
            prog = (idx - s_f) / max(1, (e_f - s_f))
            # Smooth crossfade alpha
            if idx - s_f < fade_f:
                alpha = (idx - s_f + 1) / fade_f
            elif e_f - idx < fade_f:
                alpha = (e_f - idx + 1) / fade_f
            else:
                alpha = 1.0
            alpha = max(0.0, min(1.0, alpha))

            kb_np = ken_burns_frame(img, prog, zs, ze, px, py, era, idx)
            blended = (base_np.astype(np.float32) * (1.0 - alpha) + kb_np.astype(np.float32) * alpha)
            canvas = Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8)).convert("RGBA")
            draw = ImageDraw.Draw(canvas)

            # Re-draw HUD / Letterbox / End-hook on top so plates are never covered
            if era == "2026":
                draw.rounded_rectangle([42, 68, 290, 122], radius=10, fill=(15, 22, 32, 165))
                if (idx // 15) % 2 == 0:
                    draw.ellipse([60, 84, 82, 106], fill=(235, 65, 55, 255))
                draw.text((96, 78), "REC  2026", font=font_hud, fill=(235, 242, 250, 240))
            elif era == "1999":
                draw.rounded_rectangle([42, 68, 295, 122], radius=10, fill=(28, 22, 16, 155))
                draw.text((62, 78), "PLAY >  1999", font=font_hud, fill=(250, 228, 185, 235))
            else:
                # Preserve cinema letterbox bars & cliffhanger end-card hook
                draw.rectangle([0, 0, W, 110], fill=(10, 10, 12, 235))
                draw.rectangle([0, H - 110, W, H], fill=(10, 10, 12, 235))
                box_y = H - 250
                draw.rounded_rectangle([80, box_y, W - 80, box_y + 115], radius=16,
                                       fill=(20, 22, 28, 215), outline=(235, 175, 70, 245), width=3)
                draw.text((W // 2, box_y + 36), "ПРОДОЛЖЕНИЕ — В СЛЕДУЮЩЕЙ СЕРИИ",
                          font=font_sub, fill=(255, 240, 210, 245), anchor="mm")
                draw.text((W // 2, box_y + 82), "ПОДПИШИСЬ, ЧТОБЫ НЕ ПРОПУСТИТЬ!",
                          font=font_hook, fill=(245, 175, 65, 245), anchor="mm")

            out_bytes = canvas.convert("RGB").tobytes()
        else:
            out_bytes = base_np.tobytes()

        enc_proc.stdin.write(out_bytes)
        idx += 1

    dec_proc.wait()
    enc_proc.stdin.close()
    enc_proc.wait()

    if dec_proc.returncode != 0 or enc_proc.returncode != 0:
        sys.exit("FFmpeg pipe failed during photo insert compositing.")

    # Copy exact mastered audio stream from episode_01_visual_upgraded.mp4
    mux_cmd = [
        str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(temp_silent), "-i", str(VIDEO_IN),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "copy",
        "-shortest", "-movflags", "+faststart",
        str(VIDEO_OUT)
    ]
    subprocess.run(mux_cmd, check=True)
    temp_silent.unlink(missing_ok=True)
    print(f"Final video saved: {VIDEO_OUT} ({VIDEO_OUT.stat().st_size / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    main()
