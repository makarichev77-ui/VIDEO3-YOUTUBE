"""Fit the replaceable Russian guide tracks to the edit and build the review mix."""

import argparse
import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "handoff/ep02_workprint.json"
RATE = 48000


def decode(path, filters="anull"):
    data = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-af", filters, "-ac", "1",
         "-ar", str(RATE), "-f", "f32le", "-"], check=True, stdout=subprocess.PIPE,
    ).stdout
    return np.frombuffer(data, dtype="<f4")


def place(layer, sound, start, gain):
    offset = round(start * RATE)
    available = min(len(sound), len(layer)-offset)
    layer[offset:offset+available] += sound[:available] * gain


def guide_text(text):
    wrapped = [text]
    if len(text) > 33 and " " in text:
        words = text.split()
        split = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i]))-len(text)/2))
        wrapped = [" ".join(words[:split]), " ".join(words[split:])]
    return r"\N".join(wrapped)


def stamp(seconds):
    centis = round(seconds*100)
    minutes, rest = divmod(centis, 6000)
    return f"0:{minutes:02d}:{rest//100:02d}.{rest%100:02d}"


def synthesize(dialogue, output):
    """Write replaceable, offline takes using the installed Windows voices."""
    from html import escape
    from win32com.client import Dispatch

    output.mkdir(parents=True, exist_ok=True)
    voice = Dispatch("SAPI.SpVoice")
    irina = next(token for token in voice.GetVoices() if token.GetAttribute("Language") == "419")
    pavel = Dispatch("SAPI.SpObjectToken")
    try:
        pavel.SetId(r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens\MSTTS_V110_ruRU_PavelM")
        voice.Voice = pavel
    except Exception:
        pavel = irina
    styles = {"neighbor": (irina,1,1), "dimon": (pavel,1,3), "sanka": (pavel,1,0),
              "narrator": (pavel,1,-2), "vovan": (pavel,0,-1), "kolyan": (pavel,0,2)}
    for i, line in enumerate(dialogue):
        token, rate, pitch = styles[line["speaker"]]
        voice.Voice = token
        voice.Rate = rate
        stream = Dispatch("SAPI.SpFileStream")
        path = output / f"line_{i:02}.wav"
        stream.Open(str(path), 3, False)
        try:
            voice.AudioOutputStream = stream
            voice.Speak(f'<pitch absmiddle="{pitch}">{escape(line["text"])}</pitch>', 8)
        finally:
            stream.Close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--synthesize", action="store_true")
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    if args.synthesize:
        synthesize(plan["dialogue"], work/"takes")
    length = plan["seconds"] * RATE
    voice = np.zeros(length, dtype="float32")
    bed = np.zeros_like(voice)
    lips = {}
    events = []
    for i, line in enumerate(plan["dialogue"]):
        start, end = line["start"], line["end"]
        width = end-start-.10
        path = work / "takes" / f"line_{i:02}.wav"
        if not path.is_file():
            path = ROOT / "assets/ep02/takes" / path.name
        take = decode(path)
        active = np.flatnonzero(np.abs(take) > .006)
        if active.size == 0:
            raise ValueError(f"Silent voice take: {path}")
        # Keep the entire utterance, using a little extra time before accelerating it.
        trim_a = max(0, active[0]-1200)/RATE
        trim_b = min(len(take), active[-1]+2200)/RATE
        tempo = max(1.0, (trim_b-trim_a)/width)
        if tempo > 1.28:
            print(f"Guide cue {i+1}: consider shortening the line ({tempo:.2f}x).")
        chain = f"atrim=start={trim_a}:end={trim_b},atempo={tempo},highpass=f=85"
        if line["speaker"] == "tape":
            chain += ",highpass=f=260,lowpass=f=3100,aecho=0.8:0.6:32:0.15"
        spoken = decode(path, chain).copy()
        spoken *= .48 / max(.05, np.max(np.abs(spoken)))
        fade = min(320, len(spoken)//2)
        spoken[-fade:] *= np.linspace(1, 0, fade)
        place(voice, spoken, start, 1)
        actual_end = min(plan["seconds"], start+len(spoken)/RATE+.18)
        events.append(f"Dialogue: 0,{stamp(start)},{stamp(max(actual_end,end))},Guide,,0,0,0,,"
                      + guide_text(line["text"]))
        keys = lips.setdefault(line["speaker"], [])
        keys.append([round(start*30),0,0])
        for sample in range(0,len(spoken),RATE//30):
            batch = spoken[sample:sample+RATE//30]
            rms = float(np.sqrt(np.mean(batch**2)))
            opened = max(0, min(.82, (rms-.010)*6.8))
            keys.append([round((start+sample/RATE)*30)+1, round(opened,3), round(opened*.31,3)])
        keys.append([round((start+len(spoken)/RATE)*30)+2,0,0])
    rng = np.random.default_rng(1979)
    wind=decode(ROOT/"audio/sfx/sfx_courtyard_wind.wav","highpass=f=70,lowpass=f=2400")
    bed+=np.resize(wind,length)*(.035/max(.02,float(np.max(np.abs(wind)))))
    chord=decode(ROOT/"audio/sfx/sfx_guitar_chords.wav","lowpass=f=1300")[:int(1.7*RATE)]
    place(bed,chord*np.linspace(1,0,len(chord))**2,.12,.19)
    for at, duration, level, frequency in ((.08,.12,.08,470), (4.11,.22,.07,64),
            (15.08,.27,.055,320), (34.87,.27,.09,92), (36.14,.33,.14,60),
            (38.84,.38,.07,110), (41.26,.24,.055,95), (53.68,.17,.08,280)):
        t = np.arange(round(duration*RATE))/RATE
        rolloff = np.exp(-3.7*t/duration) * np.minimum(1,t/.008)
        wobble = np.sin(2*math.pi*(frequency*t - (frequency*.20/duration)*t*t))
        place(bed, (wobble*.68+rng.normal(0,.27,len(t)))*rolloff, at, level)
    t = np.arange(length)/RATE
    drone = (np.sin(2*math.pi*49.0*t)+.47*np.sin(2*math.pi*73.42*t))*.016
    bed += drone*np.clip((t-13)/5,0,1)*np.clip((plan["seconds"]-t)/2,0,1)
    # Window the RMS so the garage sound recedes smoothly under the scratch track.
    block = RATE//20
    level = np.sqrt(np.mean(voice.reshape(-1, block)**2, axis=1))
    smoothed = np.convolve(np.clip(level*12,0,.7), np.ones(7)/7, mode="same")
    bed *= 1-np.interp(np.arange(length), np.arange(len(level))*block, smoothed)
    mix = np.clip(voice + bed, -.89, .89)
    with wave.open(str(work/"guide_mix.wav"), "wb") as file:
        file.setparams((2,2,RATE,0,"NONE","not compressed"))
        file.writeframes(np.repeat((mix*32767).astype("<i2"),2).tobytes())
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Guide,Arial,49,&H00FFFAEF,&H00FFFFFF,&H00211913,&H90151412,-1,0,0,0,100,100,0,0,1,3.8,1,2,70,70,279,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    next_title=plan["next_episode"]
    events.append(f"Dialogue: 1,{stamp(53.42)},{stamp(plan['seconds'])},Guide,,0,0,0,,"
                  +r"{\an8\pos(540,235)\fad(180,0)\fs39}СЕРИЯ 03\N"
                  +r"{\fs58}"+next_title)
    (work/"guide.ass").write_text(header+"\n".join(events)+"\n", encoding="utf-8")
    (work/"guide_lipsync.json").write_text(json.dumps(lips), encoding="utf-8")


if __name__ == "__main__":
    main()
