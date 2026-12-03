"""Make offline scratch sound, timing captions, and the episode-three animatic."""
import argparse
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
from mix_ep02_preview import RATE, decode, guide_text, place, stamp, synthesize

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "handoff/ep03_blocking.json").read_text("utf8"))
WORK = ROOT / "out/ep03_base"


def sound():
    cues = PLAN["dialogue"]
    takes = ROOT / "assets/ep03/guide_takes"
    if not all((takes/f"line_{i:02}.wav").is_file() for i in range(len(cues))):
        takes = WORK/"takes"
        synthesize([{**c, "speaker": "neighbor" if c["speaker"] == "natka" else c["speaker"]}
                    for c in cues], takes)
    rng = np.random.default_rng(1999)
    n = RATE * PLAN["seconds"]
    wind = np.interp(np.arange(n), np.arange(0, n, 80), rng.normal(0, .009, (n+79)//80))
    mix = wind * (.7 + .28*np.sin(np.arange(n)/RATE * .64))
    # Pull the courtyard down for the beat where Vovan's stomach answers.
    clock = np.arange(n) / RATE
    hush = np.interp(clock, [0,29.8,30.50,32.15,32.80,55], [1,1,.20,.20,1,1])
    mix *= hush
    # Drag across the packing table, catch, then cloth as the loaf comes in.
    for start,length,level,smoothing in ((18.31,.48,.031,18),(19.03,.70,.025,23),
                                         (20.36,.51,.027,16),(21.64,.26,.019,11),
                                         (23.44,.52,.021,34)):
        t=np.arange(round(length*RATE))/RATE
        grain=np.convolve(rng.normal(size=len(t)),np.ones(smoothing)/smoothing,"same")
        envelope=np.sin(np.pi*t/length)**2*(.64+.36*np.cos(2*np.pi*t*5.2))
        place(mix,grain*envelope/max(.1,np.max(abs(grain))),start,level)
    lips = {}
    captions = []
    for i, cue in enumerate(cues):
        start, end = cue["start"], cue["end"]
        take = takes / f"line_{i:02}.wav"
        raw = decode(take)
        active = np.flatnonzero(abs(raw) > .005)
        if not len(active):
            raise ValueError(f"Silent take {i}")
        trim = f"atrim=start_sample={max(0,active[0]-960)}:end_sample={active[-1]+2400}"
        factor = max(1, (active[-1]-active[0]+3360)/(RATE*(end-start)))
        speech = decode(take, f"{trim},atempo={factor:.5f}").copy()
        speech *= .46 / max(.06, abs(speech).max())
        place(mix, speech, start, 1)
        keys = lips.setdefault(cue["speaker"], [])
        first = round(start*30)+1
        keys.append([first-1,0,0])
        for offset in range(0,len(speech),1600):
            samples = speech[offset:offset+1600]
            loud = min(1., float(np.sqrt(np.mean(samples**2)))*6.5)
            keys.append([first+offset//1600,round(loud,3),round(.24*loud,3)])
        keys.append([keys[-1][0]+1,0,0])
        captions.append((start, min(end, start+len(speech)/RATE+.36), guide_text(cue["text"])))
    t = np.arange(round(1.16*RATE))/RATE
    rumble = (.074*np.sin(2*np.pi*(82*t-11*t*t))+.032*np.sin(2*np.pi*(135*t-16*t*t)))
    place(mix, rumble*(np.sin(np.pi*t/t[-1])**2)*(.6+.4*np.cos(t*14)), PLAN["rumble_seconds"], 1)
    with wave.open(str(WORK/"guide.wav"),"wb") as w:
        w.setparams((1,2,RATE,0,"NONE","not compressed"))
        w.writeframes((np.clip(mix,-.97,.97)*32767).astype("<i2").tobytes())
    (WORK/"mouth.json").write_text(json.dumps(lips), encoding="utf8")
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 540
PlayResY: 960
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Line,Arial,27,&H00F0F7FF,&H00FFFFFF,&H00251E18,&H80251E18,-1,0,0,0,100,100,0,0,1,1.8,0,2,28,28,105,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [f"Dialogue: 0,{stamp(a)},{stamp(b)},Line,,0,0,0,,{s}" for a,b,s in captions]
    lines.append(r"Dialogue: 1,0:00:00.10,0:00:03.70,Line,,0,0,0,,{\an7\pos(30,53)\fad(160,280)\fs16\c&HAADEFA&}ЭХО СПАЛЬНЫХ РАЙОНОВ  /  03\N{\fs30\c&HF0F7FF&}Очередь за хлебом")
    (WORK/"guide.ass").write_text(header+"\n".join(lines)+"\n", encoding="utf8")


def assemble():
    # The scene runs at 30 fps. Every other exposure is rendered for the animatic.
    frames = [WORK/"frames"/f"f_{i:04}.jpg" for i in range(1,1651,2)]
    if not all(p.is_file() for p in frames):
        raise ValueError("Incomplete animatic render")
    destination = ROOT / "out/episode_03_base.mp4"
    temp = WORK/"encode.mp4"
    proc = subprocess.Popen(["ffmpeg","-v","error","-y","-f","image2pipe","-c:v","mjpeg",
        "-framerate","15","-i","pipe:0","-i","guide.wav","-vf","ass=guide.ass,fps=30",
        "-c:v","libx264","-preset","fast","-crf","20","-pix_fmt","yuv420p","-c:a","aac",
        "-af","loudnorm=I=-16:TP=-1.5:LRA=10","-ar","48000","-b:a","128k","-movflags","+faststart",
        str(temp)],cwd=WORK,stdin=subprocess.PIPE)
    try:
        for path in frames:
            proc.stdin.write(path.read_bytes())
    finally:
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Animatic encoding failed")
    streams=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(temp)]))["streams"]
    v,a=streams
    assert (v["width"],v["height"],v["avg_frame_rate"],int(v["nb_frames"]))==(540,960,"30/1",1650)
    assert a["codec_name"]=="aac" and all(abs(float(s["duration"])-55)<.001 for s in streams)
    temp.replace(destination)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("sound","assemble"))
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True,parents=True)
    (sound if args.step=="sound" else assemble)()
