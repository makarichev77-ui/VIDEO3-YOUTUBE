"""Performance edit. Source intervals and captions are in original take seconds."""
import io,json,math,subprocess as sp,sys,tempfile
from pathlib import Path
from functools import lru_cache
import numpy as np
import soundfile as sf
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter,sosfilt
from PIL import Image,ImageOps

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import render as library
FPS=24;RATE=24000;BLOCK=RATE//FPS
cuts=[[(.12,.91),(1.51,2.69),(3.39,5.30)],[(.18,3.32)],[(.13,.68),(.96,2.05),(2.47,3.39)],[(.10,1.35)],
      [(.10,.99),(1.81,4.79)],[(.26,2.33)],[(0,1.65),(2.06,3.08),(3.20,4.23)],[(0,1.48)],
      [(0,1.02),(1.36,2.78)],[(0,2.24),(2.43,3.19)]]
tail=[.035,.035,.06,.035,.05,.035,.13,1.15,.12,1.52]
subs=[[(0,'Астра, составь план,'),(3.36,'как перестать всё планировать.')],[(0,'А что ты хотел сделать'),(1.95,'прямо сейчас?')],
      [(0,'Кофе выпить.'),(2.44,'Пока горячий.')],[(0,'Возьми кружку.')],
      [(0,'Погоди.'),(1.79,'Это первый пункт'),(3.69,'или подготовка?')],[(0,'Ты это записываешь?')],
      [(0,'Уже девять пунктов.'),(2.04,'Десятый — выпить кофе.')],[(0,'Ну так пей.')],
      [(0,'Холодный.'),(1.34,'Как его разогреть?')],[(0,'Тебе ответ'),(1.43,'или план?')]]
