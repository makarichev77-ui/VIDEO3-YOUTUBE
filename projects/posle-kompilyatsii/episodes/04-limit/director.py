"""Cut Astra's limit scene with a recurring original motif and a continuous UI state."""
import argparse,json,math,subprocess as sp,sys,tempfile
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.signal import butter,sosfilt
from scipy.ndimage import gaussian_filter1d
import soundfile as sf

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'03-ok'))
import render as base

WORDS=json.loads((HERE/'dialogue.json').read_text(encoding='utf-8-sig'))
FPS=60
RATE=24000
BLOCK=RATE//FPS
SIZE=(1080,1920)
EDITS=json.loads((HERE/'edit.json').read_text(encoding='utf-8-sig'))
CAPTIONS=[
    [(0,'Астра, если съесть котлету стоя,'),(2.80,'это перекус?')],
    [(0,'Нет.'),(0.85,'Котлета не меняет статус,'),(2.74,'когда ты встаёшь.')],
    [(0,'А если на одной ноге?')],
    [(0,'Всё равно нет.')],
    [(0,'А если котлета'),(1.42,'со мной не согласна?')],
    [(0,'Нет.')],
    [(0,'А спроси у котлеты.')],
    [(0,'Всё.'),(0.85,'Достал, кожаный.')],
]

