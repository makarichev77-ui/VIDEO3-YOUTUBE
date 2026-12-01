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
from PIL import Image, ImageOps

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
        blend = min(1.,(frame-shot["first"]+1)/5,(shot["last"]-frame+1)/6)
        if blend < 1:
            with Image.open(src) as original:
                plate = Image.blend(original.convert("RGB").resize(SIZE),plate,blend*blend*(3-2*blend))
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
        t=np.arange(int(rate*.47))/rate
        noise=rng.normal(0,1,len(t))
        soft=np.convolve(noise,np.ones(10)/10,mode="same")
        if kind=="flutter":
            signal=soft*sum(np.exp(-((t-at)/.026)**2) for at in (.045,.15,.25))
        elif kind=="wire":
            signal=(np.sin(2*np.pi*148*t)+.25*np.sin(2*np.pi*398*t))*np.exp(-13*t)
        elif kind=="case":
            signal=(soft+.35*np.sin(2*np.pi*620*t))*(np.exp(-95*t)+.62*np.exp(-((t-.054)/.009)**2))
        else:
            signal=(soft+.18*np.sin(2*np.pi*102*t))*np.exp(-19*t)
        signal*=np.minimum(1,t/.004)*np.minimum(1,(t[-1]-t)/.014)
        signal*=.041/max(.05,np.max(np.abs(signal)))
        start=round((shot["first"]-1)*rate/FPS)
        mix[start:start+len(t)] += signal[:,None]*np.array([.88,1.0])
    with wave.open(str(output),"wb") as wav:
        wav.setparams((2,2,rate,0,"NONE","not compressed"))
        wav.writeframes(np.rint(np.clip(mix,-.99,.99)*32767).astype("<i2").tobytes())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work",type=Path,default=ROOT/"out/ep02_cast_v2")
    parser.add_argument("--output",type=Path,default=ROOT/"out/episode_02_final.mp4")
    args=parser.parse_args()
    work=args.work.resolve()
    output=args.output.resolve()
    shots=json.loads((ROOT/"handoff/ep02_inserts.json").read_text(encoding="utf-8"))
    plan=json.loads((ROOT/"handoff/ep02_workprint.json").read_text(encoding="utf-8"))
    count=plan["seconds"]*plan["fps"]
    with tempfile.TemporaryDirectory(dir=work,prefix="ep02_edit_") as tmp:
        tmp=Path(tmp)
        active=make_frames(work/"frames",tmp,shots,count)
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