def take(i):
    raw,r=sf.read(HERE/'audio'/f'{i:02}.wav')
    assert r==RATE
    samples=[];stamps=[]
    for a,b in cuts[i]:
        lo,hi=round(a*r),round(b*r);seg=raw[lo:hi].copy()
        fade=np.linspace(0,1,80);seg[:80]*=fade;seg[-80:]*=fade[::-1]
        samples.append(seg);stamps.append(np.arange(lo,hi)/r)
    line=np.concatenate(samples);time=np.concatenate(stamps)
    length=len(line);n=math.ceil((length/r+tail[i])*FPS)
    e=np.sqrt(np.mean(line[:length//240*240].reshape(-1,240)**2,axis=1))
    gain=np.clip(.133/max(.01,np.percentile(e[e>.008],76)),.60,4.4)
    line=np.pad(np.tanh(line*gain*.91)/.91,(0,n*BLOCK-length))
    rms=np.sqrt(np.mean(line.reshape(n,BLOCK)**2,axis=1))
    energy=gaussian_filter1d(np.clip((rms-.006)/max(.04,np.quantile(rms,.85)),0,1)**.70,.57)
    t=[time[min(j*BLOCK+BLOCK//2,length-1)] if j*BLOCK<length+RATE*.06 else None for j in range(n)]
    return dict(audio=line,energy=energy,times=t,spoken=length/r)
parts=[take(i) for i in range(10)]
starts=np.cumsum([0]+[len(p['times']) for p in parts]).tolist()
def at(i,t):return starts[i]+round(t*FPS)
sip=at(7,.71)
last=at(9,parts[9]['spoken']+.04)
# Each native clip runs once forward for the complete shot including across voice cues.
plan=[(0,'89e9cd00',.05),(at(0,1.95),'b625bcb9',.23),(at(1,0),'wide',0),(at(2,0),'8882a444',.10),
      (at(3,0),'close',0),(at(4,0),'381ab328',.30),(at(4,1.74),'a58ab5bb',.3),
      (at(5,0),'wide',0),(at(6,0),'442f4199',1.33),(at(6,1.75),'b912d07e',.87),
      (at(7,0),'close',0),(sip,'0ae49b8f',.57),(at(8,.96),'cup',0),
      (at(9,0),'close',0),(last,'eaa1b65d',1.45)]
shots=[dict(start=a,end=plan[n+1][0] if n+1<len(plan) else starts[-1],asset=k,source_in=s) for n,(a,k,s) in enumerate(plan)]
def premix():
    x=np.concatenate([p['audio'] for p in parts]);rng=np.random.default_rng(42)
    x+=sosfilt(butter(2,[80,850],btype='bandpass',fs=RATE,output='sos'),rng.normal(0,.0013,len(x)))
    def rustle(t,d,g,events):
        u=np.arange(round(d*RATE))/RATE
        grain=sosfilt(butter(3,[1000,6900],btype='bandpass',fs=RATE,output='sos'),rng.normal(0,1,len(u)))
        envelope=sum(np.exp(-((u-a)/w)**2) for a,w in events)
        idx=round(t*RATE);length=min(len(u),len(x)-idx)
        x[idx:idx+length]+=g*(grain*envelope)[:length]
    rustle(starts[6]/FPS+.70,.49,.013,[(.1,.05),(.26,.06)])
    rustle(last/FPS+.18,1.12,.034,[(.12,.06),(.29,.04),(.43,.075),(.61,.04),(.82,.09)])
    return np.stack((x,x),axis=1)
@lru_cache(None)
def close():
    p=library.asset('babf26c3')
    img=sp.check_output(['ffmpeg','-v','error','-ss','0.25','-i',str(p),'-frames:v','1','-c:v','png','-f','image2pipe','-'])
    return Image.open(io.BytesIO(img)).convert('RGB')
def face(mode,i,j,global_j,en):
    is_close=mode=='close'
    im=(close() if is_close else library.astra).copy()
    loc=(532,1134,101,83,36) if is_close else (540,1126,40,43,21)
    library.squeeze(im,*loc,.10+.91*en)
    eyes=[(398,962,98,120,65),(680,974,98,120,65)] if is_close else [(472,1056,40,51,28),(591,1045,40,51,28)]
    t=j/FPS
    bl=max(0.,1-abs(t-{1:.81,3:.44,5:1.55,7:.54,9:1.08}[i])/.117)
    if bl and not is_close:
        for eye in eyes:library.squeeze(im,*eye,max(.33,1-bl))
    # Smooth ease, avoiding a crop reset at the syllable boundaries.
    p=j/max(1,len(parts[i]['times'])-1);ease=p*p*(3-2*p)
    zoom=(1.006 if is_close else 1.02) + .025*ease + (.045 if i==9 else 0)
    return library.lens(im,zoom,.50,.53)
def decode(key,ss,n):
    p=library.asset(key)
    cmd=['ffmpeg','-v','error','-ss',f'{ss:.8f}','-i',str(p),'-map','0:v','-fps_mode','passthrough','-frames:v',str(n),'-f','rawvideo','-pix_fmt','rgb24','-']
    pr=sp.Popen(cmd,stdout=sp.PIPE)
    try:
        for _ in range(n):
            data=pr.stdout.read(1080*1920*3)
            if len(data)!=1080*1920*3:raise ValueError(f'Shot too short: {key}, {ss=}, {n=}')
            yield Image.frombytes('RGB',(1080,1920),data)
    finally:
        pr.stdout.close()
        if pr.wait():raise RuntimeError('Clip decode failed')
def render():
    out=HERE/'reel-02-performance.mp4'
    with tempfile.TemporaryDirectory() as temp:
        wav=Path(temp)/'mix.wav';sf.write(wav,premix(),RATE,subtype='PCM_24')
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-i',str(wav),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-preset','medium','-threads','6','-crf','17','-maxrate','4800k','-bufsize','6300k','-g','48','-keyint_min','12','-af','loudnorm=I=-16:LRA=8:TP=-1.5','-c:a','aac','-b:a','160k','-ar','48000','-t',f'{starts[-1]/FPS:.8f}','-movflags','+faststart',str(out)]
        pr=sp.Popen(cmd,stdin=sp.PIPE)
        try:
            for sh in shots:
                a,b,k,ss=sh['start'],sh['end'],sh['asset'],sh['source_in']
                seq=None if k in ('wide','close','cup') else decode(k,ss,b-a)
                for f in range(a,b):
                    i=int(np.searchsorted(starts,f,side='right')-1);j=f-starts[i]
                    if seq:img=next(seq)
                    elif k=='cup':img=library.lens(library.coffee,1.025+.015*(f-a)/(b-a),.47,.53)
                    else:img=face(k,i,j,f,parts[i]['energy'][j])
                    t=parts[i]['times'][j]
                    if t is not None:
                        s=next(s for when,s in reversed(subs[i]) if t>=when)
                        ch=library.chip(s,i in (1,3,5,7,9));img.paste(ch,((1080-ch.width)//2,1467),ch)
                    pr.stdin.write(img.tobytes())
                if seq:next(seq,None)
                print(b,k,flush=True)
        finally:pr.stdin.close()
        if pr.wait():raise RuntimeError('Export failed')
    (HERE/'montage.json').write_text(json.dumps({'fps':FPS,'frames':starts[-1],'shots':shots,'voice_starts':starts[:-1]},indent=2),encoding='utf-8')
if __name__=='__main__':render()
