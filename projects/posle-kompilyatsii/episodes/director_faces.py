"""Play Russian speech through photographed mouth positions."""
from functools import lru_cache
import json
import math
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter1d, label, map_coordinates
from scipy.spatial import Delaunay

ASSETS = Path(__file__).with_name("director-assets")
RATE, FPS = 24000, 60
VOWELS = "аеёиоуыэюя"
GROUPS = {"мбп": 1, "ая": 5, "еэ": 7, "ийы": 8, "оё": 10, "ую": 11,
          "вф": 12, "лтдн": 13, "сзц": 14, "шжчщ": 15}


def shape(character):
    return next((value for letters, value in GROUPS.items() if character in letters), 3)


def speech_poses(text, samples, length):
    """Align the supplied words to recorded activity and likely sound changes."""
    hop = RATE // 100
    data = np.pad(samples, (0, -len(samples) % hop)).reshape(-1, hop)
    rms = gaussian_filter1d(np.sqrt(np.mean(data ** 2, axis=1)), .85)
    rms = np.clip(rms / max(.018, np.quantile(rms, .92)), 0, 1)
    high = np.clip(np.sqrt(np.mean(np.diff(data, axis=1)**2, axis=1)) /
                   np.maximum(.006, np.sqrt(np.mean(data ** 2, axis=1))), 0, 1)
    phones = []
    for token in re.findall(r"[а-яё]+|[,.!?—]", text.lower()):
        if token in ",.!?—":
            phones.append((0, .13 if token == "," else .23, "rest"))
            continue
        if phones and phones[-1][2] != "rest":
            phones.append((0, .045, "separator"))
        for letter in token:
            if letter in "ьъ":
                continue
            mode = "vowel" if letter in VOWELS else ("seal" if letter in "мбп" else
                   "hiss" if letter in "сзцшжчщфх" else "other")
            dur = {"vowel": .112, "seal": .059, "hiss": .072, "other": .064}[mode]
            phones.append((shape(letter), dur, mode))
    while phones and phones[-1][2] == "rest":
        phones.pop()

    cost = {"vowel": .66 * (1-rms)**2 + .28*high,
            "seal": .14 + .30*rms, "hiss": .19*(1-high) + .09*(1-rms),
            "other": .14*(1-rms), "rest": 1.1*rms, "separator": .35*rms}
    cumulative = {key: np.r_[0, np.cumsum(value)] for key, value in cost.items()}
    total = sum(dur for _,dur,_ in phones)
    n = len(data)
    now = {0: (0.0, ())}
    expected = 0.
    for index, (_, duration, mode) in enumerate(phones):
        desired = duration * n / total
        expected += desired
        sofar = {}
        low = 1 if mode in ("rest", "separator") else 2
        high_bound = math.ceil(desired * (3.4 if mode == "rest" else 2.45) + 3)
        floor = max(0, round(expected - 31))
        ceil = min(n, round(expected + 31))
        for start,(value, track) in now.items():
            end_lo = max(start + low, floor)
            end_hi = min(start + high_bound, ceil)
            if index == len(phones)-1:
                end_lo = end_hi = n
            for end in range(end_lo, end_hi+1):
                dt = end-start
                if dt < low:
                    continue
                residual = (.2 if mode == "rest" else .45) * ((dt-desired) / max(desired, 3))**2
                score = value + residual + cumulative[mode][end]-cumulative[mode][start]
                if end not in sofar or score < sofar[end][0]:
                    sofar[end] = (score, track+(end,))
        now = sofar
        if not now:
            break
    if n in now and len(now[n][1]) == len(phones):
        bounds = [0, *now[n][1]]
    else:
        bounds = [0, *np.rint(np.cumsum([p[1] for p in phones])*n/total).astype(int)]
    centers = [(-.02, 0)]
    for i, (viseme, _, mode) in enumerate(phones):
        a,b = bounds[i], bounds[i+1]
        center = (a+b)/2
        if mode == "vowel" and b > a:
            center = .68*center + .32*(a+np.argmax(rms[a:b]))
            if viseme == 5 and rms[min(n-1,round(center))] < .53:
                viseme = 4
        if mode == "seal":
            center = .60*a + .40*b
        if mode == "rest" and (b-a)>11:
            centers.extend(((a/100+.025,0), (b/100-.022,0)))
        elif mode != "separator":
            centers.append((center/100, viseme))
    centers.extend(((len(samples)/RATE+.035,0),(length/FPS+.1,0)))
    times = [entry[0] for entry in centers]
    frames=[]
    for frame in range(length):
        t = frame/FPS
        i = min(len(times)-2,max(0,np.searchsorted(times,t,side="right")-1))
        a, pa = centers[i]
        b, pb = centers[i+1]
        q = float(np.clip((t-a)/max(.001,b-a),0,1))
        q = q*q*(3-2*q)
        if t>=len(samples)/RATE+.045:
            frames.append((0,0,0))
        else:
            frames.append((pa,pb,round(q*8)))
    return frames


