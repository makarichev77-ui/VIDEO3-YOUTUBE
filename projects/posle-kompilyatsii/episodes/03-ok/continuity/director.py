"""Render episode three with one conversation and an explicit on-screen state timeline."""
import argparse,json,math,subprocess as sp,sys,tempfile
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import soundfile as sf
from scipy.signal import butter,sosfilt

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import render as base

WORDS=json.loads((HERE/'dialogue.json').read_text(encoding='utf-8-sig'))
FPS,RATE,SIZE=60,24000,(1080,1920)
BLOCK=RATE//FPS

# Retain a little space between thoughts, then hold after the actual send.
SEGMENTS=[
    ([(.17,1.43),(1.77,3.57),(5.27,6.36)],.23),
    ([(.19,.76)],.35),
    ([(.20,1.64),(1.82,3.67)],.18),
    ([(0,1.12)],.24),
    ([(.20,3.95)],.24),
    ([(.22,2.03),(2.38,3.26),(3.75,4.34)],.25),
    ([(.20,.91),(1.53,2.09)],1.86),
    ([(0,1.79),(2.18,3.22)],.28),
    ([(0,2.99)],.86),
]
CAPTIONS=[
    [(0,'Миша написал: «Я уже выхожу».'),(5.20,'Что ему ответить?')],
    [(0,'Ок.')],
    [(0,'С точкой он решит,'),(1.82,'что я обиделся.')],
    [(0,'Тогда без точки.')],
    [(0,'А без точки — что я обиделся,'),(2.49,'но скрываю.')],
    [(0,'Он просто выходит из дома.'),(2.38,'Напиши: «Жду».')],
    [(0,'Точно.'),(1.42,'Жду.')],
    [(0,'Он ответил «ок».'),(2.17,'С точкой.')],
    [(0,'Точка на месте.'),(1.63,'Миша пока нет.')],
]

