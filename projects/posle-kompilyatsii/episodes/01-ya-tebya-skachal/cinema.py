"""Render the pilot's alternate edit with Flow originals, the approved picture master and its AAC mix."""
import argparse, io, json, math, subprocess as sp
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy.optimize import least_squares
from scipy.ndimage import map_coordinates

HERE=Path(__file__).resolve().parent
S=(1080,1920)
FPS=30
FONTS=Path('C:/Windows/Fonts')
edit=json.loads((HERE/'cinema-cut.json').read_text(encoding='utf-8-sig'))
labels={int(k):v for k,v in edit['subtitles'].items()}
changes=sorted(labels)
@lru_cache(None)
def font(size,bold=False,hand=False):
    return ImageFont.truetype(str(FONTS/('segoeprb.ttf' if hand else 'segoeuib.ttf' if bold else 'segoeui.ttf')),size)
@lru_cache(None)
def caption(label,actor):
    size=63
    while font(size,True).getlength(label)>898:size-=1
    f=font(size,True);width=math.ceil(f.getlength(label))+64
    im=Image.new('RGBA',(width,98));d=ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,width-1,97),28,fill=(16,25,26,231))
    d.text((width/2,45),label,font=f,anchor='mm',fill='#abf2d8' if actor else '#fff2dd')
    return im

def frames(path,ss,n):
    args=['ffmpeg','-loglevel','error','-ss',f'{ss:.8f}','-i',str(path),'-an','-vf','fps=30','-frames:v',str(n),'-f','rawvideo','-pix_fmt','rgb24','-']
    proc=sp.Popen(args,stdout=sp.PIPE)
    try:
        for _ in range(n):
            data=proc.stdout.read(S[0]*S[1]*3)
            if len(data)!=S[0]*S[1]*3:raise ValueError(f'Short shot at {path}, {ss=}')
            yield Image.frombytes('RGB',S,data)
    finally:
        proc.stdout.close()
        if proc.wait():raise RuntimeError('Frame extraction failed')
def still(path,time):
    # Direct native-frame extraction, independent of the output frame rate.
    blob=sp.check_output(['ffmpeg','-v','error','-ss',str(time),'-i',str(path),'-frames:v','1','-c:v','png','-f','image2pipe','-'])
    return Image.open(io.BytesIO(blob)).convert('RGB')

def perspective(destination,source):
    rows=[];values=[]
    for (x,y),(u,v) in zip(destination,source):
        rows.extend(([x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]));values.extend((u,v))
    return np.linalg.solve(rows,values)

@lru_cache(None)
def display(mode,activated):
    size=(1000,632)
    yy,xx=np.mgrid[:size[1],:size[0]]
    glow=np.exp(-((xx-75)/805)**2-((yy-55)/510)**2)
    arr=np.uint8(np.stack((14+14*glow,26+27*glow,32+25*glow),axis=-1))
    im=Image.fromarray(arr);d=ImageDraw.Draw(im)
    muted='#a5bcb4';white='#fff4dc';mint='#a4e7ca'
    is_net=mode in ('on','off')
    title='Сеть' if is_net else 'Свойства' if mode=='info' and activated else 'Загрузки'
    d.text((70,58),title,font=font(54,True),fill=muted)
    d.line((72,150,920,150),fill='#536b68',width=2)
    if is_net:
        active=mode=='on' and activated
        d.text((68,206),'Wi-Fi',font=font(112,True),fill=white)
        d.rounded_rectangle((698,248,912,357),55,fill='#67aa93' if active else '#576569')
        cx=854 if active else 755;d.ellipse((cx-40,263,cx+40,343),fill=white)
        d.text((72,402),'Подключено' if active else 'Отключено',font=font(76,True),fill=mint if active else '#efc3a4')
    else:
        d.text((68,204),'ChatGPT' if mode=='size' else 'ChatGPT.url',font=font(94,True),fill=white)
        d.text((72,375),'Размер' if mode=='size' else 'Тип файла',font=font(42),fill=muted)
        val='2 КБ' if mode=='size' else 'Интернет-ярлык' if activated else 'Свойства…'
        d.text((65,421),val,font=font(87 if mode=='size' else 77,True),fill=mint)
    return im.convert('RGBA')

class Screen:
    """Track the original laptop plate and project the graphics into its bezel."""
    def __init__(self,path):
        ref=still(path,3.55)
        self.quad=np.array([(310,844),(709,822),(739,1077),(332,1116)],float)
        self.x0,self.y0=132.,246.
        xs,ys=np.meshgrid(np.arange(70,240,2.),np.arange(180,317,2.))
        mask=(xs<78)|(xs>180)|(ys<210)|(ys>272)
        self.xy=np.array([ys[mask],xs[mask]])
        lum=self.luma(ref)
        self.target=map_coordinates(lum,self.xy,order=1)
    @staticmethod
    def luma(im):return np.array(im.resize((270,480),Image.Resampling.BILINEAR).convert('L'),dtype=float)
    def draw(self,im,mode,j,p):
        lum=self.luma(im);ys,xs=self.xy
        def error(v):
            dx,dy,k=v
            return map_coordinates(lum,[self.y0+(ys-self.y0)*k+dy,self.x0+(xs-self.x0)*k+dx],order=1)-self.target
        dx,dy,k=least_squares(error,(0,0,1),bounds=([-18,-20,.75],[18,20,1.20]),loss='soft_l1',f_scale=7,diff_step=.001,max_nfev=26).x
        pivot=np.array([self.x0,self.y0])*4
        quad=(self.quad-pivot)*k+pivot+np.array((dx,dy))*4
        zoom=2.02+.035*p
        # The shot is framed by the dark screen edge, lamp and real keyboard.
        ox,oy=quad.mean(axis=0)-np.array([535,956])/zoom
        rect=(ox,oy,ox+1080/zoom,oy+1920/zoom)
        bg=im.resize(S,Image.Resampling.LANCZOS,box=rect)
        dest=(quad-(ox,oy))*zoom
        plane=display(mode,j>=({'info':496,'on':956}.get(mode,-1)))
        coeff=perspective(dest,[(0,0),(1000,0),(1000,632),(0,632)])
        layer=plane.transform(S,Image.Transform.PERSPECTIVE,coeff,Image.Resampling.BICUBIC)
        bg.paste(layer,mask=layer.getchannel('A'));return bg

