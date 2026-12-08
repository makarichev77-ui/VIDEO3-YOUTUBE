"""Speech animation on the moving, frontal Flow takes of the two puppets."""
from functools import lru_cache

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, label
from scipy.signal import correlate
from numpy.lib.stride_tricks import sliding_window_view

from director_faces import soft_ellipse


class FlowActor:
    def __init__(self, role, get_frame):
        self.role = role
        self.get_frame = get_frame
        self.width, self.height = (267, 171) if role == "host" else (255, 195)
        self.mask = soft_ellipse((self.width, self.height), (self.width/2,self.height/2),
                                 (self.width/2-1,self.height/2-1), .30)
        alpha = np.asarray(self.mask)
        self.edge = (alpha > 15) & (alpha < 70)
        if role == "host":
            neutral = get_frame(3.21).resize((360,640)).convert("L")
            self.nose = np.array(neutral.crop((177,272,210,308)),float)
            self.nose -= self.nose.mean()
            times = [3.21, 1.54, 1.27, 1.17, 2.19, 1.84, 1.03]
        else:
            times = [2.54, .16, 1.93, .49, .85, 1.8, 1.57]
        self.patches = []
        for t in times:
            frame = get_frame(t)
            x,y = self.origin(frame)
            self.patches.append(frame.crop((x,y,x+self.width,y+self.height)))
        self.lookup = (0,0,1,1,2,3,3,4,4,1,5,6,2,1,1,4)

    def origin(self, frame):
        if self.role == "host":
            region = np.asarray(frame.crop((435,738,738,963)).resize((101,75)).convert("L"),float)
            nh,nw = self.nose.shape
            windows = sliding_window_view(region,(nh,nw))
            # Normalize each candidate to track the nose through small lighting shifts.
            mean = windows.mean(axis=(-1,-2))
            sq = (windows**2).mean(axis=(-1,-2))
            corr = correlate(region,self.nose,mode="valid",method="fft") / np.sqrt(np.maximum(1,sq-mean**2))
            dy,dx = np.unravel_index(np.argmax(corr),corr.shape)
            cx = 435 + (dx+14)*3
            cy = 738 + (dy+53)*3
        else:
            area = np.asarray(frame.crop((396,1041,666,1194)).resize((135,77)).convert("L"),float)
            darkness = gaussian_filter(area,6) - area
            weights = np.maximum(0,darkness-8)**1.45
            # Find the central mouth, excluding the occasional edge of a moving eye.
            weights[:12] = weights[-5:] = 0
            vertical,horizontal = np.indices(weights.shape)
            weights *= np.exp(-((horizontal-65)/51)**4 - ((vertical-42)/35)**4)
            cx = 396 + 2*(weights*horizontal).sum()/max(1,weights.sum())
            cy = 1041 + 2*(weights*vertical).sum()/max(1,weights.sum())
        return round(cx-self.width/2),round(cy-self.height/2)

    @lru_cache(maxsize=256)
    def blend(self,a,b,w):
        return np.asarray(Image.blend(self.patches[self.lookup[a]],self.patches[self.lookup[b]],w/8),dtype=np.int16)

    def apply(self,image,pose):
        x,y = self.origin(image)
        target = np.asarray(image.crop((x,y,x+self.width,y+self.height)),dtype=np.int16)
        face = self.blend(*pose)
        match = np.median((target-face)[self.edge],axis=0)
        patch = Image.fromarray(np.uint8(np.clip(face+match,0,255)))
        image.paste(patch,(x,y),self.mask)
