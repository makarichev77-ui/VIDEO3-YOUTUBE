"""Rebuild the website and gym episodes with a continuous picture and screen edit."""
import argparse
from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache
import json
import math
from pathlib import Path
import runpy
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from scipy.signal import butter, sosfilt
import soundfile as sf

from director_faces import astra_mouth, FPS, host_mouth, RATE, speech_poses

HERE=Path(__file__).resolve().parent
OLD5=runpy.run_path(str(HERE/"05-website"/"assemble.py"))
OLD6=runpy.run_path(str(HERE/"06-money"/"assemble.py"))
font=OLD5["font"]
SIZE=1080,1920
BLOCK=RATE//FPS

WEBSITE = {
    "folder": "05-website",
    "title": "Из одного стула — целый стартап",
    "dialogue": [0,1,"n0",2,3,4,5,6,7,8,9,"n1","n2",10,11],
    "holds": {0:.24, 4:.42, 7:.58, 8:.46, 10:.40, 13:.40, 14:.95},
    "shots": [
        (0,0,"host",.08),
        (1,0,"shoulder",0),
        (2,1.30,"chair",0),
        (2,4.35,"host",0),
        (4,0,"astra",1.3),
        (5,1.65,"host",.17),
        (8,0,"display",.33),
        (10,0,"astra",.66),
        (11,0,"host",.17),
        (12,0,"shoulder",.18),
        (14,0,"astra",1.58),
        (15,0,"display",.48),
    ],
    "events": [(0,0,"brief"),(2,.50,"price"),(3,.45,"account"),(5,.43,"subscription"),
               (8,.40,"live"),(9,.08,"reserved"),(15,.38,"arrival")],
    "coda": 3.15,
    "sounds": [(2,1.52,"paper"),(5,.88,"music"),(8,.36,"key"),(9,.08,"chime"),
               (15,.38,"chime"),(15,1.56,"knock")],
}
MONEY = {
    "folder": "06-money",
    "title": "3 000 ₽ без работы?",
    "dialogue": [0,1,2,"n0","n1",3,4,5,6,"n2",7,"n5","n4",8,9],
    "holds": {2:.37, 4:.74, 8:.69, 9:.70, 10:.57, 12:.45, 14:1.75},
    "shots": [
        (0,0,"host",0),
        (1,0,"shoulder",0),
        (2,1.10,"overhead",0),
        (3,.15,"astra",.1),
        (4,0,"host",.12),
        (5,1.34,"display",.26),
        (6,0,"host",.04),
        (7,0,"shoulder",0),
        (9,0,"gym",.08),
        (10,.32,"display",.22),
        (11,.48,"host",.20),
        (12,0,"shoulder",.14),
        (13,0,"host",.16),
        (14,0,"astra",1.25),
    ],
    "events": [(0,0,"chat"),(2,.52,"target"),(5,.19,"member"),
               (7,.28,"visits"),(10,.47,"cancel"),(10,.84,"confirmed"),(12,.50,"renew")],
    "coda": 0.60,
    "sounds": [(3,.16,"music"),(7,.28,"key"),(9,.26,"paper"),
               (10,.47,"key"),(10,.84,"key"),(10,.89,"chime")],
}


@dataclass
class Take:
    role: str
    words: str
    voice: np.ndarray
    spoken: int
    shapes: list

    @property
    def frames(self):
        return len(self.voice)//BLOCK


