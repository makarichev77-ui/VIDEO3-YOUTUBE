"""Mix dialogue, build the insert edit, and encode the 9:16 episode draft."""
import argparse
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
from mix_ep02_preview import RATE, decode, guide_text, place, stamp

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "out/ep04_work"
ASSETS = ROOT / "assets/ep04"
PLAN = json.loads((ROOT / "handoff/ep04_edit.json").read_text("utf8"))
FPS = PLAN["fps"]
TOTAL = PLAN["seconds"] * FPS
MASTER = ROOT / "out/episode_04_draft.mp4"
PREVIEWS = ROOT / "assets/previews/ep04"


def narration(i, duration):
    raw = decode(ASSETS / f"voices/line_{i:02}.wav", "highpass=f=68")
    activity = np.flatnonzero(abs(raw)>.006)
    raw = raw[max(0,activity[0]-720):activity[-1]+1080].copy()
    if len(raw) > duration*RATE:
        hop = 480
        rms = np.sqrt((raw[:len(raw)//hop*hop].reshape(-1,hop)**2).mean(axis=1))
        edges = np.diff(np.r_[False,rms<.004,False].astype(int))
        parts = np.ones(len(raw),dtype=bool)
        for a,b in zip(np.flatnonzero(edges==1),np.flatnonzero(edges==-1)):
            if b-a>28:
                parts[(a+9)*hop:(b-9)*hop] = False
        raw=raw[parts]
    if len(raw)>round(duration*RATE):
        raise ValueError(f"Line {i}: {len(raw)/RATE:.2f} seconds, window {duration:.2f}")
    raw[:192] *= np.linspace(0,1,192)
    raw[-320:] *= np.linspace(1,0,320)
    blocks = raw[:len(raw)//960*960].reshape(-1,960)
    rms = np.sqrt((blocks**2).mean(axis=1))
    gain = min(.109 / np.median(rms[rms>max(.004,.14*rms.max())]), .80 / np.max(abs(raw)))
    return raw * gain


def sound():
    WORK.mkdir(parents=True,exist_ok=True)
    mix = np.zeros(PLAN["seconds"] * RATE)
    captions = []
    lips = {speaker: np.zeros((TOTAL, 2)) for speaker in {line[2] for line in PLAN["dialogue"]}}
    for i, (start,end,speaker,text) in enumerate(PLAN["dialogue"]):
        take = narration(i,end-start)
        place(mix,take,start,1)
        stride = RATE//FPS
        offset = round(start*RATE)
        first = offset//stride
        last = min(TOTAL,(offset+len(take)+stride-1)//stride)
        local=np.zeros((last-first)*stride)
        at=offset-first*stride
        local[at:at+len(take)]=take
        chunks=local.reshape(-1,stride)
        energy=np.sqrt(np.mean(chunks**2,axis=1))
        smooth=np.convolve(np.pad(energy,1),(0.22,0.56,0.22),mode="valid")
        shape=np.where(energy>.010,np.clip(.10+6.6*smooth,.16,1.),0.)
        lips[speaker][first:last,0]=shape
        lips[speaker][first:last,1]=.25*shape
        captions.append((start,min(end,start+len(take)/RATE+.22),guide_text(text)))
    # Short physical accents. Keep the sustained background silent under the speech.
    for effect,when,level,maximum in (
        ("sfx_garage_clank.wav",.12,.022,.28),
        ("sfx_window_jar.wav",7.01,.018,.16),
        ("sfx_garage_clank.wav",(1091-1)/FPS,.018,.13),
        ("sfx_cassette_pencil.wav",51.70,.037,.25)):
        wavelet=decode(ROOT/"audio/sfx"/effect,"highpass=f=165,lowpass=f=6600")[:round(RATE*maximum)].copy()
        wavelet*=np.hanning(len(wavelet))/max(.05,np.max(abs(wavelet)))
        place(mix,wavelet,when,level)
    rng=np.random.default_rng(404)
    for i,frame in enumerate((1049,1061,1074,1088,1099,1111,1122,1134,1147)):
        t=np.arange(round(.138*RATE))/RATE
        grain=np.convolve(rng.normal(0,1,len(t)),np.full(18,1/18),mode="same")
        sole=.36*np.sin(2*np.pi*(79+5*(i%2))*t)*np.exp(-40*t)+grain*np.exp(-30*t)
        place(mix,sole*np.minimum(1,t/.005)*np.minimum(1,(.138-t)/.020),
              (frame-1)/FPS,.068*(1-.38*max(0,(i-5)/3)))
    with wave.open(str(WORK/"mix.wav"),"wb") as stream:
        stream.setparams((1,2,RATE,0,"NONE","not compressed"))
        stream.writeframes((np.clip(mix,-.97,.97)*32767).astype("<i2").tobytes())
    (WORK/"mouth.json").write_text(json.dumps({role: [[frame,round(a,4),round(b,4)]
        for frame,(a,b) in enumerate(values,1)] for role,values in lips.items()}),"utf8")
    header="""[Script Info]
ScriptType: v4.00+
PlayResX: 540
PlayResY: 960
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Line,Arial,26,&H00FCF6EC,&H00FFFFFF,&H002A1910,&H80251E18,-1,0,0,0,100,100,0,0,1,2.0,0.5,2,29,30,106,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines=[f"Dialogue: 0,{stamp(a)},{stamp(b)},Line,,0,0,0,,{words}" for a,b,words in captions]
    lines.append(r"Dialogue: 1,0:00:00.13,0:00:03.57,Line,,0,0,0,,{\an7\pos(30,53)\fad(130,250)\fs17\c&HAADEFA&}ЭХО СПАЛЬНЫХ РАЙОНОВ  /  04\N{\fs31\c&HF0F7FF&}Поиски карандаша")
    (WORK/"subs.ass").write_text(header+"\n".join(lines)+"\n","utf8")


def cuts():
    return [dict(photo=name,frames=[first,last],start_view=start,end_view=end,blend_frames=blend)
            for name,first,last,start,end,blend in PLAN["cuts"]]


def assemble():
    timeline=Cutaways(ASSETS/"inserts",cuts())
    raw=[WORK/"frames"/f"f_{i:04}.jpg" for i in range(1,TOTAL+1)]
    if not all(p.is_file() for p in raw):
        raise FileNotFoundError("Render the full frame sequence before assembling.")
    temp=WORK/"encode.mp4"
    color=("curves=master='0/.012 .23/.192 .56/.578 1/.98':red='0/.004 .40/.36 .80/.83 1/1':"
           "blue='0/.029 .36/.39 .77/.74 1/.96',eq=saturation=1.08,"
           "noise=alls=4:allf=t+u,vignette=PI/9,ass=subs.ass")
    with subprocess.Popen(["ffmpeg","-v","error","-y","-f","image2pipe","-c:v","mjpeg",
                           "-framerate",str(FPS),"-i","pipe:0","-i","mix.wav","-vf",color,
                           "-c:v","libx264","-preset","fast","-crf","20","-pix_fmt","yuv420p",
                           "-af","volume=1.39,alimiter=limit=.77:level=0:latency=1",
                           "-c:a","aac","-b:a","176k","-movflags","+faststart",str(temp)],
                          cwd=WORK,stdin=subprocess.PIPE) as encoder:
        for i,path in enumerate(raw,1):
            encoder.stdin.write(timeline.exposure(i,path))
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Episode encode failed")
    temp.replace(MASTER)


def review_boards():
    try:
        font=ImageFont.truetype("arial.ttf",17)
    except OSError:
        font=ImageFont.truetype("DejaVuSans.ttf",17)
    def board(name,items,columns):
        width,height=226,402
        result=Image.new("RGB",(columns*width,((len(items)+columns-1)//columns)*(height+31)),"#202633")
        draw=ImageDraw.Draw(result)
        for i,(still,label) in enumerate(items):
            left=(i%columns)*width
            top=(i//columns)*(height+31)
            with Image.open(still) as photo:
                result.paste(photo.convert("RGB").resize((width,height),Image.Resampling.LANCZOS),(left,top))
            draw.text((left+7,top+height+5),label,font=font,fill="#f3dec7")
        result.save(PREVIEWS/name,quality=92)

    shots=[(44,"01_carousel","Карусель"),(444,"02_school","Вован в окне"),
           (661,"03_drafting_desk","Чертёж и карандаш"),(843,"04_crt","Телевизор в классе"),
           (1157,"05_corridor","Дверь из коридора"),(1584,"06_cassette","Кассета"),
           (1127,"07_vovan_exit","Шаг через порог"),(1322,"08_sanka_whisper","Санька решается")]
    plates=[]
    for frame,slug,label in shots:
        path=PREVIEWS/f"blender_{slug}.jpg"
        with Image.open(WORK/"frames"/f"f_{frame:04}.jpg") as raw:
            raw.resize((432,768),Image.Resampling.LANCZOS).save(path,quality=94)
        plates.append((path,label))
    board("blender_review.jpg",plates,4)
    titles=("Карусель","Мелки","Карандаш","ЭЛТ в окне","Вид с крыши")
    board("inserts_review.jpg",[(PREVIEWS/(Path(c["photo"]).stem+".jpg"),t)
                                 for c,t in zip(cuts(),titles,strict=True)],5)
    beats=[(385,"Взгляд из двора"),(449,"Отец у окна"),(529,"За чертежом"),(1008,"Разговор с учительницей"),
           (1034,"Ответный взгляд"),(1067,"Разворот к двери"),(1094,"Ладонь на ручке"),(1128,"Выход в коридор")]
    images=[]
    for frame,label in beats:
        path=WORK/f"continuity_{frame}.jpg"
        subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{(frame-1)/FPS:.8f}","-i",str(MASTER),
                        "-frames:v","1","-vf","scale=432:768",str(path)],check=True)
        images.append((path,label))
    board("classroom_continuity.jpg",images,4)


def review():
    PREVIEWS.mkdir(parents=True,exist_ok=True)
    report=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(MASTER)]))
    v,a=report["streams"]
    assert (v["codec_name"],v["width"],v["height"],v["avg_frame_rate"],int(v["nb_frames"]))==("h264",1080,1920,"30/1",TOTAL)
    assert a["codec_name"]=="aac" and a["sample_rate"]=="48000"
    assert all(abs(float(s["duration"])-PLAN["seconds"])<.001 for s in (v,a))
    decode_final=["ffmpeg","-nostdin","-xerror","-v","error","-i",str(MASTER)]
    gray=subprocess.check_output([*decode_final,"-an","-vf","scale=108:192,format=gray","-f","rawvideo","-"])
    images=np.frombuffer(gray,np.uint8).reshape((TOTAL,192,108))
    repeats=int(np.all(images[1:]==images[:-1],axis=(1,2)).sum())
    black=int((images.max(axis=(1,2))<28).sum())
    stamps=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
                                              "frame=best_effort_timestamp_time","-of","json",str(MASTER)]))["frames"]
    pts=np.array([float(entry["best_effort_timestamp_time"]) for entry in stamps])
    assert np.allclose(pts,np.arange(TOTAL)/FPS,atol=.000002,rtol=0) and repeats==black==0
    stats=subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",str(MASTER),"-vn","-af","ebur128=peak=true",
                          "-f","null","-"],capture_output=True,check=True).stderr.decode("utf8",errors="replace")
    summary=stats.rsplit("Summary:",1)[-1]
    lufs=float(re.search(r"I:\s+(-?[\d.]+) LUFS",summary)[1])
    peak=float(re.search(r"Peak:\s+(-?[\d.]+) dBFS",summary)[1])
    assert -20<lufs<-14 and peak<-.5
    with wave.open(str(WORK/"mix.wav"),"rb") as stream:
        mix=np.frombuffer(stream.readframes(stream.getnframes()),"<i2")
    audio=subprocess.check_output([*decode_final,"-vn","-ac","1","-ar",str(RATE),"-f","f32le","-"])
    audio=np.frombuffer(audio,"<f4")
    correlation=[]
    for start,end,_,_ in PLAN["dialogue"]:
        i,j=round(start*RATE),round(end*RATE)
        correlation.append(float(np.corrcoef(mix[i:j],audio[i:j])[0,1]))
    assert min(correlation)>.95
    stills={}
    for cut in cuts():
        name=cut["photo"]
        frame=sum(cut["frames"])//2
        path=PREVIEWS/(Path(name).stem+".jpg")
        subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{(frame-1)/FPS:.7f}","-i",str(MASTER),
                        "-frames:v","1","-vf","scale=540:960",str(path)],check=True)
        # Compare the same camera movement before and after the encode.
        expected=Cutaways(ASSETS/"inserts",[cut]).exposure(frame,None)
        with Image.open(io.BytesIO(expected)) as reference, Image.open(path) as output:
            box=np.s_[42:137,9:99]
            ref=np.asarray(reference.convert("L").resize((108,192)))[box]
            actual=np.asarray(output.convert("L").resize((108,192)))[box]
            score=float(np.corrcoef(ref.ravel(),actual.ravel())[0,1])
            assert score>.91, (name,score)
        stills[name]={"frame":frame,"score":round(score,4)}
    review_boards()
    with MASTER.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    result={"duration_seconds":PLAN["seconds"],"fps":FPS,"width":1080,"height":1920,"frames":TOTAL,
            "repeated_frames":repeats,"black_frames":black,"audio":"AAC 48 kHz mono","integrated_lufs":lufs,
            "true_peak_dbtp":peak,"voice_cues":len(correlation),"min_audio_correlation":round(min(correlation),4),
            "photo_cutaways":stills,"sha256":digest}
    lip_report=WORK/"lips_check.json"
    if lip_report.is_file():
        lip_sync=json.loads(lip_report.read_text("utf8"))
        if lip_sync["frames_checked"]==TOTAL:
            result["blender_lip_sync"]=lip_sync
    staging=WORK/"staging_check.json"
    if staging.exists():result["staging"]=json.loads(staging.read_text("utf8"))
    (ROOT/"handoff/ep04_master_review.json").write_text(json.dumps(result,indent=2)+"\n","utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step",choices=("sound","assemble","review"))
    {"sound":sound,"assemble":assemble,"review":review}[parser.parse_args().step]()