def soft_ellipse(size, center, radii, softness=.28):
    y,x=np.mgrid[:size[1],:size[0]]
    distance=np.sqrt(((x-center[0])/radii[0])**2+((y-center[1])/radii[1])**2)
    a=np.clip((1-distance)/softness,0,1)
    return Image.fromarray(np.uint8(255*a*a*(3-2*a)))


def blink(image, eyes, amount):
    """Close the lids within a feathered eye region anchored at the canthi."""
    if amount < .025:
        return
    for cx,cy,rx,ry in eyes:
        rect=(cx-rx,cy-ry,cx+rx,cy+ry)
        eye=np.asarray(image.crop(rect))
        y,x=np.mgrid[-ry:ry,-rx:rx]
        lateral=np.clip(1.14*(1-(abs(x)/rx)**2),0,1)
        opening=ry*.59
        half=opening*(1-.89*amount*lateral)
        dist=abs(y)
        source=np.where(dist<half,dist*opening/half,
                        opening+(dist-half)*(ry-opening)/(ry-half))
        sy=np.clip(ry+np.sign(y)*source,0,2*ry-1)
        lo=sy.astype(int)
        r=(sy-lo)[:,:,None]
        patch=eye[lo,x+rx]*(1-r)+eye[np.minimum(lo+1,2*ry-1),x+rx]*r
        mask=soft_ellipse((2*rx,2*ry),(rx,ry),(rx,ry),.25)
        image.paste(Image.fromarray(np.uint8(patch)),rect[:2],mask)


class Mouth:
    def __init__(self, plate, box, images, landmarks, eyes):
        self.plate, self.box, self.images = plate, box, images
        self.points = np.asarray(landmarks)
        self.eyes = eyes
        self.y,self.x=np.mgrid[:images[0].height,:images[0].width]
        self.between=lru_cache(maxsize=240)(self._between)

    def _between(self,a,b,weight):
        if not weight or a==b:
            return self.images[a]
        if weight==8:
            return self.images[b]
        mix=weight/8.
        pa,pb=self.points[[a,b]]
        coordinates=pa*(1-mix)+pb*mix
        tri=Delaunay(coordinates)
        xy=np.stack((self.x.ravel(),self.y.ravel()),axis=1)
        index=tri.find_simplex(xy)
        trans=tri.transform[index]
        w=np.einsum("nij,nj->ni",trans[:,:2,:],xy-trans[:,2,:])
        w=np.c_[w,1-w.sum(axis=1)]
        verts=tri.simplices[index]
        def warp(image,geometry):
            pos=np.einsum("ni,nij->nj",w,geometry[verts]).T[::-1]
            return np.stack([map_coordinates(c,pos,order=1,mode="nearest").reshape(self.x.shape)
                             for c in np.asarray(image,float).transpose(2,0,1)],axis=2)
        result=warp(self.images[a],pa)*(1-mix)+warp(self.images[b],pb)*mix
        return Image.fromarray(np.uint8(np.clip(result,0,255)))

    def frame(self, pose, seconds, listening=False):
        image=self.plate.copy()
        image.paste(self.between(*pose),self.box[:2])
        blinks=(1.67,4.52,7.77) if listening else (2.31,5.08,8.35)
        amount=max(0.,*(1-abs(seconds-time)/.115 for time in blinks))
        blink(image,self.eyes,amount)
        return image