def prepare(config):
    root=HERE/config["folder"]
    cuts=root/"director"
    original=json.loads((root/"dialogue.json").read_text(encoding="utf-8-sig"))
    added=json.loads((cuts/"dialogue.json").read_text(encoding="utf-8-sig"))
    takes=[]
    for row, token in enumerate(config["dialogue"]):
        is_new=isinstance(token,str)
        i=int(token[1:]) if is_new else token
        role,words,_,hold=(added if is_new else original)[i]
        samples,sr=sf.read((cuts if is_new else root)/"audio"/f"{i:02}.wav")
        if sr!=RATE or samples.ndim!=1:
            raise ValueError(f"{root.name}: invalid speech source {token} ({sr} Hz)")
        h=samples[:len(samples)//240*240].reshape(-1,240)
        levels=np.sqrt(np.mean(h*h,axis=1))
        audible=np.flatnonzero(levels>max(.0045,np.quantile(levels,.93)*.062))
        lo=max(0,audible[0]*240-960)
        hi=min(len(samples),(audible[-1]+1)*240+1140)
        parts=[samples[lo:hi]]
        if config is WEBSITE and token==3:
            parts=[samples[lo:round(1.05*RATE)],samples[round(1.20*RATE):round(2.31*RATE)],
                   samples[round(2.88*RATE):hi]]
        clip=np.concatenate(parts)
        fade=np.linspace(0,1,100)
        clip[:100]*=fade
        clip[-100:]*=fade[::-1]
        hits=clip[np.abs(clip)>.012]
        clip=np.tanh(clip*min(4,.114/max(.02,float(np.sqrt(np.mean(hits*hits))))))
        frames=math.ceil((len(clip)/RATE+config["holds"].get(row,hold))*FPS)
        takes.append(Take(role,words,np.pad(clip,(0,frames*BLOCK-len(clip))),
                          len(clip),speech_poses(words,clip,frames)))
    coda=round(FPS*config["coda"])
    takes.append(Take("","",np.zeros(coda*BLOCK),0,[(0,0,0)]*coda))
    return takes


def assets(library):
    pool=library/"60fps"
    def clip(short_id):
        files=list(pool.glob(f"flow-*/**/*{short_id}*.mp4"))
        if len(files)!=1:
            raise FileNotFoundError(f"{short_id}: {files}")
        return files[0]
    @lru_cache(maxsize=24)
    def frame(short_id,time):
        return next(OLD5["decode"](clip(short_id),time,1,False))
    return clip,frame


def print_card(image):
    width,height=image.size
    s=width/941
    page=Image.new("RGBA",(900,650))
    d=ImageDraw.Draw(page)
    d.text((87,190),"АБОНЕМЕНТ",font=font(88),fill=(43,42,38,235))
    d.line((89,297,772,297),fill=(86,68,54,143),width=3)
    d.text((87,333),"Ежемесячное продление",font=font(44,False),fill=(52,42,34,214))
    d.text((87,395),"3 000 ₽ в месяц",font=font(65),fill=(49,42,36,231))
    dest=np.array([(231,915),(721,879),(860,1381),(171,1423)])*s
    h=OLD5["homography"](dest,[(0,0),(900,0),(900,650),(0,650)])
    overlay=page.transform(image.size,Image.Transform.PERSPECTIVE,h,Image.Resampling.BICUBIC)
    image=image.copy()
    image.paste(overlay,(0,0),overlay)
    return image


def web_screen(config,state,chair):
    if config is MONEY:
        variants={"member":"gym","renew":"confirmed"}
        canvas=OLD6["screen"](variants.get(state,state))
        if state=="renew":
            d=ImageDraw.Draw(canvas)
            d.rectangle((47,368,960,451),fill="#e4ece3")
            d.text((54,374),"Следующего списания не будет",font=font(40,False),fill="#455d51")
        if state=="visits":
            d=ImageDraw.Draw(canvas)
            d.text((55,436),"Вход в приложение · 7 дней назад",font=font(26,False),fill="#455d51")
        return canvas
    canvas=Image.new("RGBA",(1000,620),"#eee8dc")
    d=ImageDraw.Draw(canvas)
    d.rectangle((0,0,1000,65),fill="#27363b")
    for x,c in [(30,"#bf7b6e"),(50,"#d4a36a"),(70,"#8cb18f")]:
        d.ellipse((x,29,x+9,38),fill=c)
    d.rounded_rectangle((131,13,867,53),12,fill="#19272e")
    chat={"brief":("Продать один стул","Что нужно для объявления?"),
          "price":("Самовывоз сегодня","Фото · 1 500 ₽ · Забрать"),
          "account":("А личный кабинет?","Пока в наличии один стул."),
          "subscription":("Подписка на стулья","Новый стул каждый месяц")}
    if state in chat:
        d.text((162,16),"Чат с Астрой",font=font(28,False),fill="#dbe8e0")
        d.rectangle((0,65,1000,620),fill="#17262c")
        for i,sentence in enumerate(chat[state]):
            x,y=(150,113) if i==0 else (48,290)
            d.rounded_rectangle((x,y,x+797,y+126),25,fill="#325851" if i==0 else "#2b3d45")
            d.text((x+30,y+22),sentence,font=font(48),fill="#f7eedb")
        d.rounded_rectangle((47,510,953,576),21,outline="#516d6b",width=3)
        d.text((74,517),"Сообщение Астре",font=font(36,False),fill="#b8cbc1")
        return canvas
    if state=="arrival":
        d.text((162,16),"Мессенджер",font=font(28,False),fill="#dbe8e0")
        d.rectangle((0,65,1000,620),fill="#192a30")
        d.ellipse((48,108,124,184),fill="#78a88e")
        d.text((86,145),"М",font=font(40),anchor="mm",fill="#fff6e3")
        d.text((151,108),"Миша",font=font(48),fill="#fff6e3")
        d.line((48,221,952,221),fill="#607675",width=2)
        d.rounded_rectangle((56,266,693,406),25,fill="#315147")
        d.text((89,297),"Я у двери",font=font(65),fill="#fff7e6")
        d.rounded_rectangle((56,494,945,567),18,outline="#537677",width=2)
        d.text((86,506),"Сообщение",font=font(32,False),fill="#afc7c0")
        return canvas
    d.text((162,16),"odin-stul.example",font=font(28,False),fill="#dbe8e0")
    d.text((54,92),"ОДИН СТУЛ",font=font(37),fill="#29352e")
    d.text((774,100),"Объявление",font=font(25,False),fill="#656c60")
    d.line((50,145,950,145),fill="#c9c4b5",width=2)
    photo=ImageOps.fit(chair,(330,369),method=Image.Resampling.LANCZOS)
    mask=Image.new("L",photo.size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,329,368),15,fill=255)
    canvas.paste(photo,(48,177),mask)
    d.text((431,183),"Стул с обивкой",font=font(49),fill="#29362e")
    d.text((425,247),"1 500 ₽",font=font(75),fill="#28342e")
    d.text((432,342),"Самовывоз сегодня",font=font(34,False),fill="#4e594d")
    label={"live":"Забрать","reserved":"Миша забронировал"}[state]
    d.rounded_rectangle((430,425,948,526),23,fill="#30594d" if state=="live" else "#477360")
    d.text((689,473),label,font=font(46 if state=="live" else 38),anchor="mm",fill="#fff7e6")
    if state=="live":
        d.text((435,548),"Ссылка отправлена Мише",font=font(29,False),fill="#455b50")
    return canvas


