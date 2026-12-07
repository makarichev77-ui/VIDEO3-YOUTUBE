"""Extended edit of episode 4, with a staged panic and a complete closing exchange."""
import argparse, json, math, subprocess as sp, sys, tempfile
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, sosfilt
import soundfile as sf

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import director as original

BASE=original.base
FPS,RATE,BLOCK,SIZE=60,24000,400,(1080,1920)
NEW=json.loads((HERE/'new-lines.json').read_text(encoding='utf-8-sig'))
EDIT=[
    ('new-00',[(.18,.43),(.63,2.77),(2.93,4.35),(5.00,7.92)],.19,
     [(0,'Сколько глупых вопросов'),(2.90,'выдержит Астра?'),(4.90,'Проверю на одной котлете.')]),
    (0,None,.24,None),
    (1,None,.20,None),
    (2,None,.28,None),
    (None,[],3.42,[]),
    ('new-01',[(0,1.56)],.09,[(0,'А теперь на полном серьёзе.')]),
    (4,None,.25,None),
    (5,None,.28,None),
    (6,None,.37,None),
    (7,None,.26,None),
    (None,[],1.65,[]),
    ('new-02',[(0,1.31),(1.54,3.67)],.29,[(0,'Держи свой лимит.'),(1.50,'Ноль вопросов до завтра.')]),
    ('new-03',[(0,.72),(.87,1.84)],.24,[(0,'Ладно.'),(.84,'Съем сидя.')]),
    ('new-04',[(0,.80),(1.14,2.27)],1.05,[(0,'Вот.'),(1.11,'Уже прогресс.')]),
]