def line_audio(cue):
    audio,sr=sf.read(HERE/'audio'/f'{cue:02}.wav')
    if sr!=RATE or audio.ndim!=1:raise ValueError(f'Take {cue} is not mono 24 kHz.')
    windows,hold=EDITS['takes'][cue]
    blocks=[];marks=[]
    for a,b in windows:
        start,end=round(a*RATE),round(b*RATE)
        span=audio[start:end].copy()
        fade=np.linspace(0,1,100);span[:100]*=fade;span[-100:]*=fade[::-1]
        blocks.append(span);marks.append(np.arange(start,start+len(span))/RATE)
    x=np.concatenate(blocks);times=np.concatenate(marks);n=len(x)
    active=x[np.abs(x)>.012]
    x=np.tanh(x*min(4.0,.13/max(.01,np.sqrt(np.mean(active**2)))))
    frames=math.ceil((n/RATE+hold)*FPS)
    padded=np.pad(x,(0,frames*BLOCK-n))
    rms=np.sqrt(np.mean(padded.reshape(frames,BLOCK)**2,axis=1))
    energy=gaussian_filter1d(np.clip((rms-.007)/max(.046,np.quantile(rms,.86)),0,1)**.7,1.05)
    markers=[float(times[min(j*BLOCK+BLOCK//2,n-1)]) if j*BLOCK<n+RATE*.11 else None for j in range(frames)]
    return dict(audio=padded,times=markers,energy=energy,speech=n/RATE)

def music_track(length,starts,lines):
    """Three plucked notes recur at the next question, closer together each time."""
    bed=np.zeros((length,2),dtype=float)
    notes=[62,65,57]   # D, F, A
    def pluck(start,note,level,pan,decay):
        t=np.arange(round(.38*RATE))/RATE
        f=440*2**((note-69)/12)
        signal=(np.sin(2*np.pi*f*t)+.32*np.sin(4*np.pi*f*t+.4)*np.exp(-22*t)
                +.11*np.sin(6*np.pi*f*t+.7)*np.exp(-36*t))
        env=np.minimum(1,t*185)*np.exp(-t/decay)*np.clip((.38-t)/.03,0,1)
        idx=round(start*RATE);j=min(length,idx+len(t));g=level*(signal*env)[:j-idx]
        bed[idx:j,0]+=g*np.sqrt(.5*(1-pan))
        bed[idx:j,1]+=g*np.sqrt(.5*(1+pan))
    motif=[(.52,.25,0,.024),(starts[2]/FPS+.04,.205,0,.034),
           (starts[4]/FPS+.01,.145,0,.040),(starts[6]/FPS+.02,.11,-12,.043)]
    for start,step,shift,level in motif:
        for i,note in enumerate(notes):
            pluck(start+i*step,note+shift,level,(-.22,.16,-.09)[i],.10 if step>.2 else .075)
    voice=np.concatenate([line['energy'] for line in lines])
    duck=np.repeat(1-.48*voice,BLOCK)
    bed*=duck[:,None]
    stop=(starts[6]+round(.42*FPS))*BLOCK
    fade=round(.032*RATE);bed[stop:stop+fade]*=np.linspace(1,0,fade)[:,None];bed[stop+fade:]=0
    return bed,stop/FPS/BLOCK

def final_mix(lines,starts,limit):
    voice=np.concatenate([line['audio'] for line in lines])
    music,stop=music_track(len(voice),starts,lines)
    rng=np.random.default_rng(16)
    air=sosfilt(butter(2,[80,800],btype='bandpass',fs=RATE,output='sos'),rng.normal(0,.00115,len(voice)))
    mix=music+(voice+air)[:,None]
    # One soft system confirmation as the zero appears.
    t=np.arange(round(.22*RATE))/RATE
    hit=(np.sin(2*np.pi*122*t)+.54*np.sin(2*np.pi*244*t))*.026*np.minimum(1,t*160)*np.exp(-t*26)
    p=limit*BLOCK
    mix[p:p+len(t)]+=hit[:,None]
    return mix,stop

@lru_cache(None)
def screen(state):
    img=Image.new('RGBA',(1000,620),'#152328');d=ImageDraw.Draw(img)
    d.rectangle((0,0,999,107),fill='#24383c')
    d.text((54,34),'Астра',font=base.font(42),fill='#f2f6ec')
    d.text((742,44),'Чат GPT',font=base.font(27,False),fill='#aac6be')
    d.line((0,107,999,107),fill='#435d5d',width=2)
    if state=='limit':
        d.rounded_rectangle((56,142,944,563),26,fill='#302923',outline='#906c54',width=3)
        d.text((102,174),'Лимит включён',font=base.font(44),fill='#f1c394')
        d.text((100,245),'0 запросов',font=base.font(81),fill='#fff0d9')
        d.text((108,356),'До завтра',font=base.font(38),fill='#ffe4c5')
        d.text((108,457),'Подозрительная активность',font=base.font(35),fill='#e8be9f')
        d.text((108,501),'с котлетой',font=base.font(35),fill='#e8be9f')
    else:
        phases={
            'first':(['Если съесть котлету стоя,','это перекус?'],None),
            'third':(['А если котлета со мной','не согласна?'],'Всё равно нет.'),
            'ask':(['А спроси у котлеты.'],'Нет.'),
        }
        question,prior=phases[state]
        if prior:d.text((61,147),prior,font=base.font(35,False),fill='#9ab9ae')
        y=215 if prior else 176
        d.rounded_rectangle((58,y,943,y+len(question)*67+45),23,fill='#2c5050')
        for j,s in enumerate(question):
            d.text((89,y+18+j*67),s,font=base.font(49),fill='#fff2dd')
        d.rounded_rectangle((56,486,946,567),20,outline='#506b69',width=2)
        d.text((83,505),'Спроси Астру',font=base.font(36,False),fill='#a8bbb8')
    return img
def insert(img,t,state):
    z=1.36;left,top=119,320
    img=img.resize(SIZE,Image.Resampling.LANCZOS,box=(left,top,left+1080/z,top+1920/z))
    dest=(base.screen_quad(t)-(left,top))*z
    transform=base.homography(dest,[(0,0),(1000,0),(1000,620),(0,620)])
    overlay=screen(state).transform(SIZE,Image.Transform.PERSPECTIVE,transform,Image.Resampling.BICUBIC)
    img.paste(overlay,mask=overlay.getchannel('A'))
    return img
def articulate(img,energy):
    # The expressive Flow shot carries the gesture. Retiming touches the mouth area only.
    roi=(405,1000,676,1220)
    patch=np.asarray(img.crop(roi));r,g,b=[p.astype(np.int16) for p in patch.transpose(2,0,1)]
    y,x=np.where((g<70)&(r<94)&(b<70)&(g-r<12))
    if len(x)<20:return img
    cx=int(np.median(x))+roi[0];cy=int(np.median(y))+roi[1]
    rect=(cx-91,cy-64,cx+92,cy+65)
    pixel=np.asarray(img.crop(rect))
    yy,xx=np.mgrid[-64:65,-91:92]
    half=26
    core=half*(1-(1-(.24+.77*energy))*np.clip(1.13*(1-abs(xx/91)**3),0,1))
    dist=abs(yy);src=np.where(dist<core,dist*half/core,half+(dist-core)*(64-half)/(64-core))
    sy=np.clip(64+np.sign(yy)*src,0,128);lo=sy.astype(int);weight=(sy-lo)[:,:,None]
    sample=pixel[lo,xx+91]*(1-weight)+pixel[np.minimum(lo+1,128),xx+91]*weight
    img.paste(Image.fromarray(sample.astype(np.uint8)),rect[:2])
    return img

def render(library,out):
    lines=[line_audio(i) for i in range(len(WORDS))]
    starts=np.cumsum([0]+[len(line['times']) for line in lines]).tolist()
    def at(i,s=0):return starts[i]+round(s*FPS)
    library=library/'60fps'
    fury=at(7)
    limit=at(7,lines[7]['speech']+.08)
    total=starts[-1]
    plan=[
      (0,'dbafb68a',.26,'first'),
      (at(0,2.38),'89e9cd00',.09,''),
      (at(1),'5ef09e44',.54,'slow'),
      (at(2),'381ab328',.29,''),
      (at(3),'d50469a7',.96,''),
      (at(4),'89e9cd00',1.18,''),
      (at(4,1.41),'dbafb68a',.48,'third'),
      (at(5),'451969e0',1.37,''),
      (at(6),'dbafb68a',1.13,'ask'),
      (fury,'b110ebca',.23,'fury'),
      (limit,'dbafb68a',.52,'limit'),
    ]
    def asset(key,mode):
        if mode=='slow':return library/'slow/over-astra-shoulder-5ef09e44-speed65.mp4'
        files=list(library.glob('flow-*/**/*'+key+'*.mp4'))
        if len(files)!=1:raise FileNotFoundError(f'{key}: {files}')
        return files[0]
    shots=[]
    for i,(a,k,ss,mode) in enumerate(plan):
        b=plan[i+1][0] if i+1<len(plan) else total
        p=asset(k,mode)
        count=int(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(p)]))
        if not (a<b and round(ss*FPS)+b-a<=count-1):raise ValueError((a,b,k,ss,count))
        shots.append(dict(start=a,end=b,asset=k,source_in=ss,mode=mode))
    print('Voice starts', [round(x/FPS,3) for x in starts], 'limit', round(limit/FPS,3),flush=True)
    with tempfile.TemporaryDirectory() as work:
        wav=Path(work)/'mix.wav'
        mixed,music_stop=final_mix(lines,starts,limit)
        sf.write(wav,mixed,RATE,subtype='PCM_24')
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','60','-i','-','-i',str(wav),
             '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
             '-c:v','libx264','-preset','veryfast','-threads','6','-crf','18','-maxrate','5700k','-bufsize','8400k','-g','120',
             '-af','loudnorm=I=-16:LRA=8:TP=-1.5','-c:a','aac','-b:a','160k','-ar','48000',
             '-t',f'{total/FPS:.8f}','-movflags','+faststart',str(out)]
        pr=sp.Popen(cmd,stdin=sp.PIPE)
        try:
            for sh in shots:
                a,b,k,ss,mode=(sh[n] for n in ('start','end','asset','source_in','mode'))
                for j,img in enumerate(base.decode(asset(k,mode),ss,b-a,False)):
                    frame=a+j;i=bisect_right(starts,frame)-1;index=frame-starts[i]
                    if mode=='fury':img=articulate(img,lines[i]['energy'][index])
                    if mode in ('first','third','ask','limit'):img=insert(img,ss+j/FPS,mode)
                    now=lines[i]['times'][index]
                    if now is not None and frame<limit:
                        s=next(line for when,line in reversed(CAPTIONS[i]) if now>=when)
                        ch=base.caption(s,WORDS[i][0]=='gpt');img.paste(ch,((1080-ch.width)//2,1467),ch)
                    pr.stdin.write(img.tobytes())
                print(b,k,mode,flush=True)
        finally:
            pr.stdin.close();status=pr.wait()
        if status:raise RuntimeError('Encode failed')
    meta=dict(fps=FPS,frames=total,voice_starts=starts[:-1],limit_frame=limit,music_stops=round(music_stop,5),shots=shots)
    (HERE/'montage.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--library',type=Path,default=HERE.parents[1]/'library')
    p.add_argument('--out',type=Path,default=HERE/'reel-04-limit.mp4')
    args=p.parse_args()
    render(args.library,args.out)
