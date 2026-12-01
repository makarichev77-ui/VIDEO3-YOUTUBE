"""Cut the four original stills into the live animation and keep the dialogue timeline continuous."""
import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageDraw

from assemble_ep02_preview import ROOT, assemble

SIZE = (1080, 1920)
FPS = 30


def source_photo(path):
    try:
        with Image.open(path) as source:
            source.load()
            photo = ImageOps.exif_transpose(source).convert("RGB")
            if min(photo.size) < 400:
                raise ValueError("insufficient resolution")
    except (OSError, ValueError) as error:
        print(f"Keeping the animated shot in place of {path.name}: {error}")
        return None
    # A gentle lift in cool shadows and warm high mids keeps the practical lamps alive.
    channels = photo.split()
    def tone(k, v):
        t = v/255
        lift = (2.5, 2.8, 4.5)[k]*(1-t)**3
        amber = (4.0, 1.2, -2.0)[k]*math.sin(math.pi*t)
        return round(max(0,min(255, v+lift+amber)))
    return Image.merge("RGB",[ch.point([tone(k,v) for v in range(256)]) for k,ch in enumerate(channels)])


def still_frame(photo, shot, frame):
    t = (frame-shot["first"])/(shot["last"]-shot["first"])
    ease = t*t*(3-2*t)
    travel = .64*t+.36*ease
    z0,z1 = shot["zoom"]
    zoom = z0+(z1-z0)*travel
    w,h = photo.size
    cropw = min(w,h*SIZE[0]/SIZE[1])/zoom
    croph = cropw*SIZE[1]/SIZE[0]
    a,b = shot["focus"]
    # Focus is expressed in source coordinates, not in the amount of overscan.
    cx = (a[0]+(b[0]-a[0])*travel)*w + 1.7*math.sin(5.3*t)
    cy = (a[1]+(b[1]-a[1])*travel)*h + 2.1*math.sin(4.2*t+.8)
    x = min(w-cropw,max(0,cx-cropw/2))
    y = min(h-croph,max(0,cy-croph/2))
    resampled = photo.resize(SIZE,Image.Resampling.BICUBIC,box=(x,y,x+cropw,min(h,y+croph)))
    # Fine, reproducible luminance grain changes every exposure.
    rng = np.random.default_rng(19002+frame)
    grain = rng.integers(-2,3,(SIZE[1],SIZE[0],1),dtype=np.int16)
    return Image.fromarray(np.clip(np.asarray(resampled,dtype=np.int16)+grain,0,255).astype(np.uint8))


def make_frames(source,destination,shots,count):
    active = {}
    for shot in shots:
        photo=source_photo(ROOT/"assets/ep02/inserts"/shot["file"])
        if photo is not None:
            active[shot["key"]]=photo
    for frame in range(1,count+1):
        src = source/f"frame_{frame:04d}.jpg"
        dst = destination/src.name
        shot = next((s for s in shots if s["first"]<=frame<=s["last"] and s["key"] in active),None)
        if shot is None:
            try:
                os.link(src,dst)
            except OSError:
                shutil.copyfile(src,dst)
            continue
        plate = still_frame(active[shot["key"]],shot,frame)
        entry=shot["entry"]
        length={"left":8,"right":11,"bottom":9,"top":7}[entry]
        since=frame-shot["first"]+1
        to_cut=shot["last"]-frame
        if since<length or to_cut<4:
            with Image.open(src) as original:
                scene=original.convert("RGB").resize(SIZE)
            if since<length:
                t=since/length
                remaining=(1-t)**2.4
                dx=round(({"left":-1,"right":1}.get(entry,0))*SIZE[0]*remaining)
                dy=round(({"top":-1,"bottom":1}.get(entry,0))*SIZE[1]*remaining)
                layer=scene.copy()
                layer.paste(plate,(dx,dy))
                mask=Image.new("L",SIZE,0)
                ImageDraw.Draw(mask).rectangle((dx,dy,dx+SIZE[0]-1,dy+SIZE[1]-1),fill=255)
                plate=Image.composite(layer,scene,mask.filter(ImageFilter.GaussianBlur(6)))
            else:
                plate=Image.blend(scene,plate,(to_cut+1)/5)
        plate.save(dst,quality=96,subsampling=0)
    return active.keys()