@lru_cache(None)
def note_ink():
    # Alpha ink leaves the photographed paper grain visible through the lettering.
    ink=Image.new('RGBA',(560,187));d=ImageDraw.Draw(ink)
    d.text((17,1),'Пиццерия',font=font(78,hand=True),fill=(59,48,37,221))
    d.line((24,115,346,110),fill=(70,55,43,161),width=2)
    d.text((22,114),'тел. 555-0142',font=font(48,hand=True),fill=(75,64,52,189))
    return ink
def notebook(im,p):
    dest=np.array([(328,752),(681,641),(724,735),(371,846)])
    stamp=note_ink()
    c=perspective(dest,[(0,0),(560,0),(560,187),(0,187)])
    layer=stamp.transform(S,Image.Transform.PERSPECTIVE,c,Image.Resampling.BICUBIC)
    im.paste(layer,mask=layer.getchannel('A'))
    z=1.15+.035*p;u=1-1/z
    return im.resize(S,Image.Resampling.LANCZOS,box=(520*u,834*u,1080-(1080-520)*u,1920-(1920-834)*u))

def restore_freeze(master,out):
    # Both cuts have independent keyframes at the entry and exit of this hold.
    # Preserve the approved image and its exact compressed packet sequence.
    with TemporaryDirectory(dir=out.resolve().parent) as tmp:
        folder=Path(tmp)
        for src,prefix in [(out,'film'),(master,'approved')]:
            sp.run(['ffmpeg','-v','error','-y','-i',str(src),'-map','0:v','-c','copy',
                    '-f','segment','-segment_times','27.1,28.1','-segment_time_delta','0.016',
                    '-reset_timestamps','1','-avoid_negative_ts','disabled',str(folder/(prefix+'%d.mp4'))],check=True)
        listing=folder/'concat.txt'
        listing.write_text("ffconcat version 1.0\nfile 'film0.mp4'\nduration 27.1\nfile 'approved1.mp4'\nduration 1.0\nfile 'film2.mp4'\n",encoding='ascii')
        patched=folder/'final.mp4'
        sp.run(['ffmpeg','-v','error','-f','concat','-safe','0','-i',str(listing),'-i',str(master),
                '-map','0:v','-map','1:a','-c','copy','-movflags','+faststart',str(patched)],check=True)
        patched.replace(out)

def render(lib,master,out):
    @lru_cache(None)
    def asset(key):
        files=list(lib.rglob('*'+key+'*.mp4'))
        if len(files)!=1:raise FileNotFoundError(f'{key}: {files}')
        return files[0]
    screen=Screen(asset('8882a444'))
    frozen=still(master,27.50)
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','1080x1920','-pix_fmt','rgb24','-r','30','-i','-','-i',str(master),'-map','0:v','-map','1:a','-c:a','copy','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-preset','fast','-threads','6','-crf','13','-force_key_frames','27.1,28.1','-movflags','+faststart',str(out)]
    enc=sp.Popen(cmd,stdin=sp.PIPE)
    try:
        for shot in edit['shots']:
            key=shot['source'];a,b=shot['start'],shot['end'];n=b-a
            use_master=key=='master'
            if key=='freeze':seq=(frozen for _ in range(n))
            else:
                src=master if use_master else asset('8882a444' if key.startswith('screen:') else 'b625bcb9' if key=='note' else key)
                seq=frames(src,a/FPS if use_master else shot['source_in'],n)
            for k,im in enumerate(seq):
                j=a+k;p=k/max(1,n-1)
                if key.startswith('screen:'):im=screen.draw(im,key.split(':')[1],j,p)
                elif key=='note':im=notebook(im,p)
                if key not in ('freeze','master'):
                    text,actor=labels[changes[bisect_right(changes,j)-1]]
                    if text:
                        chip=caption(text,actor);im.paste(chip,((1080-chip.width)//2,1467),chip)
                enc.stdin.write(im.tobytes())
            print(b,key,flush=True)
    finally:enc.stdin.close()
    if enc.wait():raise RuntimeError('Encode failed')
    restore_freeze(master,out)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--library',type=Path,default=HERE.parents[1]/'library')
    ap.add_argument('--master',type=Path,default=HERE/'reel-01-flow.mp4')
    ap.add_argument('--out',type=Path,default=HERE/'reel-01-cinema.mp4')
    args=ap.parse_args();render(args.library,args.master,args.out)
