"""Check the encoded episode, including frame cadence and speech alignment."""
import hashlib
import io
import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from ep03_photo_edit import Cutaways

ROOT = Path(__file__).resolve().parents[1]
CUT = ROOT / "out/episode_03_final.mp4"
WORK = ROOT / "out/ep03_base"
PLAN = json.loads((ROOT / "handoff/ep03_blocking.json").read_text("utf8"))


def probe(*fields):
    result = subprocess.check_output(["ffprobe", "-v", "error", *fields, "-of", "json", str(CUT)])
    return json.loads(result)


def review_cutaways(images):
    offset = PLAN["prologue"]["seconds"] * PLAN["fps"]
    cuts = PLAN["photo_cuts"]
    edit = Cutaways(ROOT / "assets/ep03/inserts", cuts)
    matches = {}
    for cut in cuts:
        frame = sum(cut["frames"]) // 2
        expected = edit.exposure(frame, None)
        with Image.open(io.BytesIO(expected)) as ref:
            test = np.asarray(ref.convert("L").resize((135, 240), Image.Resampling.LANCZOS))
        # The middle of the picture is clear of the overlaid title and dialogue.
        pixels = images[offset + frame - 1].reshape((240, 135))[48:172, 8:-8]
        score = float(np.corrcoef(test[48:172, 8:-8].ravel(), pixels.ravel())[0, 1])
        assert score > .93, (cut["photo"], frame, score)
        matches[cut["photo"]] = {"frame": offset+frame, "picture_correlation": round(score, 4)}
    # These pictures are taken from the encoded deliverable, including the transitions back to 3D.
    checks = [(34,"Ларёк"), (491,"Витрина в 3D"), (534,"Чай"), (863,"Корка"),
              (1038,"Разлом в 3D"), (320,"Двор, 2026"), (358,"Дома, 2026"), (1592,"Финал")]
    checks = [(22,"Кассета, 2026"),(116,"Отец, 1999")]+[(f+offset,label) for f,label in checks]
    checks.extend([(1878,"Возврат залога"),(2230,"Серия 4")])
    checks.sort()
    sheet = Image.new("RGB",(4*216,3*416),(29,34,41))
    pen = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 15)
    except OSError:
        font = ImageFont.truetype("DejaVuSans.ttf", 15)
    for i, (frame, label) in enumerate(checks):
        still = subprocess.check_output(["ffmpeg","-v","error","-ss",f"{(frame-1)/30:.7f}",
                                        "-i",str(CUT),"-frames:v","1","-vf","scale=216:384",
                                        "-c:v","png","-f","image2pipe","-"])
        x,y = i%4*216, i//4*416
        with Image.open(io.BytesIO(still)) as pic:
            sheet.paste(pic,(x,y))
        pen.text((x+8,y+391), f"{(frame-1)/30:05.2f}   {label}",font=font,fill="#f7e5d0")
    sheet.save(ROOT/"assets/previews/ep03_base/master.jpg", quality=91)
    return matches


def main():
    video, audio = probe("-show_streams")["streams"]
    seconds = PLAN["seconds"] + PLAN["prologue"]["seconds"]
    fps, frames = PLAN["fps"], seconds * PLAN["fps"]
    assert video["codec_name"] == "h264" and audio["codec_name"] == "aac"
    assert (video["width"], video["height"], video["avg_frame_rate"]) == (1080, 1920, f"{fps}/1")
    assert audio["sample_rate"] == "48000"
    assert all(abs(float(s["duration"]) - seconds) < .001 for s in (video, audio))

    times = probe("-select_streams", "v:0", "-show_entries", "frame=best_effort_timestamp_time")
    pts = np.array([float(row["best_effort_timestamp_time"]) for row in times["frames"]])
    assert len(pts) == frames and np.allclose(pts, np.arange(frames) / fps, atol=.000002, rtol=0)
    decode = ["ffmpeg", "-nostdin", "-xerror", "-v", "error", "-i", str(CUT)]
    raw = subprocess.check_output(decode + ["-an", "-vf", "scale=135:240,format=gray",
                                            "-f", "rawvideo", "-"])
    images = np.frombuffer(raw, np.uint8).reshape((frames, 135 * 240))
    repeats = int(np.all(images[1:] == images[:-1], axis=1).sum())
    black = int((images.max(axis=1) < 30).sum())
    assert repeats == 0 and black == 0, (repeats, black)
    measurements = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", str(CUT),
                                   "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                                  capture_output=True, check=True).stderr.decode("utf8", errors="replace")
    summary = measurements.rsplit("Summary:", 1)[-1]
    lufs = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summary)[1])
    peak = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", summary)[1])
    assert -20 < lufs < -14 and peak < -.5, (lufs, peak)
    pcm = subprocess.check_output(decode + ["-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"])
    encoded = np.frombuffer(pcm, "<f4")
    with wave.open(str(WORK / "release.wav"), "rb") as src:
        rate = src.getframerate()
        original = np.frombuffer(src.readframes(src.getnframes()), "<i2")
    scores = []
    for cue in [PLAN["prologue"], *PLAN["dialogue"]]:
        shift = 0 if cue is PLAN["prologue"] else PLAN["prologue"]["seconds"]
        a, b = [round((cue[t] + shift) * rate) for t in ("start", "end")]
        scores.append(float(np.corrcoef(original[a:b], encoded[a:b])[0, 1]))
    assert min(scores) > .95, scores
    with CUT.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    result = {"file": CUT.name, "sha256": digest, "size_bytes": CUT.stat().st_size,
              "width": video["width"], "height": video["height"], "fps": fps, "frames": frames,
              "duration_seconds": seconds, "opening_seconds": PLAN["prologue"]["seconds"], "new_ending_seconds": 15, "adjacent_identical_decoded_frames_135x240": repeats,
              "black_frames": black, "audio": "AAC 48 kHz mono", "integrated_lufs": lufs,
              "true_peak_dbtp": peak, "speech_cues_checked": len(scores),
              "lowest_zero_lag_audio_correlation": round(min(scores), 4),
              "photo_cutaways": review_cutaways(images)}
    dest = ROOT / "handoff/ep03_master_review.json"
    dest.write_text(json.dumps(result, indent=2) + "\n", "utf8")
    print(dest.read_text("utf8"))


if __name__ == "__main__":
    main()