def host_mouth():
    plate=Image.open(ASSETS/"host-portrait.webp").convert("RGB")
    atlas=Image.open(ASSETS/"host-visemes.webp").convert("RGB")
    info=json.loads((ASSETS/"host-rig.json").read_text(encoding="utf-8"))
    tiles=[atlas.crop(((i%4)*165,(i//4)*101,(i%4+1)*165,(i//4+1)*101)) for i in range(16)]
    eyes=[(383,535,51,39),(530,530,43,38)]
    return Mouth(plate,tuple(info["mouth_box"]),tiles,info["poses"],eyes)


def mouth_bounds(image, box):
    pixels=np.asarray(image.crop(box),np.int16)
    dark=(pixels.max(axis=2)<105)&(pixels[:,:,1]<85)
    groups,n=label(dark)
    if not n:
        raise ValueError(f"No mouth in source area {box}")
    index=1+int(np.argmax(np.bincount(groups.ravel())[1:]))
    y,x=np.nonzero(groups==index)
    if len(x)<8:
        raise ValueError(f"Unclear mouth in source area {box}")
    return (box[0]+x.min(),box[1]+y.min(),box[0]+x.max()+1,box[1]+y.max()+1)


def mask_match(plate, donor, rect, center, radii, source, scale, angle):
    width,height=rect[2]-rect[0],rect[3]-rect[1]
    cx,cy=center
    sx,sy=source
    cos,sin=np.cos(angle)/scale,np.sin(angle)/scale
    coords=(cos,sin,sx-cos*cx-sin*cy,-sin,cos,sy+sin*cx-cos*cy)
    donor=donor.transform((width,height),Image.Transform.AFFINE,coords,Image.Resampling.BICUBIC)
    patch=plate.crop(rect)
    amount=soft_ellipse((width,height),center,radii,.22)
    alpha=np.asarray(amount,float)/255
    outer=(alpha>.1)&(alpha<.5)
    destination=np.asarray(patch,float)
    change=np.asarray(donor,float)
    corrected=change+np.median((destination-change)[outer],axis=0)
    return Image.composite(Image.fromarray(np.uint8(np.clip(corrected,0,255))),patch,amount)


def astra_mouth(plate, captures, shoulder=False):
    base_area=(347,1061,402,1109) if shoulder else (449,1102,587,1174)
    left,top,right,bottom=mouth_bounds(plate,base_area)
    cx,cy=(left+right)//2,top
    width,height=(60,48) if shoulder else (192,154)
    rect=(cx-width//2,cy-height//2,cx+width//2,cy+height//2)
    center=(width/2,height/2)
    neutral_size=right-left
    template=[]
    for i,im in enumerate(captures):
        region=(440,1063,642,1178) if i else (449,1102,587,1174)
        dl,dt,dr,db=mouth_bounds(im,region)
        natural=(dr-dl)
        target=(1.,.98,1.22,1.04,1.10,1.16)[i]
        scale=neutral_size*target/natural
        coordinates=((dl+dr)/2,dt)
        size=(width*.48,height*.48)
        patch=mask_match(plate,im,rect,center,size,coordinates,scale,-.10 if shoulder else .025)
        if i==0 and not shoulder:
            patch=plate.crop(rect)
        w=natural*scale
        h=max(3 if shoulder else 7,(db-dt)*scale)
        x,y=center
        features=[(0,0),(width/2,0),(width-1,0),(width-1,height/2),(width-1,height-1),
                  (width/2,height-1),(0,height-1),(0,height/2),
                  (x-w/2,y+h*.45),(x,y),(x+w/2,y+h*.46),(x,y+h),
                  (x,y-8 if shoulder else y-22)]
        template.append((patch,features))
    mapping=(0,0,1,1,1,2,2,3,3,1,4,4,3,1,1,5)
    poses,points=zip(*(template[i] for i in mapping))
    eyes=[(325,1038,26,32),(410,1024,24,28)] if shoulder else [(370,968,79,88),(664,970,77,91)]
    return Mouth(plate,rect,poses,points,eyes)
