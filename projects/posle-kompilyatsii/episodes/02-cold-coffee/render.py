"""Render episode 2 from the project library and the recorded Google AI dialogue."""
import json, math, subprocess, tempfile
from functools import lru_cache
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt
from scipy.ndimage import gaussian_filter1d
from PIL import Image,ImageDraw,ImageFont,ImageOps

HERE=Path(__file__).resolve().parent
LIB=HERE.parents[1]/'library'
DL=Path.home()/'Downloads'
FPS=24
RATE=24000
BLOCK=RATE//FPS
SIZE=(1080,1920)
words=json.loads((HERE/'dialogue.json').read_text(encoding='utf-8-sig'))
# Original take in/out points. Cut at pauses to preserve the cadence of the actors.
cuts=[[(.18,.81),(1.05,2.31),(2.41,4.29)],[(.18,2.34)],[(.20,2.48)],[(.20,1.30)],
      [(.18,1.27),(1.52,3.26)],[(.17,1.47)],[(.13,1.63),(2.28,3.06),(3.63,4.94)],
      [(.26,1.46)],[(.08,1.31),(1.82,2.94)],[(.19,.67),(1.11,2.33),(2.61,3.52)]]
holds=[.15,.12,.17,.19,.15,.13,.33,1.50,.29,1.45]
subs=[[(0,'Астра, составь план,'),(2.40,'как перестать всё планировать.')],
      [(0,'А что ты хотел сделать'),(1.70,'прямо сейчас?')],
      [(0,'Кофе выпить.'),(1.57,'Пока горячий.')],[(0,'Возьми кружку.')],
      [(0,'Погоди.'),(.93,'Это первый пункт'),(2.49,'или подготовка?')],
      [(0,'Ты это записываешь?')],[(0,'Уже девять пунктов.'),(2.30,'Десятый — выпить кофе.')],
      [(0,'Ну так пей.')],[(0,'Холодный.'),(1.83,'Как его разогреть?')],[(0,'Тебе ответ'),(2.55,'или план?')]]
@lru_cache(None)
def asset(key):
    for folder in (LIB,DL):
        if not folder.exists():continue
        hits=list(folder.rglob('*'+key+'*.mp4')) if folder==LIB else list(folder.glob('*'+key+'*.mp4'))
        if hits:return hits[0]
    raise FileNotFoundError(key)
def photo(name,key):
    p=LIB/'flow-2026-12-06/stills'/(name+'.jpg')
    return Image.open(p if p.exists() else next(DL.glob('*'+key+'*.jpg'))).convert('RGB')
def fit(im):return ImageOps.fit(im,SIZE,method=Image.Resampling.LANCZOS)
astra=fit(photo('astra-on-keyboard','24u1we'))
original=photo('host-holding-coffee','u3a9hq')
# Insert on the cup and hands, photographed at 1536 pixels across.
w,h=original.size
coffee=fit(original.crop((int(w*.07),int(h*.485),int(w*.77),int(h*.88))))
def lens(im,z,x=.50,y=.53):
    k=1-1/z;w,h=im.size
    return im.resize(SIZE,Image.Resampling.LANCZOS,box=(w*k*x,h*k*y,w-w*k*(1-x),h-h*k*(1-y)))
def squeeze(im,cx,cy,rx,ry,radius,ratio):
    rect=(cx-rx,cy-ry,cx+rx+1,cy+ry+1)
    src=np.asarray(im.crop(rect));yy,xx=np.mgrid[-ry:ry+1,-rx:rx+1]
    core=radius*(1-(1-ratio)*np.clip(1.12*(1-abs(xx/rx)**3),0,1))
    dist=abs(yy);remap=np.where(dist<core,dist*radius/core,radius+(dist-core)*(ry-radius)/(ry-core))
    sy=np.clip(ry+np.sign(yy)*remap,0,2*ry);low=sy.astype(int);frac=(sy-low)[:,:,None]
    im.paste(Image.fromarray(np.uint8(src[low,xx+rx]*(1-frac)+src[np.minimum(low+1,2*ry),xx+rx]*frac)),rect[:2])
def astra_frame(i,j,n,en):
    im=astra.copy()
    # Pixel centres on a 1080p fit of the keyboard photograph.
    squeeze(im,540,1126,40,43,21,.11+.89*en)
    blink=max(0.,1-abs(j/FPS-({1:1.55,3:.51,5:.96,7:.87,9:.98}[i]))/.115)
    if blink>.02:
        for x,y in [(472,1056),(591,1045)]:squeeze(im,x,y,40,51,28,max(.08,1-blink))
    return lens(im,1.025+.024*j/max(1,n)+(0.075 if i==9 else 0),.5,.57)
@lru_cache(None)
def chip(text,is_astra):
    fontfile='C:/Windows/Fonts/segoeuib.ttf'
    for sz in range(63,39,-1):
        f=ImageFont.truetype(fontfile,sz)
        if f.getlength(text)<=895:break
    box=Image.new('RGBA',(math.ceil(f.getlength(text))+64,98))
    d=ImageDraw.Draw(box);d.rounded_rectangle((0,0,box.width-1,97),28,fill=(16,25,26,237))
    d.text((box.width/2,45),text,font=f,anchor='mm',fill='#a4e7ce' if is_astra else '#fff0d9')
    return box
