"""Synthesize paw contacts and feather movement against snow and garage ambience."""
import wave

import numpy as np

from ep01_animal_timing import paw_contacts, wing_downstrokes
from ep01_timeline import DURATION, FPS, OPENING_FRAMES

RATE = 48000
DOG_SHOT = (617,659)
BIRD_SHOT = (734,789)


def noise(rng, length, low, high):
    bins = np.fft.rfftfreq(length,1/RATE)
    rolloff = (1-np.exp(-(bins/low)**2))*np.exp(-(bins/high)**2)
    raw = np.fft.irfft(np.fft.rfft(rng.standard_normal(length))*rolloff,n=length)
    return raw/max(.001,np.std(raw))


def paw(rng, secondary):
    t = np.arange(round(.091*RATE))/RATE
    hit = (1-np.exp(-t/.0017))*np.exp(-t/.019)
    roll = np.maximum(0,(t-.012)/.018)*np.exp(-np.maximum(0,t-.012)/.012)
    thud = np.sin(2*np.pi*rng.uniform(126,171)*t)*np.exp(-t/.017)
    grains = noise(rng,len(t),700,4200)
    grit = noise(rng,len(t),1400,5800)
    return (.61 if secondary else 1)*(.0055*thud*hit+.0061*grains*hit+.0064*grit*roll)


def feathers(rng):
    t = np.arange(round(.152*RATE))/RATE
    sweep = (t/.039)**2*np.exp(-t/.019)
    trailing = np.maximum(0,(t-.027)/.027)**2*np.exp(-np.maximum(0,t-.027)/.019)
    return (.027*sweep*noise(rng,len(t),130,1050)
            +.0135*trailing*noise(rng,len(t),500,4000))


def tape_transport(rng, *, release=False):
    """A soft plastic latch and a short trace of the tape mechanism."""
    t=np.arange(round(.24*RATE))/RATE
    hit=(1-np.exp(-t/.0013))*np.exp(-t/.013)
    lever=.015*hit*noise(rng,len(t),650,5100)
    motor=(np.sin(2*np.pi*(122*t-138*t*t))+.23*np.sin(2*np.pi*241*t))
    motor=.0075*motor*(1-np.exp(-t/.008))*np.exp(-t/(.053 if release else .092))
    outside=noise(rng,len(t),240,1500)
    return lever + motor + .0013*outside*(t/.05)*np.exp(-t/.035)


def render_foley(path):
    rng = np.random.default_rng(8159)
    mix = np.zeros((DURATION*RATE,2))

    def place(waveform, frame, pan, gain):
        # Blender frame 1 is the first frame in the 30 fps movie.
        start = round((frame-1)*RATE/FPS)
        weight = np.sqrt([1-pan,pan])
        # Taper the sample end or any cut that happens inside an audible beat.
        waveform = waveform.copy()
        waveform[-480:] *= np.linspace(1,0,480)
        mix[start:start+len(waveform)] += waveform[:,None]*weight*gain

    for idx, frame in enumerate(paw_contacts(*DOG_SHOT)):
        pan = .53+idx*.047
        place(paw(rng,False),frame,pan,1+idx*.09)
        place(paw(rng,True),frame+.65,pan-.04,1+idx*.09)
    for bird,spread in enumerate((-.13,-.055,.005,.085,.15)):
        for frame in wing_downstrokes(BIRD_SHOT[0]+1,BIRD_SHOT[1]-3,bird):
            travel=(frame-BIRD_SHOT[0])/(BIRD_SHOT[1]-BIRD_SHOT[0])
            strength=(.51+.49*np.sin(np.pi*travel))*rng.uniform(.72,1.14)
            place(feathers(rng),frame-1,.46+spread+.18*travel,strength)
    place(tape_transport(rng),1.6,.47,1.1)
    place(tape_transport(rng),OPENING_FRAMES-7,.54,.42)
    place(tape_transport(rng,release=True),DURATION*FPS-17,.50,.92)
    with wave.open(str(path),"wb") as stream:
        stream.setparams((2,2,RATE,0,"NONE","not compressed"))
        stream.writeframes(np.rint(np.clip(mix,-1,1)*32767).astype("<i2").tobytes())
