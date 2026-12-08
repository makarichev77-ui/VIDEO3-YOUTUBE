"""Cut the two extended audio masters with the project's moving 60 fps library."""
from bisect import bisect_right
from functools import lru_cache
from fractions import Fraction
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import label
import subprocess as sp
import tempfile

import director_cut as dc

# Record frame-accurate edit points, source in-points and the action covered by each shot.
WEB = [
    (0,"host",.22), (2.85,"83400e60",.12), (8.367,"chair",.11),
    (11.98,"4324c3a1",5.04), (15.98,"host",.44), (18.967,"astra",.17),
    (22.267,"4a47da96",.08), (25.867,"4324c3a1",9.27), (30.517,"master",0),
    (35.383,"astra",.012), (39.267,"381ab328",.10), (42.7,"reverse",0),
    (46.617,"host",.54), (49.167,"astra",.58), (52.217,"master",0)]
GYM = [
    (0,"4324c3a1",4.87), (3.45,"astra",.12), (5.167,"host",.92),
    (7.583,"master",0), (9.95,"astra",.35), (13.167,"host",1.84),
    (15.167,"screen",.20), (18.2,"host",.29), (21.533,"screen",.72),
    (23.967,"89e9cd00",.32), (27.017,"master",0), (34.75,"host",.77),
    (36.667,"reverse",.06), (40.317,"4324c3a1",7.0), (42.883,"astra",.11),
    (46.63,"10b2db58",.20)]
# At 34.75 the baked screen shot ends. The close-up starts from its native take.
IDS = {"chair":"44384500","screen":"dbafb68a","host":"c0edd31d","astra":"b89157b4",
       "reverse":"5ef09e44"}

def chair_view(frame,ui):
    # The camera pans past the open laptop. Trace the dark panel in the source
    # and keep the ongoing conversation inside the bezel during the cutaway.
    small=np.asarray(frame.resize((360,640)).convert("RGB"))
    box=small[257:367,55:250]
    mask=np.max(box,axis=2)<30
    groups,n=label(mask)
    sizes=np.bincount(groups.ravel())
    sizes[0]=0
    yy,xx=np.nonzero(groups==sizes.argmax())
    xx=xx+55
    yy=yy+257
    xy=np.stack((xx,yy),axis=1)
    quad=np.array([xy[np.argmin(xx+yy)],xy[np.argmax(xx-yy)],
                   xy[np.argmax(xx+yy)],xy[np.argmin(xx-yy)]],float)
    mid=quad.mean(axis=0)
    quad=(mid+(quad-mid)*.936)*3
    x0,y0=np.floor(quad.min(axis=0)-2).astype(int)
    x1,y1=np.ceil(quad.max(axis=0)+2).astype(int)
    coeff=dc.OLD5["homography"](quad-(x0,y0),[(0,0),(1000,0),(1000,620),(0,620)])
    projection=ui.transform((x1-x0,y1-y0),dc.Image.Transform.PERSPECTIVE,coeff,dc.Image.Resampling.BICUBIC)
    frame.paste(projection,(x0,y0),projection)
    return frame.resize(dc.SIZE,dc.Image.Resampling.BICUBIC,box=(270,480,1080,1920))

def inspect(file):
    return json.loads(sp.check_output(["ffprobe","-v","error","-select_streams","v:0",
        "-show_entries","stream=nb_frames,r_frame_rate,width,height","-of","json",str(file)]))["streams"][0]