def take(i):
    raw,r=sf.read(HERE/'audio'/f'{i:02}.wav')
    assert r==RATE
    pieces=[];times=[]
    for a,b in cuts[i]:
        start,end=round(a*r),round(b*r);seg=raw[start:end].copy()
        fade=np.linspace(0,1,100);seg[:100]*=fade;seg[-100:]*=fade[::-1]
        pieces.append(seg);times.extend((np.arange(start,end)/r)[::BLOCK])
    line=np.concatenate(pieces);n=math.ceil((len(line)/r+holds[i])*FPS)
    e=line[np.abs(line)>.012]
    line=np.tanh(line*min(4.5,.116/max(.02,np.sqrt(np.mean(e*e)))))
    padded=np.pad(line,(0,n*BLOCK-len(line)))
    energy=np.sqrt(np.mean(padded.reshape(n,BLOCK)**2,axis=1));energy=gaussian_filter1d(np.clip((energy-.008)/max(.04,np.quantile(energy,.85)),0,1)**.68,.64)
    def stamp(j):
        seconds=(j+.5)/FPS
        for a,b in cuts[i]:
            if seconds<b-a:return a+seconds
            seconds-=b-a
        return cuts[i][-1][1] if seconds<.13 else None
    return padded,energy,[stamp(j) for j in range(n)]
# Each tuple starts a shot at a time relative to that line.
shots=[
 [(0,'89e9cd00',.05),(1.92,'b625bcb9',.35)],
 [(0,'astra',0)],
 [(0,'8882a444',.20)],
 [(0,'astra',0)],
 [(0,'381ab328',.30),(1.10,'442f4199',.72)],
 [(0,'astra',0)],
 [(0,'442f4199',2.10),(1.45,'b912d07e',.82)],
 [(0,'astra',0),(.90,'0ae49b8f',.75)],
 [(0,'0ae49b8f',2.83),(.97,'coffee',0)],
 [(0,'astra',0),(2.64,'eaa1b65d',1.38)]]
def clip_frames(key,ss,n):
    cmd=['ffmpeg','-loglevel','error','-ss',str(ss),'-i',str(asset(key)),'-an','-vf','fps=24,tpad=stop_mode=clone:stop_duration=0.25','-frames:v',str(n),'-pix_fmt','rgb24','-f','rawvideo','-']
    p=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    try:
        for _ in range(n):
            data=p.stdout.read(1080*1920*3)
            if len(data)!=1080*1920*3:raise RuntimeError('Shot ended early: '+key)
            yield Image.frombytes('RGB',SIZE,data)
    finally:
        p.stdout.close();code=p.wait()
    if code:raise RuntimeError('Decode failed: '+key)
def mix_audio(parts):
    voice=np.concatenate([p[0] for p in parts]);rng=np.random.default_rng(42)
    bed=sosfilt(butter(2,[65,900],btype='bandpass',fs=RATE,output='sos'),rng.normal(0,.0013,len(voice)))
    mix=voice+bed;starts=np.cumsum([0]+[len(p[0]) for p in parts[:-1]])
    def paper(i,t,sec,gain,peaks):
        u=np.arange(round(sec*RATE))/RATE
        grain=sosfilt(butter(3,[1100,7400],btype='bandpass',fs=RATE,output='sos'),rng.normal(0,1,len(u)))
        envelope=sum(np.exp(-((u-a)/w)**2) for a,w in peaks)
        a=starts[i]+round(t*RATE);length=min(len(u),len(mix)-a)
        mix[a:a+length]+=gain*(envelope*grain)[:length]
    paper(4,2.10,.44,.014,[(.10,.04),(.24,.07)])
    paper(9,3.01,.92,.032,[(.13,.05),(.26,.08),(.44,.035),(.53,.06),(.70,.07)])
    return np.stack((mix,mix),axis=1)
def render():
    parts=[take(i) for i in range(len(words))]
    out=HERE/'reel-02.mp4';montage=[];offset=0
    with tempfile.TemporaryDirectory() as temp:
        wav=Path(temp)/'mix.wav';sf.write(wav,mix_audio(parts),RATE,subtype='PCM_24')
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-i',str(wav),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-preset','fast','-threads','6','-crf','13','-af','loudnorm=I=-16:LRA=8:TP=-1.3','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',str(out)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for i,(_,energy,times) in enumerate(parts):
                n=len(times)
                for k,(at,key,ss) in enumerate(shots[i]):
                    first=round(at*FPS);end=round(shots[i][k+1][0]*FPS) if k+1<len(shots[i]) else n
                    montage.append({'line':i,'start_frame':offset+first,'end_frame_exclusive':offset+end,'asset':key,'source_in':ss})
                    source=clip_frames(key,ss,end-first) if key not in ('coffee','astra') else None
                    for j in range(first,end):
                        frame=next(source) if source else astra_frame(i,j,n,energy[j]) if key=='astra' else lens(coffee,1+.037*j/n,.42,.52)
                        t=times[j]
                        if t is not None:
                            label=next(s for when,s in reversed(subs[i]) if t>=when)
                            ch=chip(label,words[i][0]=='gpt');frame.paste(ch,((1080-ch.width)//2,1467),ch)
                        proc.stdin.write(frame.tobytes())
                    if source:next(source,None)
                offset+=n;print(i,offset,flush=True)
        finally:proc.stdin.close()
        if proc.wait():raise RuntimeError('Encode failed')
    (HERE/'montage.json').write_text(json.dumps({'fps':FPS,'frames':offset,'shots':montage},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':render()
