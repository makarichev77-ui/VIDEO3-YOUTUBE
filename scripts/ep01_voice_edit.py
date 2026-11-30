"""Edit original-rate Gemini takes and bake their speech envelopes at picture rate."""
import json
import math
from pathlib import Path
import wave

import numpy as np

from ep01_timeline import DURATION, FPS

AUDIO = Path(__file__).resolve().parents[1] / "audio"


def trimmed(path):
    with wave.open(str(path)) as wav:
        rate = wav.getframerate()
        raw = np.frombuffer(wav.readframes(wav.getnframes()), "<i2").astype(float)/32768
    step = rate//100
    power = np.array([np.sqrt(np.mean(raw[i:i+step]**2)) for i in range(0,len(raw),step)])
    sounding = np.flatnonzero(power > max(.0015,np.percentile(power,90)*.018))
    if not len(sounding):
        raise ValueError(f"Empty take {path.name}")
    audio = raw[max(0,(sounding[0]-4)*step):min(len(raw),(sounding[-1]+8)*step)]
    fade = np.linspace(0,1,rate//200)
    audio[:len(fade)] *= fade
    audio[-len(fade):] *= fade[::-1]
    gain = min(.14/max(.01,np.percentile(power[sounding],65)), .92/max(abs(audio)))
    return rate, audio*gain


def build():
    score = json.loads((AUDIO/"episode_01_dialogue.json").read_text(encoding="utf8"))
    if (score["fps"],score["seconds"]) != (FPS,DURATION):
        raise ValueError("Dialogue and picture timelines disagree")
    sr, fps = 48000, FPS
    voice = np.zeros(sr*DURATION)
    keys = {cast: [[1,0,0]] for cast in score["cast"] if cast!="narrator"}
    prev_end = 0
    for line in score["lines"]:
        rate, raw = trimmed(AUDIO/"gemini"/(line["id"]+".wav"))
        start = round(sr*line["start"])
        samples = np.interp(np.arange(round(len(raw)*sr/rate))*rate/sr,np.arange(len(raw)),raw)
        end = start+len(samples)
        if start < prev_end or end > len(voice) or end/sr > line["end"]+.01:
            raise ValueError(f'{line["id"]} needs {len(raw)/rate:.2f}s at original speed')
        voice[start:end] = samples
        prev_end = end
        if line["cast"] not in keys:
            continue
        curve=keys[line["cast"]]
        first=int(line["start"]*fps)+1
        curve.append([first-1,0,0])
        rounding = 0.0
        last=math.ceil(end/sr*fps)+1
        for frame in range(first,last):
            center=round((frame-.5)*sr/fps)+sr//120
            section=voice[max(start,center-sr//60):min(end,center+sr//60)]
            rms=np.sqrt(np.mean(section**2)) if section.size else 0
            value=min(.98,max(0,(rms-.008)/.20)**.75)
            # Lower resonances favor a rounded pose. Smooth the envelope across
            # frames so consonants do not make the lip corners flicker.
            target = 0.0
            if value>.14 and section.size>sr//60:
                power=np.abs(np.fft.rfft(section*np.hanning(section.size)))**2
                freq=np.fft.rfftfreq(section.size,1/sr)
                low=power[(freq>=270)&(freq<=980)].sum()
                high=power[(freq>=1060)&(freq<=2950)].sum()
                target=np.clip((math.log10((low+1e-6)/(high+1e-6))-.1)/1.45,0,1)*value
            rounding=.58*rounding+.42*target
            curve.append([frame,round(value,3),round(rounding,3)])
        curve.append([last,0,0])
    (AUDIO/"episode_01_lipsync.json").write_text(json.dumps(keys,separators=(",",":"))+"\n")
    dest=AUDIO/"episode_01_voice.wav"
    with wave.open(str(dest),"wb") as out:
        out.setparams((2,2,sr,0,"NONE","not compressed"))
        out.writeframes(np.repeat(np.rint(voice*32767).astype("<i2"),2).tobytes())
    return dest