def edited_take(i):
    raw,r=sf.read(HERE/'audio'/f'{i:02}.wav')
    if r!=RATE or raw.ndim!=1:raise ValueError(f'Unexpected dialogue format in take {i}.')
    cuts,hold=SEGMENTS[i]
    chunks=[];source_marks=[]
    for a,b in cuts:
        lo,hi=round(a*r),round(b*r)
        span=raw[lo:hi].copy()
        fade=np.linspace(0,1,80);span[:80]*=fade;span[-80:]*=fade[::-1]
        chunks.append(span);source_marks.append(np.arange(lo,hi)/r)
    line=np.concatenate(chunks);markers=np.concatenate(source_marks)
    active=line[np.abs(line)>.010]
    line=np.tanh(line*min(4.0,.13/max(.01,np.sqrt(np.mean(active**2)))))
    count=math.ceil((len(line)/r+hold)*FPS)
    marks=[float(markers[min(j*BLOCK+BLOCK//2,len(line)-1)]) if j*BLOCK<len(line)+RATE*.18 else None for j in range(count)]
    return np.pad(line,(0,count*BLOCK-len(line))),marks

@lru_cache(None)
def screen(state):
    dsize=(1000,620)
    im=Image.new('RGBA',dsize,'#171f25');d=ImageDraw.Draw(im)
    d.rectangle((0,0,999,44),fill='#273239')
    d.text((25,8),'Мессенджер',font=base.font(24),fill='#e1ece8')
    for x,color in [(901,'#899fa1'),(927,'#899fa1'),(953,'#b1c2bd')]:d.ellipse((x,19,x+7,26),fill=color)
    d.rectangle((0,45,190,619),fill='#202c32')
    d.text((21,68),'Чаты',font=base.font(26),fill='#a8bbb8')
    d.rounded_rectangle((10,116,181,189),13,fill='#304649')
    d.ellipse((19,133,57,171),fill='#648d7d')
    d.text((38,151),'М',font=base.font(20),fill='#f2f7ef',anchor='mm')
    d.text((66,135),'Миша',font=base.font(26),fill='#f2f7ef')
    d.rectangle((191,45,999,125),fill='#213238')
    d.ellipse((215,60,265,110),fill='#648d7d')
    d.text((240,84),'М',font=base.font(28),fill='#f2f7ef',anchor='mm')
    d.text((288,64),'Миша',font=base.font(38),fill='#f5f8ee')
    d.line((191,125,999,125),fill='#415359',width=2)

    # Incoming messages stay on the left. The sent message stays on the right.
    def bubble(text,xy,own=False):
        x,y=xy
        f=base.font(45);width=math.ceil(f.getlength(text))+149
        d.rounded_rectangle((x,y,x+width,y+73),21,fill='#34615a' if own else '#2b4149')
        d.text((x+19,y+6),text,font=f,fill='#fff5e0')
        d.text((x+width-104,y+43),'21:04',font=base.font(23,False),fill='#becdc4')
        if own:
            for a in (x+width-36,x+width-25):d.line((a,y+56,a+4,y+60,a+12,y+51),fill='#a8e5c7',width=2)
    bubble('Я уже выхожу', (226,160))
    if state in ('sent','received'):bubble('Жду',(696,250),True)
    if state=='received':bubble('Ок.',(226,343))

    draft={'point':'ок.','no-point':'ок','writing':'Ж','ready':'Жду'}.get(state)
    d.rounded_rectangle((219,487,946,576),22,fill='#253139',outline='#53696c',width=2)
    d.text((242,499),draft or 'Сообщение',font=base.font(42,bool(draft)),fill='#fff3db' if draft else '#a7b9b8')
    stroke='#f0fbeb' if draft else '#97aaa5'
    d.rounded_rectangle((853,503,923,560),17,fill='#4e826f' if draft else '#34464a')
    d.polygon([(871,517),(906,531),(873,548),(879,533)],fill=stroke)
    return im

def place_screen(img,t,state):
    z=1.36;left,top=119,320
    img=img.resize(SIZE,Image.Resampling.LANCZOS,box=(left,top,left+SIZE[0]/z,top+SIZE[1]/z))
    points=(base.screen_quad(t)-(left,top))*z
    transform=base.homography(points,[(0,0),(1000,0),(1000,620),(0,620)])
    projection=screen(state).transform(SIZE,Image.Transform.PERSPECTIVE,transform,Image.Resampling.BICUBIC)
    img.paste(projection,mask=projection.getchannel('A'))
    return img

def soundtrack(takes,events):
    rng=np.random.default_rng(42)
    a=np.concatenate([t[0] for t in takes])
    a+=sosfilt(butter(2,[90,850],btype='bandpass',fs=RATE,output='sos'),rng.normal(0,.0013,len(a)))
    def add(frame,samples):
        t=frame*BLOCK;a[t:t+len(samples)]+=samples
    t=np.arange(1008)/RATE
    key=sosfilt(butter(2,[550,3800],btype='bandpass',fs=RATE,output='sos'),rng.normal(0,1,len(t)))
    key*=.030*np.minimum(1,t*1200)*np.exp(-82*t)
    add(events['writing'],key*.70);add(events['sent'],key)
    t=np.arange(2688)/RATE
    chime=(np.sin(2*np.pi*720*t)+.18*np.sin(2*np.pi*1100*t))*.025*np.minimum(1,t*280)*np.exp(-31*t)
    add(events['received'],chime)
    return np.stack((a,a),axis=1)

def render(lib,out):
    takes=[edited_take(n) for n in range(len(WORDS))]
    starts=np.cumsum([0]+[len(p[1]) for p in takes]).tolist()
    def at(i,seconds=0):return starts[i]+round(seconds*FPS)
    events={'incoming':0,'point':at(2,1.49),'no-point':at(3,.83),
            'writing':at(6,.63),'ready':at(6,.98),'sent':at(6,1.48),'received':at(6,2.42)}
    event_order=list(events);event_frames=list(events.values())
    plan=[
      (0,'dbafb68a',.35,'display'),
      (at(0,2.75),'89e9cd00',.18,'back'),
      (at(1),'4324c3a1',3.65,'back'),
      (at(2),'381ab328',.26,'back'),
      (at(2,1.42),'dbafb68a',.13,'display'),
      (at(4),'89e9cd00',1.31,'back'),
      (at(4,2.35),'451969e0',.76,'offscreen'),
      (at(5),'5ef09e44',.46,'back-slow'),
      (at(6),'dbafb68a',.36,'display'),
      (at(7,.09),'381ab328',.80,'back'),
      (at(8),'d50469a7',.18,'offscreen'),
      (at(8,2.92),'451969e0',2.35,'offscreen'),
    ]
    total=starts[-1]
    timeline=[]
    home=lib/'60fps'
    for i,(a,k,ss,view) in enumerate(plan):
        b=plan[i+1][0] if i+1<len(plan) else total
        files=list(home.glob('flow-*/**/*'+k+'*.mp4'))
        if len(files)!=1:raise FileNotFoundError(f'{k}: {files}')
        file=home/'slow/over-astra-shoulder-5ef09e44-speed65.mp4' if view=='back-slow' else files[0]
        timeline.append(dict(start=a,end=b,asset=k,source_in=ss,view=view,file=file))
    for shot in timeline:
        v=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(shot['file'])])
        assert round(shot['source_in']*FPS)+shot['end']-shot['start']<=int(v)-1,shot
    print('Voice starts:',[round(v/FPS,2) for v in starts])
    print('Messages:',{name:round(f/FPS,2) for name,f in events.items()},flush=True)
    with tempfile.TemporaryDirectory() as temp:
        wav=Path(temp)/'mix.wav';sf.write(wav,soundtrack(takes,events),RATE,subtype='PCM_24')
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','60','-i','-','-i',str(wav),
             '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
             '-c:v','libx264','-preset','veryfast','-threads','6','-crf','18','-maxrate','5700k','-bufsize','8400k','-g','120',
             '-af','loudnorm=I=-16:LRA=8:TP=-1.5','-c:a','aac','-b:a','160k','-ar','48000','-t',f'{total/FPS:.8f}','-movflags','+faststart',str(out)]
        pr=sp.Popen(cmd,stdin=sp.PIPE)
        try:
            for shot in timeline:
                a,b,ss,view=(shot[x] for x in ('start','end','source_in','view'))
                for j,img in enumerate(base.decode(shot['file'],ss,b-a,False)):
                    frame=a+j;i=bisect_right(starts,frame)-1
                    if view=='display':
                        state=event_order[bisect_right(event_frames,frame)-1]
                        img=place_screen(img,ss+j/FPS,state)
                    t=takes[i][1][frame-starts[i]]
                    if t is not None:
                        s=next(line for when,line in reversed(CAPTIONS[i]) if t>=when)
                        ch=base.caption(s,WORDS[i][0]=='gpt')
                        img.paste(ch,((1080-ch.width)//2,1467),ch)
                    pr.stdin.write(img.tobytes())
                print(b,shot['asset'],view,flush=True)
        finally:
            pr.stdin.close();status=pr.wait()
        if status:raise RuntimeError('Encode failed')
    for shot in timeline:shot['file']=shot['file'].relative_to(lib).as_posix()
    metadata=dict(fps=FPS,frames=total,voice_starts=starts[:-1],messenger_state_frames=events,shots=timeline)
    (HERE/'montage.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--library',type=Path,default=HERE.parents[2]/'library')
    p.add_argument('--out',type=Path,default=HERE/'reel-03-ok.mp4')
    args=p.parse_args()
    render(args.library,args.out)
