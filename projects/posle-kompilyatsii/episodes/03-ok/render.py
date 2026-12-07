"""Build episode three from the library's verified 60 fps picture masters."""
import argparse,io,json,math,subprocess as sp,tempfile
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import soundfile as sf
from scipy.signal import butter,sosfilt

HERE=Path(__file__).resolve().parent
FPS,RATE=60,24000
BLOCK=RATE//FPS
SIZE=(1080,1920)
roles=json.loads((HERE/'dialogue.json').read_text(encoding='utf-8-sig'))
# Each range trims the native Google take at a breath or at sentence silence.
CUTS=[
[(.20,.83),(.97,2.67)],[(.15,1.56)],
[(.27,1.82),(2.62,4.27),(4.43,5.60)],
[(.23,.81),(1.31,2.13)],[(.15,2.18)],[(.19,1.42)],
[(.22,.93),(1.58,2.92),(3.10,4.80)],[(0,2.04)]]
HOLD=[.12,.11,.08,.14,.27,.25,.24,1.0]
SUBS=[
[(0,'Астра, что ответить на «ок»?')],[(0,'А что хочется сказать?')],
[(0,'Ничего.'),(1.15,'Но как это написать потеплее?')],
[(0,'«Окей».'),(1.15,'Можно с точкой.')],[(0,'Точка — это уже конфликт.')],
[(0,'Покажи переписку.')],[(0,'Ну…'),(1.55,'Это я ещё своё «ок» не отправил.')],
[(0,'Тогда у вас пока всё хорошо.')]]
def take(i):
    raw,rate=sf.read(HERE/'audio'/f'{i:02}.wav')
    assert rate==RATE and raw.ndim==1
    parts=[];times=[]
    for a,b in CUTS[i]:
        lo,hi=round(a*rate),round(b*rate)
        clip=raw[lo:hi].copy()
        fade=np.linspace(0,1,80);clip[:80]*=fade;clip[-80:]*=fade[::-1]
        parts.append(clip);times.append(np.arange(lo,hi)/rate)
    wave=np.concatenate(parts);ticks=np.concatenate(times)
    active=wave[np.abs(wave)>.009]
    wave=np.tanh(wave*min(4.0,.13/max(.01,np.sqrt(np.mean(active**2)))))
    frames=math.ceil((len(wave)/rate+HOLD[i])*FPS)
    marks=[float(ticks[min(j*BLOCK+BLOCK//2,len(ticks)-1)]) if j*BLOCK<len(wave)+RATE*.11 else None for j in range(frames)]
    return np.pad(wave,(0,frames*BLOCK-len(wave))),marks

@lru_cache(None)
def font(size,bold=True):
    return ImageFont.truetype('C:/Windows/Fonts/segoeui'+('b' if bold else '')+'.ttf',size)
@lru_cache(None)
def caption(s,astra):
    sz=63
    while font(sz).getlength(s)>895:sz-=1
    face=font(sz);w=math.ceil(face.getlength(s))+64
    im=Image.new('RGBA',(w,98));d=ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,w-1,97),28,fill=(16,25,26,236))
    d.text((w/2,45),s,font=face,anchor='mm',fill='#a4e7ce' if astra else '#fff0d9')
    return im

def screen_quad(src_time):
    # Measured inner display corners on the native compact over-shoulder clip.
    a=np.array([[164,838],[719,817],[759,1178],[198,1236]],float)
    b=np.array([[164,837],[719,817],[759,1178],[198,1237]],float)
    return a+(b-a)*min(1,max(0,src_time/3.5))
def homography(dest,src):
    rows=[];values=[]
    for (x,y),(u,v) in zip(dest,src):
        rows.extend(([x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]));values.extend((u,v))
    return np.linalg.solve(rows,values)

@lru_cache(None)
def message(draft):
    im=Image.new('RGBA',(1000,620),'#18242a');d=ImageDraw.Draw(im)
    d.text((60,44),'Переписка',font=font(54),fill='#e8f3ec')
    d.line((58,123,942,123),fill='#395259',width=2)
    if draft:
        d.text((60,226),'Чат пока пуст',font=font(50,False),fill='#a9b9ba')
        d.rounded_rectangle((57,421,943,559),24,fill='#253c40',outline='#698481',width=3)
        d.text((86,443),'ок',font=font(61),fill='#fff3db')
        d.text((640,472),'Черновик',font=font(39),fill='#b9cec2')
    else:
        d.rounded_rectangle((61,198,879,348),25,fill='#2b5354')
        d.text((97,227),'окей.',font=font(74),fill='#f0f3e5')
        d.text((63,427),'Вариант Астры',font=font(44,False),fill='#a9c5bc')
    return im
def composite_screen(im,src_time,draft):
    q=screen_quad(src_time)
    # A gentle reframing makes the screen readable on a phone.
    z=1.36;left,top=119,320
    im=im.resize(SIZE,Image.Resampling.LANCZOS,box=(left,top,left+SIZE[0]/z,top+SIZE[1]/z))
    quad=(q-(left,top))*z
    c=homography(quad,[(0,0),(1000,0),(1000,620),(0,620)])
    layer=message(draft).transform(SIZE,Image.Transform.PERSPECTIVE,c,Image.Resampling.BICUBIC)
    im.paste(layer,mask=layer.getchannel('A'))
    return im

def decode(path,ss,n,preview,slow=False):
    opts=['-vf',f'setpts=(PTS-STARTPTS)/0.65,fps={FPS}' if slow else f'fps={FPS}'] if preview else []
    cmd=['ffmpeg','-v','error','-threads','2','-ss',str(ss),'-i',str(path),'-map','0:v:0',*opts,
         '-frames:v',str(n),'-pix_fmt','rgb24','-f','rawvideo','-']
    pr=sp.Popen(cmd,stdout=sp.PIPE)
    try:
        for i in range(n):
            data=pr.stdout.read(SIZE[0]*SIZE[1]*3)
            if len(data)!=SIZE[0]*SIZE[1]*3:raise ValueError(f'Shot ended early: {path.name}, frame {i}/{n}')
            yield Image.frombytes('RGB',SIZE,data)
    finally:
        pr.stdout.close()
        if pr.wait():raise RuntimeError('Decode failed')
def mix(parts,touch):
    seed=np.random.default_rng(16)
    x=np.concatenate([p[0] for p in parts])
    x+=sosfilt(butter(2,[75,790],btype='bandpass',fs=RATE,output='sos'),seed.normal(0,.0013,len(x)))
    length=1440;t=np.arange(length)/RATE
    hit=sosfilt(butter(2,[600,3650],btype='bandpass',fs=RATE,output='sos'),seed.normal(0,1,length))
    idx=round(touch*RATE/FPS);x[idx:idx+length]+=.033*hit*np.minimum(1,t*1200)*np.exp(-90*t)
    return np.stack((x,x),axis=1)
def render(library,out,preview):
    root=library if preview else library/'60fps'
    def asset(key):
        files=list(root.glob('flow-*/**/*'+key+'*.mp4'))
        if len(files)!=1:raise FileNotFoundError(f'{key}: {files}')
        return files[0]
    parts=[take(i) for i in range(len(roles))]
    starts=np.cumsum([0]+[len(p[1]) for p in parts]).tolist()
    def at(i,t=0):return starts[i]+round(t*FPS)
    total=starts[-1]
    # The long pullback covers the entire opening question and reply.
    cuts=[
      (0,'83400e60',.40,''),
      (at(2,.52),'7e2d3c03',.10,''),
      (at(3),'dbafb68a',.20,'suggestion'),
      (at(4,1.16),'451969e0',.78,''),
      (at(5,.36),'57239c14',1.60,''),
      (at(6,1.04),'dbafb68a',.63,'draft'),
      (at(7),'5ef09e44',1.07,'slow'),
      (at(7,2.01),'451969e0',2.45,'')]
    timeline=[]
    for i,(a,k,ss,mode) in enumerate(cuts):
        b=cuts[i+1][0] if i+1<len(cuts) else total
        timeline.append(dict(start=a,end=b,asset=k,source_in=ss,overlay=mode))
    print('cues',starts,'shots',timeline,flush=True)
    with tempfile.TemporaryDirectory() as temp:
        wav=Path(temp)/'mix.wav';sf.write(wav,mix(parts,at(5,.42)),RATE,subtype='PCM_24')
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','60','-i','-','-i',str(wav),
             '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
             '-c:v','libx264','-preset','veryfast','-threads','5','-crf','18','-maxrate','6200k','-bufsize','8300k','-g','120',
             '-af','loudnorm=I=-16:LRA=8:TP=-1.5','-c:a','aac','-b:a','160k','-ar','48000','-t',f'{total/FPS:.8f}','-movflags','+faststart',str(out)]
        pr=sp.Popen(cmd,stdin=sp.PIPE)
        try:
            for shot in timeline:
                a,b,k,ss,mode=(shot[n] for n in ('start','end','asset','source_in','overlay'))
                for j,img in enumerate(decode(root/'slow/over-astra-shoulder-5ef09e44-speed65.mp4' if mode=='slow' and not preview else asset(k),ss,b-a,preview,mode=='slow')):
                    frame=a+j;i=bisect_right(starts,frame)-1
                    time=parts[i][1][frame-starts[i]]
                    if mode in ('suggestion','draft'):img=composite_screen(img,ss+j/FPS,mode=='draft')
                    if time is not None:
                        s=next(line for when,line in reversed(SUBS[i]) if time>=when)
                        ch=caption(s,roles[i][0]=='gpt')
                        img.paste(ch,((1080-ch.width)//2,1467),ch)
                    pr.stdin.write(img.tobytes())
                print(b,k,flush=True)
        finally:
            pr.stdin.close()
            status=pr.wait()
        if status:raise RuntimeError('Encode failed')
    if not preview:
        (HERE/'montage.json').write_text(json.dumps(dict(fps=FPS,frames=total,voice_starts=starts[:-1],shots=timeline),indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--library',type=Path,default=HERE.parents[1]/'library')
    p.add_argument('--out',type=Path,default=HERE/'reel-03-ok.mp4')
    p.add_argument('--preview',action='store_true')
    a=p.parse_args();render(a.library,a.out,a.preview)