def make_projection(ui, view):
    if view=="display":
        return ui.transform(SIZE,Image.Transform.PERSPECTIVE,
                            OLD5["homography"](OLD5["screen_quad"](.85),
                                                [(0,0),(1000,0),(1000,620),(0,620)]),
                            Image.Resampling.BICUBIC)
    if view=="overhead":
        quad=[(535,825),(827,872),(796,958),(530,919)]
        return ui.transform(SIZE,Image.Transform.PERSPECTIVE,
                            OLD5["homography"](quad,[(0,0),(1000,0),(1000,620),(0,620)]),
                            Image.Resampling.BICUBIC)
    quad=[(572,812),(1050,791),(1085,1143),(587,1169)]
    layer=ui.transform(SIZE,Image.Transform.PERSPECTIVE,
                       OLD5["homography"](quad,[(0,0),(1000,0),(1000,620),(0,620)]),
                       Image.Resampling.BICUBIC)
    mask=Image.new("L",SIZE)
    ImageDraw.Draw(mask).polygon([(572,813),(643,811),(652,854),(679,931),(711,1002),
                                 (751,1054),(793,1079),(861,1084),(833,1117),
                                 (802,1154),(586,1171)],fill=205)
    edge=np.asarray(mask.filter(ImageFilter.GaussianBlur(2)),np.uint16)
    alpha=np.asarray(layer.getchannel("A"),np.uint16)
    layer.putalpha(Image.fromarray(np.uint8(edge*alpha//255)))
    return layer


def overhead_card(original,state):
    if state not in ("chat","target"):
        return original
    image=original.copy()
    d=ImageDraw.Draw(image)
    d.rectangle((19,102,981,603),fill="#193035")
    d.text((500,255),"Цель" if state=="target" else "Заработать деньги",font=font(68),
           anchor="mm",fill="#eaf4e9")
    if state=="target":
        d.text((500,411),"3 000 ₽ в месяц",font=font(104),anchor="mm",fill="#bee9d0")
    return image


def camera(image,kind,amount):
    width,height=image.size
    exact=min(width,height*9/16)
    # Lateral shifts stay below 2% of the frame. The longer holds keep the
    # virtual camera's trajectory continuous rather than looping the source.
    by_kind={"host":(1.040,.033,.514,.485),"astra":(1.038,.057,.502,.507),
             "shoulder":(1.043,.042,.474,.509),"display":(1.32,.08,.431,.556),
             "chair":(1.030,.028,.54,.56),"gym":(1.028,.036,.511,.560),
             "overhead":(1.055,.047,.515,.536)}
    z,dz,cx,cy=by_kind[kind]
    easing=amount*amount*(3-2*amount)
    cw=exact/(z+dz*easing)
    ch=cw*16/9
    drift=.010*math.sin(math.pi*amount)
    x=np.clip(width*(cx+drift)-cw/2,0,width-cw)
    y=np.clip(height*(cy-drift*.6)-ch/2,0,height-ch)
    return image.resize(SIZE,Image.Resampling.BICUBIC,box=(x,y,x+cw,y+ch))


def title_card(title):
    image=Image.new("RGBA",(924,111))
    d=ImageDraw.Draw(image)
    space=font(52)
    w=math.ceil(space.getlength(title))+64
    d.rounded_rectangle((0,0,w,88),23,fill=(22,31,29,220))
    d.text((w/2,40),title,font=space,fill="#f3e8d4",anchor="mm")
    return image.crop((0,0,w,90))


@lru_cache(maxsize=64)
def caption(words,gpt):
    # Keep the text above the social-player controls and off the lips.
    f=font(51)
    lines=[]
    first=""
    for word in words.split():
        candidate=(first+" "+word).strip()
        if f.getlength(candidate)>840 and first:
            lines.append(first)
            first=word
        else:
            first=candidate
    if first:
        lines.append(first)
    w=round(max(f.getlength(s) for s in lines))+62
    h=24+61*len(lines)
    im=Image.new("RGBA",(w,h))
    draw=ImageDraw.Draw(im)
    draw.rounded_rectangle((0,0,w-1,h-1),23,fill=(18,25,24,229))
    for i,line in enumerate(lines):
        draw.text((w/2,37+i*61),line,font=f,anchor="mm",
                  fill="#aee9cf" if gpt else "#fff0d9")
    return im


def phrases(words):
    if len(words)<=50:
        return [words]
    tokens=words.split()
    lines=[]
    while len(" ".join(tokens))>53:
        valid=[i for i in range(2,len(tokens)) if 24<=len(" ".join(tokens[:i]))<=53]
        end=next((i for i in valid[::-1] if tokens[i-1][-1] in ".!?"),valid[-1] if valid else 2)
        lines.append(" ".join(tokens[:end]))
        tokens=tokens[end:]
    return lines+[" ".join(tokens)]


def mix_audio(takes,cues,sounds):
    speech=np.concatenate([t.voice for t in takes])
    n=len(speech)
    rng=np.random.default_rng(16)
    air=sosfilt(butter(2,[90,930],btype="bandpass",fs=RATE,output="sos"),rng.normal(0,.0020,n))
    reflection=np.pad(speech,(577,0))[:n]*.033
    mix=np.column_stack((speech+reflection+air,speech+reflection+np.roll(air,18)))
    def add(frame,clip):
        pos=frame*BLOCK
        count=min(len(clip),n-pos)
        if count>0:
            mix[pos:pos+count]+=clip[:count,None]
    def tone(frame,hz,level,decay):
        t=np.arange(round(.60*RATE))/RATE
        cycle=2*np.pi*t*hz
        signal=np.sin(cycle)+.22*np.exp(-19*t)*np.sin(2*cycle+.5)
        add(frame,signal*np.minimum(1,t*500)*np.exp(-decay*t)*np.clip((.6-t)/.03,0,1)*level)
    for at,fraction,kind in sounds:
        frame=cues[at]+round((fraction*takes[at].frames if fraction<=1 else fraction*FPS))
        if kind=="chime":
            tone(frame,719,.035,18)
            tone(frame+7,962,.024,23)
        elif kind=="music":
            for j,hz in enumerate((293.7,349.2,440)):
                tone(frame+j*13,hz,.022,10.5)
        else:
            t=np.arange(round((.22 if kind=="paper" else .13)*RATE))/RATE
            band=[460,2100] if kind=="paper" else [750,3500]
            click=sosfilt(butter(2,band,btype="bandpass",fs=RATE,output="sos"),rng.normal(0,1,len(t)))
            if kind=="key":
                add(frame,.11*click*np.minimum(1,t*1400)*np.exp(-t*107))
            elif kind=="paper":
                add(frame,.024*click*np.sin(np.pi*t/.22)**2)
            else:
                for j in (0,14):
                    tone(frame+j,122,.056,32)
                    tone(frame+j,221,.020,43)
    return mix


def render(config,library,out,preview):
    takes=prepare(config)
    cues=np.cumsum([0]+[t.frames for t in takes]).tolist()
    total=cues[-1]
    if total/FPS>60:
        raise ValueError(f"Timeline exceeds one minute: {total/FPS:.2f} seconds")
    print("Cues",[(j,round(cues[j]/FPS,2),round(t.spoken/RATE,2)) for j,t in enumerate(takes)],
          "total",total/FPS,flush=True)
    clip,source=assets(library)
    host=host_mouth()
    frontal=[source("b89157b4",t) for t in (.14,.47,.77,1.34,1.96,1.05)]
    shoulder=source("9657f400",.36)
    actors={"host":host,"astra":astra_mouth(frontal[0],frontal),
            "shoulder":astra_mouth(shoulder,frontal,True)}
    back_screen=source("dbafb68a",.85)
    overhead=source("7e2d3c03",.70)
    chair=source("8882a444",2.80)
    chair_photo=chair.crop((455,1270,1079,1918))
    chair_plate=ImageOps.fit(chair.crop((430,1168,1079,1918)),SIZE,method=Image.Resampling.BICUBIC,
                            centering=(.78,.5))
    if config is MONEY:
        prop=HERE/config["folder"]/"director"/"gym-bag.png"
        paper=print_card(Image.open(prop).convert("RGB"))
    screens={state:web_screen(config,state,chair_photo) for _,_,state in config["events"]}
    projected=("display","shoulder","overhead") if config is MONEY else ("display","shoulder")
    overlays={(kind,state):make_projection(overhead_card(canvas,state) if kind=="overhead" else canvas,kind)
              for state,canvas in screens.items()
              for kind in projected}
    changes=[cues[i]+round(f*takes[i].frames) for i,f,_ in config["events"]]
    labels=[state for _,_,state in config["events"]]
    plan=[(cues[i]+round(seconds*FPS),kind,style) for i,seconds,kind,style in config["shots"]]
    anchors=[record[0] for record in plan]
    if anchors!=sorted(set(anchors)) or anchors[-1]>=total:
        raise ValueError(f"Invalid shot order {anchors}")
    title=title_card(config["title"])
    after_time=title_card("Десять минут спустя") if config is WEBSITE else None
    caption_tracks=[]
    for take in takes:
        lines=phrases(take.words)
        weights=np.array([max(1,len(x)) for x in lines])
        bounds=(np.cumsum(weights)-weights)/weights.sum()*take.spoken/RATE
        caption_tracks.append((lines,bounds))

    root=HERE/config["folder"]/"director"
    metadata={"fps":FPS,"duration":round(total/FPS,3),
              "cue_starts":[round(x/FPS,3) for x in cues[:-1]],
              "screen_states":{state:round(t/FPS,3) for t,state in zip(changes,labels)},
              "shots":[]}
    covered=0
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"mix.wav"
        sf.write(path,mix_audio(takes,cues,config["sounds"]),RATE,subtype="PCM_24")
        options=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r","60",
                 "-i","-","-i",str(path),"-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                 "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
                 "-c:v","libx264","-preset","veryfast","-threads","5","-crf","17","-maxrate","9000k",
                 "-bufsize","13000k","-g","120","-af","loudnorm=I=-16:LRA=8:TP=-1.5",
                 "-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart",str(out)]
        encoder=None if preview else sp.Popen(options,stdin=sp.PIPE)
        try:
            for shot,(start,kind,style) in enumerate(plan):
                end=anchors[shot+1] if shot+1<len(plan) else total
                metadata["shots"].append({"start":round(start/FPS,3),"end":round(end/FPS,3),"view":kind})
                indexes=range(start,end,10 if preview else 1)
                chair_video=None
                if kind=="chair" and not preview:
                    chair_video=OLD5["decode"](clip("8882a444"),.54,end-start,False)
                for frame in indexes:
                    j=bisect_right(cues,frame)-1
                    take=takes[j]
                    offset=frame-cues[j]
                    matching=(kind=="host" and take.role=="host" or
                              kind in ("astra","shoulder") and take.role=="gpt")
                    spoken=offset*BLOCK<take.spoken
                    if matching and spoken:
                        covered+=1
                    elapsed=(frame-start)/FPS
                    amount=(frame-start)/max(1,end-start-1)
                    if kind in actors:
                        rig=actors[kind]
                        pose=take.shapes[offset] if matching else (0,0,0)
                        image=rig.frame(pose,elapsed+style,not matching)
                    elif kind=="display":
                        image=back_screen.copy()
                    elif kind=="overhead":
                        image=overhead.copy()
                    elif kind=="chair":
                        image=(ImageOps.fit(next(chair_video).crop((430,1168,1079,1918)),SIZE,
                                             method=Image.Resampling.BILINEAR,centering=(.78,.5))
                               if chair_video is not None else chair_plate)
                    else:
                        image=paper
                    if kind in projected:
                        ii=bisect_right(changes,frame)-1
                        state=labels[ii]
                        projection=overlays[(kind,state)]
                        fade=frame-changes[ii]
                        if ii and fade<7:
                            projection=Image.blend(overlays[(kind,labels[ii-1])],projection,fade/7)
                        image.paste(projection,(0,0),projection)
                    image=camera(image,kind,amount)
                    if frame<round(1.90*FPS):
                        image.paste(title,((1080-title.width)//2,238),title)
                    if after_time is not None and j==len(takes)-1 and offset<round(1.55*FPS):
                        image.paste(after_time,((1080-after_time.width)//2,238),after_time)
                    if take.words and offset/FPS < take.spoken/RATE+.12:
                        lines,bounds=caption_tracks[j]
                        text=lines[bisect_right(bounds,offset/FPS)-1]
                        card=caption(text,take.role=="gpt")
                        image.paste(card,((1080-card.width)//2,1468),card)
                    if preview and frame-start==0:
                        image.resize((270,480)).save(root/f"proof-{shot+1:02}.jpg",quality=89)
                    elif encoder:
                        encoder.stdin.write(image.tobytes())
                print(f"{start/FPS:.2f}–{end/FPS:.2f} {kind}",flush=True)
        finally:
            if encoder:
                encoder.stdin.close()
                if encoder.wait():
                    raise RuntimeError("Episode encode failed")
    if not preview:
        metadata["visible_speaking_pct"]=round(100*covered/(sum(t.spoken for t in takes)/BLOCK),1)
        (root/"montage.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("Speech visible:",metadata["visible_speaking_pct"],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode",choices=("05","06"))
    parser.add_argument("--library",type=Path,default=OLD5["default_library"]())
    parser.add_argument("--out",type=Path)
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args()
    config=WEBSITE if args.episode=="05" else MONEY
    output=args.out or HERE/config["folder"]/"director"/f"reel-{config['folder']}-director.mp4"
    render(config,args.library,output,args.preview)