def render(config, plan):
    root=dc.HERE/config["folder"]
    outdir=root/"native-cut"
    outdir.mkdir(exist_ok=True)
    master=root/"director"/("reel-"+root.name+"-cinema.mp4")
    out=outdir/("reel-"+root.name+"-native.mp4")
    clip,source=dc.assets(dc.OLD5["default_library"]())
    takes=dc.prepare(config)
    cues=[0]
    for take in takes:
        cues.append(cues[-1]+take.frames)
    meta=json.loads((root/"director"/"montage.json").read_text(encoding="utf-8-sig"))
    events=[(round(t*60),state) for state,t in meta["screen_states"].items()]
    chair=source("8882a444",2.80).crop((455,1270,1079,1918))
    @lru_cache(maxsize=12)
    def screen(state):
        return dc.make_projection(dc.web_screen(config,state,chair),"display")
    chair_chat={state:dc.web_screen(config,state,chair) for state in ("brief","price")} if config is dc.WEBSITE else {}
    originals=dc.OLD5["default_library"]()
    cards=[]
    for take in takes:
        pieces=dc.phrases(take.words)
        length=sum(max(1,len(x)) for x in pieces)
        count=0
        row=[]
        for piece in pieces:
            if piece:
                row.append((count/length*take.spoken/dc.RATE,dc.caption(piece,take.role=="gpt")))
            count+=max(1,len(piece))
        cards.append(row)
    title=dc.title_card(config["title"])
    report=[]
    master_frames=int(inspect(master)["nb_frames"])
    assert master_frames==cues[-1],(master_frames,cues[-1])
    with tempfile.TemporaryDirectory(prefix="astra-flowcut-") as tmp:
        partial=Path(tmp)/"video.mp4"
        encoder=sp.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r","60","-i","-",
            "-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuv420p","-color_primaries","bt709","-colorspace","bt709","-color_trc","bt709",
            "-c:v","libx264","-preset","veryfast","-threads","5","-crf","17","-g","120","-movflags","+faststart",str(partial)],stdin=sp.PIPE)
        try:
            for i,(time,kind,ss) in enumerate(plan):
                start=round(time*60)
                end=round(plan[i+1][0]*60) if i+1<len(plan) else cues[-1]
                name=IDS.get(kind,kind)
                if kind=="master":
                    for shot in meta["shots"]:
                        if start < round(shot["end"]*60) and end > round(shot["start"]*60):
                            if shot["view"] not in {"display","overhead","gym"}:
                                raise ValueError(f"Portrait in baked footage: {shot}")
                    filename=master
                    ss=start/60
                elif kind in ("chair","screen"):
                    filename=clip(name)
                else:
                    filename,=originals.glob(f"flow-*/**/*{name}*.mp4")
                fmt=inspect(filename)
                seconds=int(fmt["nb_frames"])/Fraction(fmt["r_frame_rate"])
                assert ss+(end-start)/60<=float(seconds)+.001,(filename,ss,end-start)
                report.append({"frames":[start,end],"source":filename.name,"source_in":ss,"moving_library":kind!="master",
                    "treatment":kind if kind in IDS else "as shot"})
                for k,frame in enumerate(dc.OLD5["decode"](filename,ss,end-start,fmt["r_frame_rate"]!="60/1")):
                    f=start+k
                    j=bisect_right(cues,f)-1
                    local=f-cues[j]
                    if kind!="master":
                        if kind=="screen":
                            state=next(s for t,s in reversed(events) if t<=f)
                            layer=screen(state)
                            frame.paste(layer,(0,0),layer)
                            frame=frame.resize(dc.SIZE,dc.Image.Resampling.BICUBIC,
                                box=(110,303,910,303+800*16/9))
                        elif kind=="chair":
                            state=next(s for t,s in reversed(events) if t<=f)
                            frame=chair_view(frame,chair_chat[state])
                        if f<114:
                            frame.paste(title,((1080-title.width)//2,238),title)
                        if cards[j] and local/60<takes[j].spoken/dc.RATE+.12:
                            card=next(c for t,c in reversed(cards[j]) if t<=local/60)
                            frame.paste(card,((1080-card.width)//2,1468),card)
                    encoder.stdin.write(frame.tobytes())
                print(f"{root.name} {time:.2f} {kind} done",flush=True)
        finally:
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("Encode failed")
        if int(inspect(partial)["nb_frames"])!=master_frames:
            raise ValueError("Incomplete frames")
        sp.run(["ffmpeg","-loglevel","error","-y","-i",str(partial),"-i",str(master),
                "-map","0:v","-map","1:a:0","-c","copy","-movflags","+faststart",str(out)],check=True)
    (outdir/"edit.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(out,flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("episode",choices=["05","06"])
    args=parser.parse_args()
    render(dc.WEBSITE,WEB) if args.episode=="05" else render(dc.MONEY,GYM)