def take(record):
    id,windows,hold,captions=record
    if id is None:
        count=round(hold*FPS)
        return dict(audio=np.zeros(count*BLOCK),times=[None]*count,energy=np.zeros(count),captions=[],role='',text='')
    if isinstance(id,int):
        role,text=original.WORDS[id]
        windows=original.EDITS['takes'][id][0]
        captions=original.CAPTIONS[id]
        path=HERE.parent/'audio'/f'{id:02}.wav'
    else:
        role,text=NEW[int(id[-2:])]
        path=HERE/'audio'/f'{id}.wav'
    assert ' '.join(text for _,text in captions)==text,(id,captions,text)
    audio,sr=sf.read(path)
    assert sr==RATE and audio.ndim==1
    chunks=[];times=[]
    for a,b in windows:
        lo,hi=round(a*RATE),round(b*RATE)
        span=audio[lo:hi].copy()
        fade=np.linspace(0,1,100);span[:100]*=fade;span[-100:]*=fade[::-1]
        chunks.append(span);times.append(np.arange(lo,lo+len(span))/RATE)
    x=np.concatenate(chunks);marks=np.concatenate(times);n=len(x)
    active=x[np.abs(x)>.012]
    x=np.tanh(x*min(4.0,.13/max(.01,np.sqrt(np.mean(active**2)))))
    count=math.ceil((n/RATE+hold)*FPS)
    padded=np.pad(x,(0,count*BLOCK-n))
    rms=np.sqrt(np.mean(padded.reshape(count,BLOCK)**2,axis=1))
    energy=gaussian_filter1d(np.clip((rms-.007)/max(.046,np.quantile(rms,.86)),0,1)**.7,1.0)
    markers=[float(marks[min(j*BLOCK+BLOCK//2,n-1)]) if j*BLOCK<n+RATE*.11 else None for j in range(count)]
    return dict(audio=padded,times=markers,energy=energy,captions=captions,role=role,text=text)

@lru_cache(None)
def cutlet():
    path=HERE/'cutlet.png'
    return ImageOps.fit(Image.open(path).convert('RGB'),SIZE,method=Image.Resampling.LANCZOS)
@lru_cache(None)
def title():
    layer=Image.new('RGBA',SIZE);d=ImageDraw.Draw(layer)
    d.rounded_rectangle((70,185,1010,432),35,fill=(16,25,26,238),outline=(156,216,195,102),width=2)
    d.text((111,213),'Сколько глупых вопросов',font=BASE.font(59),fill='#fff2dd')
    d.text((111,305),'выдержит Астра?',font=BASE.font(73),fill='#a4e7ce')
    return layer
def plate(progress,opening):
    # The first move is a shallow approach. The closing insert drifts back.
    imm=cutlet()
    ease=progress*progress*(3-2*progress)
    zoom=(1.017+.073*ease) if opening else (1.13-.068*ease)
    half=(1080/zoom/2,1920/zoom/2)
    cx=540+(12-24*ease)*(zoom-1)/.13;cy=960+55*(zoom-1)/.13
    shot=imm.resize(SIZE,Image.Resampling.LANCZOS,box=(cx-half[0],cy-half[1],cx+half[0],cy+half[1]))
    if opening:shot.paste(title(),mask=title().getchannel('A'))
    return shot

@lru_cache(None)
def followup_screen():
    img=original.screen('third').copy()
    draw=ImageDraw.Draw(img)
    draw.rectangle((50,132,944,205),fill='#152328')
    draw.text((61,147),'А если на одной ноге?',font=BASE.font(35,False),fill='#9ab9ae')
    return img

def place_ui(img,t,mode):
    if mode!='third':return original.insert(img,t,mode)
    zoom,left,top=1.36,119,320
    img=img.resize(SIZE,Image.Resampling.LANCZOS,box=(left,top,left+1080/zoom,top+1920/zoom))
    dest=(BASE.screen_quad(t)-(left,top))*zoom
    transform=BASE.homography(dest,[(0,0),(1000,0),(1000,620),(0,620)])
    overlay=followup_screen().transform(SIZE,Image.Transform.PERSPECTIVE,transform,Image.Resampling.BICUBIC)
    img.paste(overlay,mask=overlay.getchannel('A'))
    return img

def sync_astra(img,energy):
    return original.articulate(img,energy)

def compose_audio(lines,starts):
    voice=np.concatenate([line['audio'] for line in lines])
    rng=np.random.default_rng(16)
    air=sosfilt(butter(2,[80,790],btype='bandpass',fs=RATE,output='sos'),rng.normal(0,.00115,len(voice)))
    music=np.zeros((len(voice),2))
    cues={}
    def add(target,t,signal,pan=0):
        pos=round(t*RATE);length=min(len(signal),len(target)-pos)
        target[pos:pos+length,0]+=signal[:length]*np.sqrt(.5*(1-pan))
        target[pos:pos+length,1]+=signal[:length]*np.sqrt(.5*(1+pan))
    def note(t,n,g,pan,decay=.135):
        phase=np.arange(round(.52*RATE))/RATE
        freq=440.*2**((n-69)/12)
        signal=(np.sin(2*np.pi*freq*phase)+.35*np.sin(4*np.pi*freq*phase+.3)*np.exp(-22*phase)
                +.18*np.sin(6*np.pi*freq*phase+.6)*np.exp(-34*phase))
        env=np.minimum(1,phase*230)*np.exp(-phase/decay)*np.clip((.52-phase)/.035,0,1)
        add(music,t,signal*env*g,pan)
    def motif(t,step,g,shift=0):
        for j,key in enumerate((62,65,57)):
            note(t+j*step,key+shift,g,(-.23,.16,-.05)[j])
        note(t+.03,50+shift,g*.42,0,.24)
    def sec(i):return starts[i]/FPS
    cues['intro']=.12
    motif(.12,.22,.036)
    motif(sec(3)+.14,.20,.030)
    cues['panic']=sec(4)
    for j in range(3):
        motif(sec(4)+.09+j*.91,.15,.049+j*.009,j*2)
    motif(sec(8)+.02,.124,.038,-12)
    cutoff=round((sec(8)+.56)*RATE);fade=round(.048*RATE)
    music[cutoff:cutoff+fade]*=np.linspace(1,0,fade)[:,None]
    music[cutoff+fade:]=0
    cues['music_cuts']=cutoff/RATE
    cues['ending']=sec(13)+2.05
    motif(cues['ending'],.18,.027)
    duck=np.repeat(1-.48*np.concatenate([line['energy'] for line in lines]),BLOCK)
    music*=duck[:,None]
    mix=music+(voice+air)[:,None]
    def tap(t,g,frequency):
        x=np.arange(round(.19*RATE))/RATE
        grain=sosfilt(butter(2,[170,1300],btype='bandpass',fs=RATE,output='sos'),rng.normal(0,1,len(x)))
        envelope=np.minimum(1,x*850)*np.exp(-x*39)
        tone=np.sin(2*np.pi*frequency*x)
        add(mix,t,g*envelope*(.7*tone+.36*grain),-.13)
    for t,g,f in [(sec(4)+.26,.027,185),(sec(4)+1.62,.029,175),(sec(4)+2.12,.032,148),
                  (sec(4)+2.76,.046,129),(sec(10)+.02,.039,139),(sec(12)+1.71,.031,135)]:
        tap(t,g,f)
    return mix,cues,music

def render(library,out):
    takes=[take(e) for e in EDIT]
    starts=np.cumsum([0]+[len(p['times']) for p in takes]).tolist()
    def at(i,t=0):return starts[i]+round(t*FPS)
    n=starts[-1]
    pool=library/'60fps'
    slow='slow/over-astra-shoulder-5ef09e44-speed65.mp4'
    # No angle shows an uncomposited face of the laptop display.
    plan=[
      (0,'plate',0,'opening'),
      (at(0,2.25),'83400e60',.49,''),
      (at(1),'dbafb68a',.26,'first'),
      (at(1,2.44),'89e9cd00',.10,''),
      (at(2),'5ef09e44',.51,'slow'),
      (at(3),'381ab328',.29,''),
      (at(4),'b110ebca',.26,'panic'),
      (at(4,1.32),'e6a57b92',.76,'panic'),
      (at(5),'d50469a7',.23,''),
      (at(6),'89e9cd00',1.18,''),
      (at(6,1.42),'dbafb68a',.48,'third'),
      (at(7),'451969e0',1.22,''),
      (at(8),'dbafb68a',1.13,'ask'),
      (at(9),'b110ebca',.43,'fury'),
      (at(10),'dbafb68a',.62,'limit'),
      (at(11),'b89157b4',.16,'ruling'),
      (at(11,2.34),'5ef09e44',2.45,'slow'),
      (at(12),'fa50e133',1.09,''),
      (at(13),'plate',0,'closing'),
      (at(13,1.80),'e2664f7b',1.59,''),
    ]
    @lru_cache(None)
    def asset(key,mode):
        if mode=='slow':return pool/slow
        paths=list(pool.glob('flow-*/**/*'+key+'*.mp4'))
        if len(paths)!=1:raise FileNotFoundError(f'{key}: {paths}')
        return paths[0]
    shots=[]
    for i,(start,key,ss,mode) in enumerate(plan):
        end=plan[i+1][0] if i+1<len(plan) else n
        if key!='plate':
            count=int(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames',
                                       '-of','csv=p=0',str(asset(key,mode))]))
            if not (start<end and round(ss*FPS)+end-start<=count-1):raise ValueError((start,end,key,ss,count))
        shots.append(dict(start=start,end=end,asset=key,source_in=ss,mode=mode))
    mix,sound,music=compose_audio(takes,starts)
    assert not music[starts[9]*BLOCK:starts[13]*BLOCK].any()
    print('Voice starts',[round(v/FPS,2) for v in starts],'music',sound,flush=True)
    with tempfile.TemporaryDirectory() as work:
        wav=Path(work)/'mix.wav';sf.write(wav,mix,RATE,subtype='PCM_24')
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','60','-i','-','-i',str(wav),
             '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
             '-c:v','libx264','-preset','veryfast','-threads','6','-crf','18','-maxrate','5700k','-bufsize','8400k','-g','120',
             '-af','loudnorm=I=-16:LRA=8:TP=-1.5','-c:a','aac','-b:a','160k','-ar','48000',
             '-t',f'{n/FPS:.8f}','-movflags','+faststart',str(out)]
        pr=sp.Popen(cmd,stdin=sp.PIPE)
        try:
            for sh in shots:
                a,b,k,ss,mode=(sh[j] for j in ('start','end','asset','source_in','mode'))
                seq=(plate(j/max(1,b-a-1),mode=='opening') for j in range(b-a)) if k=='plate' else BASE.decode(asset(k,mode),ss,b-a,False)
                for j,img in enumerate(seq):
                    f=a+j;i=bisect_right(starts,f)-1;index=f-starts[i]
                    if mode in ('fury','ruling'):
                        if mode=='fury':
                            img=img.resize(SIZE,Image.Resampling.LANCZOS,box=(47,82,1033,1835))
                        img=sync_astra(img,takes[i]['energy'][index])
                    if mode in ('first','third','ask','limit'):img=place_ui(img,ss+j/FPS,mode)
                    t=takes[i]['times'][index]
                    if t is not None and mode!='opening':
                        label=next(s for when,s in reversed(takes[i]['captions']) if t>=when)
                        ch=BASE.caption(label,takes[i]['role']=='gpt')
                        img.paste(ch,((1080-ch.width)//2,1467),ch)
                    pr.stdin.write(img.tobytes())
                print(b,k,mode,flush=True)
        finally:
            pr.stdin.close();status=pr.wait()
        if status:raise RuntimeError('Encode failed')
    meta=dict(fps=FPS,frames=n,starts=starts[:-1],sound=sound,shots=shots)
    (HERE/'montage.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (HERE/'dialogue.json').write_text(json.dumps([[l['role'],l['text']] for l in takes if l['text']],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--library',type=Path,default=HERE.parents[2]/'library')
    p.add_argument('--out',type=Path,default=HERE/'reel-04-extended.mp4')
    args=p.parse_args();render(args.library,args.out)