def add_accents(source,output,shots,active):
    with wave.open(str(source),"rb") as wav:
        if (wav.getsampwidth(),wav.getnchannels(),wav.getframerate()) != (2,2,48000):
            raise ValueError("The scene mix must be stereo PCM16 at 48 kHz.")
        rate=wav.getframerate()
        mix=np.frombuffer(wav.readframes(wav.getnframes()),dtype="<i2").reshape(-1,2).astype(float)/32768
    rng=np.random.default_rng(1999)
    for shot in shots:
        if shot["key"] not in active:
            continue
        kind=shot["sound"]
        if kind=="street":
            continue
        if kind=="telephone":
            # A thin, distant handset answering the pigeon gag, after the reveal.
            t=np.arange(int(rate*2.18))/rate
            envelope=np.zeros_like(t)
            for onset,length in ((.23,.38),(1.76,.36)):
                local=t-onset
                envelope+=np.clip(local/.012,0,1)*np.clip((length-local)/.03,0,1)
            signal=(np.sin(2*np.pi*425*t)+.34*np.sin(2*np.pi*850*t)+.12*np.sin(2*np.pi*1275*t))*envelope
            gain=.121
        else:
            t=np.arange(int(rate*.12))/rate
            noise=rng.normal(0,1,len(t))
            signal=np.convolve(noise,np.ones(7)/7,"same")*(np.exp(-110*t)+.45*np.exp(-((t-.036)/.007)**2))
            signal*=np.minimum(1,t/.002)
            gain=.023
        signal*=gain/max(.05,np.max(np.abs(signal)))
        start=round((shot["first"]+9)/FPS*rate)
        mix[start:start+len(t)] += signal[:,None]*np.array([.88,1.0])
    with wave.open(str(output),"wb") as wav:
        wav.setparams((2,2,rate,0,"NONE","not compressed"))
        wav.writeframes(np.rint(np.clip(mix,-.99,.99)*32767).astype("<i2").tobytes())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work",type=Path,default=ROOT/"out/ep02_master")
    parser.add_argument("--frames",type=Path,help="Rendered frames directory; defaults to frames inside the work directory")
    parser.add_argument("--output",type=Path,default=ROOT/"out/episode_02_final.mp4")
    args=parser.parse_args()
    work=args.work.resolve()
    output=args.output.resolve()
    shots=json.loads((ROOT/"handoff/ep02_inserts.json").read_text(encoding="utf-8"))
    plan=json.loads((ROOT/"handoff/ep02_workprint.json").read_text(encoding="utf-8"))
    count=plan["seconds"]*plan["fps"]
    with tempfile.TemporaryDirectory(dir=work,prefix="ep02_edit_") as tmp:
        tmp=Path(tmp)
        active=make_frames(args.frames.resolve() if args.frames else work/"frames",tmp,shots,count)
        add_accents(work/"guide_mix.wav",tmp/"final_mix.wav",shots,active)
        assemble(work,output,tmp,tmp/"final_mix.wav",release=True)
    review=ROOT/"assets/previews/final_ep02"
    review.mkdir(parents=True,exist_ok=True)
    for shot in shots:
        frame=(shot["first"]+shot["last"])//2
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(output),"-vf",f"select=eq(n\\,{frame-1})",
                        "-frames:v","1","-q:v","2",str(review/f"{shot['key']}_{frame:04d}.jpg")],check=True)
    print("Photo plans used: "+", ".join(active))


if __name__=="__main__":
    main()
