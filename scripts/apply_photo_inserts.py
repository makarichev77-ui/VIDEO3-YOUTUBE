"""Finish the graded, 30 fps episode with the four cutaways specified in the handoff."""
import io
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from upgrade_visuals import draw_finale, draw_hud, load_font

ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT / "assets/nanobanana/ep01"
PREVIEWS_DIR = ROOT / "assets/previews"
SPEC = ROOT / "handoff/ep01_for_codex.json"
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")
W, H, FPS = 1080, 1920, 30
FALLBACKS = {
    "intro": ("Cassette_tape_and_pencil_16e9d7d6_2K.jpg", "cover_ep01.png"),
    "insert_01": ("photo_01_cassette.png",),
    "insert_02": ("photo_02_garage_1999.png",),
    "insert_03": ("notice_board.png",),
    "insert_04": ("photo_03_cliffhanger.png",),
}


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
        # Moody out-of-focus 1999 evening courtyard background from balcony perspective
        bg = Image.open(PREVIEWS_DIR / "before_28,3s.png").convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
        bg = bg.filter(ImageFilter.GaussianBlur(radius=14))
        bg = ImageEnhance.Brightness(bg).enhance(0.45)

        jar = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(jar, "RGBA")
        rng = np.random.default_rng(1999)

        # 3-liter glass jar geometry: body (270..810, 620..1430), shoulder, neck (380..700, 500..620)
        body_box = [270, 610, 810, 1430]
        # Base cloudy brine fill
        d.rounded_rectangle(body_box, radius=78, fill=(52, 78, 38, 225))
        d.polygon([(380, 520), (700, 520), (790, 635), (290, 635)], fill=(48, 72, 35, 215))

        # Draw layered realistic curved/bumpy pickled cucumbers inside
        cuc_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cd = ImageDraw.Draw(cuc_layer, "RGBA")
        cucumbers = [
            (360, 1080, 74, 300, -14, (58, 92, 36)),
            (510, 1110, 80, 320, 8, (64, 100, 40)),
            (670, 1070, 76, 305, 16, (54, 86, 34)),
            (430, 840, 72, 290, 12, (68, 106, 42)),
            (595, 860, 76, 295, -10, (60, 95, 38)),
            (725, 890, 66, 260, -22, (52, 82, 32)),
            (335, 870, 64, 255, 20, (55, 88, 34)),
            (490, 1240, 78, 260, 72, (72, 112, 44)),
            (620, 1220, 72, 240, -68, (62, 98, 38)),
            (535, 960, 78, 310, 4, (76, 118, 46)),
        ]
        for cx, cy, cw, ch, ang, col in cucumbers:
            single = Image.new("RGBA", (cw * 3, ch + 80), (0, 0, 0, 0))
            sd = ImageDraw.Draw(single, "RGBA")
            bx0, by0, bx1, by1 = cw, 40, cw * 2, ch + 40
            # Outer dark cucumber body
            sd.rounded_rectangle([bx0, by0, bx1, by1], radius=cw // 2,
                                 fill=(*col, 245), outline=(32, 54, 20, 255), width=4)
            # Inner lighter highlight ridge
            sd.rounded_rectangle([bx0 + 10, by0 + 18, bx0 + cw // 2, by1 - 24], radius=cw // 4,
                                 fill=(min(255, col[0] + 24), min(255, col[1] + 28), min(255, col[2] + 14), 140))
            # Characteristic pickle bumps / warts
            for _ in range(28):
                px = int(rng.integers(bx0 + 8, bx1 - 8))
                py = int(rng.integers(by0 + 14, by1 - 14))
                pr = int(rng.integers(3, 7))
                sd.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(95, 138, 56, 200))
                sd.ellipse([px - pr + 1, py - pr + 1, px + pr - 2, py + pr - 2], fill=(135, 172, 82, 180))
            rot = single.rotate(ang, resample=Image.Resampling.BICUBIC, expand=True)
            cuc_layer.alpha_composite(rot, (cx - rot.width // 2, cy - rot.height // 2))

        # Garlic cloves, dill stems, and peppercorns
        for gx, gy in ((420, 1340), (630, 1350), (540, 740)):
            cd.ellipse([gx - 22, gy - 16, gx + 22, gy + 16], fill=(228, 218, 178, 220), outline=(170, 158, 120, 230), width=2)
        for dx0, dy0, dx1, dy1 in ((350, 700, 480, 620), (690, 720, 560, 620), (470, 660, 520, 580)):
            cd.line([(dx0, dy0), (dx1, dy1)], fill=(45, 82, 32, 220), width=5)

        # Mask cucumbers cleanly inside jar silhouette
        mask = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(mask)
        md.rounded_rectangle([278, 618, 802, 1422], radius=72, fill=255)
        md.polygon([(386, 525), (694, 525), (784, 635), (296, 635)], fill=255)
        jar.paste(cuc_layer, (0, 0), mask)

        # Brine meniscus & semi-transparent liquid overlay
        d.ellipse([348, 562, 732, 594], fill=(165, 195, 130, 110), outline=(215, 235, 190, 180), width=3)

        # Glass cylinder specular highlights & rim reflections
        d.rounded_rectangle([296, 650, 328, 1385], radius=16, fill=(235, 248, 235, 110))
        d.rounded_rectangle([338, 660, 350, 1375], radius=6, fill=(255, 255, 255, 75))
        d.rounded_rectangle([768, 660, 788, 1385], radius=10, fill=(210, 235, 215, 85))
        d.rounded_rectangle(body_box, radius=78, outline=(210, 235, 215, 180), width=5)
        d.polygon([(380, 520), (700, 520), (790, 635), (290, 635)], outline=(210, 235, 215, 170), width=4)

        # Gold/tin sealed Soviet metal lid (закатанная крышка)
        d.rounded_rectangle([365, 455, 715, 530], radius=18, fill=(195, 158, 78, 255), outline=(120, 90, 35, 255), width=4)
        d.rounded_rectangle([382, 466, 698, 488], radius=8, fill=(235, 205, 125, 220))
        for rx in range(380, 705, 14):
            d.line([(rx, 492), (rx, 524)], fill=(140, 108, 45, 180), width=3)

        bg_rgba = bg.convert("RGBA")
        bg_rgba.alpha_composite(jar)
        final_jar = ImageEnhance.Contrast(bg_rgba.convert("RGB")).enhance(1.12)
        final_jar.save(dst_path, "PNG", optimize=True)


def load_handoff():
    try:
        return json.loads(SPEC.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        print("Handoff unavailable; using the four published Episode 01 cue windows.")
        art="assets/nanobanana/ep01/"
        windows=(("forbidden_cassette",66,117),("lada_garage_1999",555,615),
                 ("notice_board_1999",675,726),("pickles_jar_cliffhanger",1335,1425))
        return {
            "format":{"total_frames":1500},
            "cover_and_cold_open":{"intro_cold_open":art+"intro_cold_open.png"},
            "base_media":{"visual_upgraded_base":"out/episode_01_visual_upgraded.mp4",
                          "current_final_draft":"out/episode_01_final.mp4",
                          "audio_master_mix":"audio/episode_01_mix.wav",
                          "audio_master_mp3":"audio/episode_01_mix.mp3",
                          "audio_voice_only":"audio/episode_01_voice.wav"},
            "inserts":[{"id":f"insert_{n:02d}","file":f"{art}inserts/insert_{n:02d}_{title}.png",
                        "frame_start":first,"frame_end":last}
                       for n,(title,first,last) in enumerate(windows,1)]
        }


def read_plate(path, name, footage, frame, refined=None):
    art = ROOT / "assets/nanobanana/ep01"
    choices = [path, *(art / alt for alt in FALLBACKS[name])]
    if refined is not None:
        choices.insert(0, refined)
    for candidate in choices:
        try:
            with Image.open(candidate) as src:
                img = ImageOps.fit(ImageOps.exif_transpose(src).convert("RGB"), (W,H),
                                   method=Image.Resampling.LANCZOS)
            if candidate not in (path, refined):
                print(f"{name}: substituting {candidate.name} for {path.name}")
            return img
        except (OSError, ValueError):
            continue
    legacy = FALLBACKS[name][0]
    if legacy.startswith("photo_"):
        try:
            with tempfile.TemporaryDirectory(dir=footage.parent) as tmp:
                substitute=Path(tmp)/legacy
                build_fallback_photo(legacy,substitute)
                with Image.open(substitute) as src:
                    return ImageOps.fit(src.convert("RGB"),(W,H))
        except (OSError, ValueError):
            pass
    print(f"{name}: using frame {frame} from the graded episode")
    data = subprocess.check_output([FFMPEG,"-v","error","-ss",str(frame/FPS),"-i",str(footage),
                                    "-frames:v","1","-c:v","png","-f","image2pipe","-"])
    return Image.open(io.BytesIO(data)).convert("RGB")


def photo_frame(img, name, f, first, last):
    age = f-first
    t = age / max(1,last-first)
    smooth = t*t*(3-2*t)
    entry = math.exp(-age/3.2)
    recoil = entry*math.cos(age*.49)
    # Translation in screen space, pan towards the subject inside the source.
    if name == "intro":
        zoom, angle, dx, dy, pan = 1.025+.07*smooth, 0, 0, 0, .045
    elif name == "insert_01":
        zoom, angle = 1.045+.09*smooth, -1.5*recoil
        dx, dy, pan = -82*recoil, 200*recoil, .17
    elif name == "insert_02":
        zoom, angle = 1.045+.08*smooth, -.65*entry
        dx, dy, pan = 780*(1-min(1,age/8))**3-38*recoil, 0, .22
    elif name == "insert_03":
        zoom, angle = 1.045+.11*smooth-.105*recoil, 2.1*recoil-.25*t
        dx, dy, pan = -26*recoil, 82*recoil, -.15
    else:
        zoom, angle = 1.04+.14*smooth+.042*recoil, -.9*recoil+.09*math.sin(age*.37)
        dx, dy, pan = 48*recoil+2.2*math.sin(age*.91), -95*recoil+1.9*math.cos(age*.55), -.05
    if name in ("insert_02","insert_03"):
        dx -= W*.045*smooth
    # One inverse affine sample avoids stair-stepping as the camera creeps in.
    theta=math.radians(angle)
    a,b=math.cos(theta)/zoom,math.sin(theta)/zoom
    cx,cy=W/2+dx,H/2+dy
    source_y=H/2+pan*H*(1-1/zoom)
    matrix=(a,b,W/2-a*cx-b*cy,-b,a,source_y+b*cx-a*cy)
    layer=img.transform((W,H),Image.Transform.AFFINE,matrix,
                        resample=Image.Resampling.BICUBIC,fillcolor=(0,0,0,0))
    if name=="insert_02" and age<5:
        layer=layer.filter(ImageFilter.BoxBlur((5-age)*1.3))
    # Fine monochrome grain in the same exposure on all channels.
    arr=np.asarray(layer).copy()
    rng=np.random.default_rng(1999+f)
    noise=rng.integers(-3,4,(H,W,1),dtype=np.int8)
    arr[:,:,:3]=np.clip(arr[:,:,:3].astype(np.int16)+noise,0,255)
    return Image.fromarray(arr)


def grade_photo(img, warm):
    curves = ((1.02,2),(1,1),(.96,0)) if warm else ((.96,0),(.99,0),(1.025,2))
    lut = [max(0,min(255,round((v-128)*1.025*m+128+b)))
           for m,b in curves for v in range(256)]
    return img.point(lut).convert("RGBA")


def verify(movie, count):
    report = json.loads(subprocess.check_output([FFPROBE,"-v","error","-show_streams",
                        "-show_format","-of","json",str(movie)]))
    video, audio = report["streams"]
    actual = (video["codec_type"],video["codec_name"],video["width"],video["height"],
              video["nb_frames"],video["avg_frame_rate"],audio["codec_type"],audio["codec_name"],
              audio["sample_rate"],audio["channels"])
    if actual != ("video","h264",W,H,str(count),"30/1","audio","aac","48000",2):
        raise ValueError(f"Unexpected master format: {actual}")
    for stream in (video,audio,report["format"]):
        if abs(float(stream["duration"])-count/FPS)>.001:
            raise ValueError(f"Wrong master duration: {stream['duration']}")


def export_stills(movie, cues, total, folder):
    folder.mkdir(parents=True,exist_ok=True)
    frames=[("00_cold_open",0)]
    frames.extend((cue["id"],(cue["frame_start"]+cue["frame_end"])//2) for cue in cues)
    frames.append(("05_final",total-1))
    with tempfile.TemporaryDirectory(dir=folder) as work:
        for label, f in frames:
            target=Path(work)/f"{label}_f{f:04d}.jpg"
            subprocess.run([FFMPEG,"-v","error","-ss",f"{f/FPS:.9f}","-i",str(movie),
                            "-map","0:v:0","-frames:v","1","-q:v","2","-update","1",str(target)],check=True)
        for image in Path(work).glob("*.jpg"):
            image.replace(folder/image.name)


def dialogue_master(audio, voice, destination):
    """Keep the Antigravity mix in pauses; give its aligned dialogue stem priority in speech."""
    inputs=["-i",str(audio)]
    if voice is not None and voice.is_file():
        inputs+=["-i",str(voice)]
        premix=("[1:a]aresample=48000,asplit=2[key][dialogue];"
                "[0:a]aresample=48000[programme];"
                "[programme][key]sidechaincompress=threshold=.028:ratio=5:attack=9:release=180[ducked];"
                "[ducked][dialogue]amix=inputs=2:duration=first:normalize=0,")
    else:
        premix="[0:a]aresample=48000,"
    premix+="apad,atrim=duration=50,"
    norm="loudnorm=I=-14:TP=-1.7:LRA=8"
    measure=subprocess.run([FFMPEG,"-nostats","-hide_banner",*inputs,"-filter_complex",
                           premix+norm+":print_format=json[out]","-map","[out]","-f","null","-"],
                           check=True,capture_output=True,text=True)
    stats=json.loads(measure.stderr[measure.stderr.rindex("{"):measure.stderr.rindex("}")+1])
    normalise=(norm+f":measured_I={stats['input_i']}:measured_TP={stats['input_tp']}"
               f":measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}"
               f":offset={stats['target_offset']}:linear=true")
    subprocess.run([FFMPEG,"-v","error","-y",*inputs,"-filter_complex",premix+normalise+"[out]",
                    "-map","[out]","-ar","48000","-ac","2","-c:a","pcm_s24le",str(destination)],check=True)


def main(footage=None, output=None, mix=None):
    spec=load_handoff()
    media=spec["base_media"]
    footage=footage or ROOT/media["visual_upgraded_base"]
    output=output or ROOT/media["current_final_draft"]
    total=spec["format"]["total_frames"]
    root_mix=ROOT/media["audio_master_mix"]
    # The finished mix takes priority. An embedded mix or isolated voice can
    # carry a checkout with missing external WAV files without shifting cues.
    audio=next((p for p in (mix,root_mix,ROOT/media["audio_master_mp3"]) if p and p.is_file()),None)
    if audio is None:
        for substitute in (footage, ROOT/media["audio_voice_only"], output,
                           ROOT/"out/episode_01_voice_only.mp4"):
            if not substitute.is_file():
                continue
            has_audio = subprocess.check_output([
                FFPROBE,"-v","error","-select_streams","a:0","-show_entries","stream=index",
                "-of","csv=p=0",str(substitute)]).strip()
            if has_audio:
                audio = substitute
                break
        if audio is None:
            raise FileNotFoundError("No dialogue or mastered audio is available for Episode 01")
        print(f"Master mix missing; using {audio.name}")
    plates=[]
    cold=spec["cover_and_cold_open"]["intro_cold_open"]
    cues=[("intro",ROOT/cold,0,20,None)]+[
        (v["id"],ROOT/v["file"],v["frame_start"],v["frame_end"],
         ROOT/v["refined_file"] if "refined_file" in v else None)
        for v in spec["inserts"]]
    for name,path,first,last,refined in cues:
        plate=read_plate(path,name,footage,(first+last)//2,refined)
        plates.append((name,first,last,grade_photo(plate,name not in ("intro","insert_01"))))
    font_hud,font_sub,font_hook=map(load_font,(30,34,38))
    with tempfile.TemporaryDirectory(prefix=".finishing-",dir=output.parent) as temp:
        candidate=Path(temp)/"master.mp4"
        final_audio=Path(temp)/"dialogue_mix.wav"
        voice=ROOT/media["audio_voice_only"] if audio in (root_mix, ROOT/media["audio_master_mp3"]) else None
        dialogue_master(audio,voice,final_audio)
        dec=[FFMPEG,"-v","error","-xerror","-i",str(footage),"-map","0:v:0",
             "-f","rawvideo","-pix_fmt","rgb24","-"]
        enc=[FFMPEG,"-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
             "-r",str(FPS),"-i","-","-i",str(final_audio),"-map","0:v:0","-map","1:a:0",
             "-c:v","libx264","-preset","medium","-crf","17","-pix_fmt","yuv420p",
             "-maxrate","12M","-bufsize","4M","-c:a","aac","-b:a","320k","-ar","48000",
             "-ac","2",
             "-movflags","+faststart",str(candidate)]
        with subprocess.Popen(dec,stdout=subprocess.PIPE) as reader, subprocess.Popen(enc,stdin=subprocess.PIPE) as writer:
            try:
                for f in range(total):
                    raw=reader.stdout.read(W*H*3)
                    if len(raw)!=W*H*3:
                        raise ValueError(f"Truncated footage at frame {f}")
                    active=next((cue for cue in plates if cue[1]<=f<=cue[2]),None)
                    if active:
                        name,first,last,img=active
                        base=Image.frombytes("RGB",(W,H),raw).convert("RGBA")
                        layer=photo_frame(img,name,f,first,last)
                        tail=7 if name in ("intro","insert_04") else 6
                        opacity=min(1,(last-f)/tail)
                        if name!="intro":
                            opacity=min(opacity,(f-first+1)/5)
                        if opacity<1:
                            layer.putalpha(layer.getchannel("A").point(lambda v:round(v*opacity)))
                        base.alpha_composite(layer)
                        draw=ImageDraw.Draw(base)
                        draw_hud(draw,f,font_hud)
                        draw_finale(draw,f,font_sub,font_hook)
                        raw=base.convert("RGB").tobytes()
                    writer.stdin.write(raw)
                if reader.stdout.read(1):
                    raise ValueError("Graded footage exceeds the 50-second timeline")
                writer.stdin.close()
                if reader.wait() or writer.wait():
                    raise RuntimeError("FFmpeg master encode failed")
            except BaseException:
                reader.kill()
                writer.kill()
                raise
        verify(candidate,total)
        candidate.replace(output)
    export_stills(output,spec["inserts"],total,ROOT/"assets/previews/final_ep01")
    print(f"Validated four inserts, stereo audio and {total} frames in {output}")


def finish_episode(silent, mix):
    from upgrade_visuals import main as grade
    graded = silent.parent / "episode_01_visual_upgraded.mp4"
    grade(silent, graded, mix)
    main(graded, silent.parent / "episode_01_final.mp4", mix)


if __name__ == "__main__":
    main()
