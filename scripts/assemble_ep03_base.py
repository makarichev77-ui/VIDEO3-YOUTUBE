"""Mix the recorded voices, derive mouth cues and encode episode three."""
import argparse
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
from ep03_photo_edit import Cutaways, repair_exposure
from mix_ep02_preview import RATE, decode, guide_text, place, stamp

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "handoff/ep03_blocking.json").read_text("utf8"))
WORK = ROOT / "out/ep03_base"


def sound():
    cues = PLAN["dialogue"]
    takes = ROOT / "assets/ep03/voices"
    mix = np.zeros(RATE * PLAN["seconds"])
    # Production accents sit below the dialogue.
    click = decode(ROOT/"audio/sfx/sfx_cassette_pencil.wav")[:round(.085*RATE)].copy()
    click *= np.hanning(len(click)) * .030 / max(.05, np.max(abs(click)))
    place(mix,click,42.89,1)
    # Two strikes of the same school bell, with a natural metallic decay.
    t=np.arange(round(2.45*RATE))/RATE
    bell=np.zeros_like(t)
    for hz,level,decay in ((764,.8,2.7),(1208,.34,3.8),(1872,.22,4.7),(2671,.13,6.2),(3099,.07,7.3)):
        bell+=level*np.sin(2*np.pi*hz*t)*np.exp(-decay*t)
    bell*=np.minimum(1,t/.004)*np.minimum(1,(t[-1]-t)/.12)
    at=PLAN["next_episode"]["school_bell"]
    place(mix,bell,at,.040)
    place(mix,bell,at+.41,.026)
    place(mix,click,68.42,.4)
    lips = {}
    captions = []
    intro = PLAN["prologue"]
    lead = intro["seconds"]
    opening = np.zeros(RATE * lead)
    for i, cue in enumerate([*cues, intro]):
        is_intro = i == len(cues)
        start, end = cue["start"], cue["end"]
        take = takes / ("hook.wav" if is_intro else f"line_{i:02}.wav")
        filters = "highpass=f=65"
        if cue["speaker"]=="tape":
            filters += ",highpass=f=155,lowpass=f=4600"
        raw=decode(take,filters)
        active=np.flatnonzero(abs(raw)>.006)
        if not len(active):
            raise ValueError(f"Silent take {i}")
        speech=raw[max(0,active[0]-960):active[-1]+1440].copy()
        if len(speech)>round((end-start)*RATE):
            # Shorten only genuine silent pauses; preserve consonants, pitch and speed.
            hop=480
            blocks=speech[:len(speech)//hop*hop].reshape(-1,hop)
            short_gap = is_intro or i == 8
            quiet=np.sqrt((blocks**2).mean(axis=1))<(.007 if short_gap else .003)
            edges=np.diff(np.r_[False,quiet,False].astype(int))
            keep=np.ones(len(speech),dtype=bool)
            for left,right in zip(np.flatnonzero(edges==1),np.flatnonzero(edges==-1)):
                hold = 9 if short_gap else 16
                if right-left>(24 if short_gap else 43):
                    keep[(left+hold)*hop:(right-hold)*hop]=False
            speech=speech[keep]
        if len(speech)>RATE*(end-start+.02):
            raise ValueError(f"Give cue {i} more space: {len(speech)/RATE:.2f} seconds")
        speech[:240]*=np.linspace(0,1,240)
        speech[-480:]*=np.linspace(1,0,480)
        frames=speech[:len(speech)//960*960].reshape(-1,960)
        rms=np.sqrt((frames**2).mean(axis=1))
        level=np.median(rms[rms>max(.004,rms.max()*.12)])
        speech*=min(.103/max(.005,level),.83/max(.01,abs(speech).max()))
        if is_intro:
            place(opening, speech, start, 1)
            continue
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
    with wave.open(str(WORK/"guide.wav"),"wb") as w:
        w.setparams((1,2,RATE,0,"NONE","not compressed"))
        w.writeframes((np.clip(mix,-.97,.97)*32767).astype("<i2").tobytes())
    with wave.open(str(WORK/"release.wav"),"wb") as w:
        w.setparams((1,2,RATE,0,"NONE","not compressed"))
        both = np.concatenate((opening,mix))
        w.writeframes((np.clip(both,-.97,.97)*32767).astype("<i2").tobytes())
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
    lines = [f"Dialogue: 0,{stamp(a+lead)},{stamp(b+lead)},Line,,0,0,0,,{s}" for a,b,s in captions]
    lines.append(r"Dialogue: 1,0:00:05.10,0:00:08.70,Line,,0,0,0,,{\an7\pos(30,53)\fad(160,280)\fs16\c&HAADEFA&}ЭХО СПАЛЬНЫХ РАЙОНОВ  /  03\N{\fs30\c&HF0F7FF&}Очередь за хлебом")
    lines.append(r"Dialogue: 1,0:00:15.00,0:00:17.53,Line,,0,0,0,,{\an7\pos(29,60)\fad(90,100)\fs17\c&HEFF5ED&}2026  /  ВОСПОМИНАНИЕ САНЬКИ")
    cut = intro["cassette_frames"]/PLAN["fps"]
    for a,b,year,caption in ((0,cut,"2026",intro["first_caption"]),
                             (cut,lead,"1999",intro["second_caption"])):
        lines.append(f"Dialogue: 0,{stamp(a+.03)},{stamp(b-.03)},Line,,0,0,0,,{guide_text(caption)}")
        style=r"{\an7\pos(30,53)\fad(70,50)\fs22\c&HAADEFA&}"
        lines.append(f"Dialogue: 1,{stamp(a+.01)},{stamp(b-.02)},Line,,0,0,0,,{style}{year}")
    next_ep=PLAN["next_episode"]
    card=r"{\an8\pos(270,78)\fad(320,0)\fs17\bord1.4\c&HAADEFA&}"
    card+=f'ДАЛЬШЕ   /   СЕРИЯ {next_ep["number"]}'+r"\N{\fs30\c&HF0F7FF&}"+next_ep["title"]
    lines.append(f'Dialogue: 1,{stamp(lead+next_ep["title_start"])},{stamp(lead+PLAN["seconds"])},Line,,0,0,0,,{card}')
    (WORK/"guide.ass").write_text(header+"\n".join(lines)+"\n", encoding="utf8")


def assemble():
    # Render and encode each numbered exposure exactly once.
    frames = [WORK/"release_frames"/f"f_{i:04}.jpg" for i in range(1,PLAN["fps"]*PLAN["seconds"]+1)]
    if not all(p.is_file() for p in frames):
        raise ValueError("Incomplete animatic render")
    cutaways = Cutaways(ROOT / "assets/ep03/inserts", PLAN["photo_cuts"])
    intro = PLAN["prologue"]
    cover = Cutaways(ROOT/"assets/nanobanana/ep01/inserts", [dict(photo="insert_01_forbidden_cassette.png",
        frames=[1,intro["cassette_frames"]], start_view=[1.29,.49,.62], end_view=[1.66,.52,.70], blend_frames=[0,0])])
    extra = intro["seconds"] * PLAN["fps"]
    destination = ROOT / "out/episode_03_final.mp4"
    temp = WORK/"encode.mp4"
    finish = ("curves=master='0/0.015 .22/.16 .53/.54 .82/.86 1/.98':"
              "red='0/.012 .30/.29 .74/.78 1/.99':blue='0/.044 .28/.30 .75/.72 1/.95',"
              "eq=saturation=1.09,vignette=PI/8,ass=guide.ass")
    proc = subprocess.Popen(["ffmpeg","-v","error","-y","-f","image2pipe","-c:v","mjpeg",
        "-framerate","30","-i","pipe:0","-i","release.wav","-vf",finish,
        "-c:v","libx264","-preset","fast","-crf","19","-pix_fmt","yuv420p","-c:a","aac",
        "-af","volume=1.49,alimiter=limit=0.76:level=0:latency=1","-ar","48000","-b:a","192k","-movflags","+faststart",
        str(temp)],cwd=WORK,stdin=subprocess.PIPE)
    try:
        for frame in range(1,extra+1):
            if frame<=intro["cassette_frames"]:
                data=cover.exposure(frame,None)
            else:
                data=(WORK/"hook_frames"/f'f_{frame-intro["cassette_frames"]:04}.jpg').read_bytes()
            proc.stdin.write(data)
        for frame, path in enumerate(frames, start=1):
            detail=PLAN["repair_detail"]
            if detail["frames"][0] <= frame <= detail["frames"][1]:
                proc.stdin.write(repair_exposure(detail,frame,frames))
            else:
                proc.stdin.write(cutaways.exposure(frame, path))
    finally:
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Episode encoding failed")
    streams=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(temp)]))["streams"]
    v,a=streams
    assert (v["width"],v["height"],v["avg_frame_rate"],int(v["nb_frames"]))==(1080,1920,"30/1",len(frames)+extra)
    assert a["codec_name"]=="aac" and all(abs(float(s["duration"])-(PLAN["seconds"]+intro["seconds"]))<.001 for s in streams)
    temp.replace(destination)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("sound","assemble"))
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True,parents=True)
    (sound if args.step=="sound" else assemble)()
