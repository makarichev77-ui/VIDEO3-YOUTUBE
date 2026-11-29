import numpy as np
import wave
from pathlib import Path

SFX_DIR = Path("C:/Users/dmaka/.gemini/antigravity/scratch/VIDEO3-YOUTUBE/audio/sfx")
SFX_DIR.mkdir(parents=True, exist_ok=True)
SR = 48000

def write_wav(path, data, sr=SR):
    # Normalize to -1.0 dBFS
    max_val = np.max(np.abs(data))
    if max_val > 0:
        data = data / max_val * 0.89  # -1 dBFS
    samples = (data * 32767).astype(np.int16)
    with wave.open(str(path), 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(samples.tobytes())
    print(f"Generated {path.name}: {len(data)/sr:.2f}s")

# 1. Cassette tape rattle & pencil winding clicks (2.5s)
def gen_cassette_clicks():
    dur = 2.5
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    audio = np.random.normal(0, 0.02, len(t)) # tape hiss
    # Add rhythmic plastic gear ratchet clicks
    click_times = np.arange(0.1, 2.4, 0.08) # 12 clicks per sec
    for ct in click_times:
        idx = int(ct * SR)
        click_len = int(0.015 * SR)
        if idx + click_len < len(audio):
            click_env = np.exp(-np.linspace(0, 10, click_len))
            click_tone = np.sin(2 * np.pi * 1800 * np.linspace(0, 0.015, click_len))
            audio[idx:idx+click_len] += click_tone * click_env * 0.35
    write_wav(SFX_DIR / "sfx_cassette_pencil.wav", audio)

# 2. Portal wormhole transition whoosh (5.0s)
def gen_portal_whoosh():
    dur = 5.0
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    # Sweeping frequency from 80Hz up to 1200Hz and back down with flange/phase modulation
    freq = 60 + 800 * (t / dur)**2
    phase = 2 * np.pi * np.cumsum(freq) / SR
    drone = np.sin(phase) * (1 + 0.3 * np.sin(2 * np.pi * 8 * t))
    # Wind/filtered noise sweep
    noise = np.random.normal(0, 0.2, len(t))
    env = np.sin(np.pi * t / dur)**2
    audio = (drone * 0.4 + noise * 0.3) * env
    write_wav(SFX_DIR / "sfx_portal_whoosh.wav", audio)

# 3. Courtyard winter wind & distant room ambience (15.0s)
def gen_courtyard_wind():
    dur = 15.0
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    # Pinkish filtered wind rumble
    b = np.random.normal(0, 0.1, len(t))
    # Smooth moving average to simulate low wind gusts
    kernel = np.ones(int(SR * 0.05)) / int(SR * 0.05)
    wind = np.convolve(b, kernel, mode='same')
    # Modulate wind gust amplitude
    gust = 0.5 + 0.5 * np.sin(2 * np.pi * 0.15 * t)
    audio = wind * gust * 1.5
    write_wav(SFX_DIR / "sfx_courtyard_wind.wav", audio)

# 4. Garage metal wrench clatter & engine sputter (3.0s)
def gen_garage_clank():
    dur = 3.0
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    audio = np.zeros(len(t))
    # Metal hits at 0.5s, 1.2s, 1.8s
    for ht in [0.4, 0.7, 1.5]:
        idx = int(ht * SR)
        hit_len = int(0.2 * SR)
        if idx + hit_len < len(audio):
            th = np.linspace(0, 0.2, hit_len)
            metal = (np.sin(2*np.pi*920*th) + 0.7*np.sin(2*np.pi*1450*th) + 0.5*np.sin(2*np.pi*2800*th)) * np.exp(-18 * th)
            audio[idx:idx+hit_len] += metal * 0.6
    write_wav(SFX_DIR / "sfx_garage_clank.wav", audio)

# 5. Acoustic guitar chords: Am (La-minor) Russian courtyard strumming (4.0s)
def gen_guitar_chords():
    dur = 4.0
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    audio = np.zeros(len(t))
    # Am chord frequencies: A2 (110), E3 (164.8), A3 (220), C4 (261.6), E4 (329.6)
    am_freqs = [110.0, 164.81, 220.0, 261.63, 329.63]
    # Dm chord frequencies: D3 (146.8), A3 (220), D4 (293.7), F4 (349.2)
    dm_freqs = [146.83, 220.0, 293.66, 349.23]
    # Strum times
    strums = [(0.2, am_freqs), (1.1, am_freqs), (2.0, dm_freqs), (2.8, am_freqs)]
    for st, freqs in strums:
        idx = int(st * SR)
        for i, f in enumerate(freqs):
            # Arpeggiated finger strum delay (15ms between strings)
            s_idx = idx + int(i * 0.018 * SR)
            chord_len = int(1.2 * SR)
            if s_idx + chord_len < len(audio):
                tc = np.linspace(0, 1.2, chord_len)
                # Karplus-Strong / pluck-like harmonic decay
                pluck = (np.sin(2*np.pi*f*tc) + 0.5*np.sin(2*np.pi*2*f*tc) + 0.25*np.sin(2*np.pi*3*f*tc)) * np.exp(-4.5 * tc)
                audio[s_idx:s_idx+chord_len] += pluck * 0.2
    write_wav(SFX_DIR / "sfx_guitar_chords.wav", audio)

# 6. Balcony window creak & pickle jar clink (2.5s)
def gen_window_jar():
    dur = 2.5
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    audio = np.zeros(len(t))
    # Wooden frame squeak (0.1s - 0.7s)
    idx_w = int(0.1 * SR)
    len_w = int(0.6 * SR)
    tw = np.linspace(0, 0.6, len_w)
    squeak = np.sin(2*np.pi*(650 + 200*np.sin(2*np.pi*14*tw))*tw) * np.exp(-3*tw)
    audio[idx_w:idx_w+len_w] += squeak * 0.35
    # Glass jar lid pop & clink at 0.9s
    idx_j = int(0.9 * SR)
    len_j = int(0.3 * SR)
    tj = np.linspace(0, 0.3, len_j)
    glass = (np.sin(2*np.pi*2450*tj) + 0.8*np.sin(2*np.pi*3890*tj)) * np.exp(-22*tj)
    audio[idx_j:idx_j+len_j] += glass * 0.5
    write_wav(SFX_DIR / "sfx_window_jar.wav", audio)

# 7. Cliffhanger suspense sting & crowbar metallic hit (7.0s)
def gen_cliffhanger_sting():
    dur = 7.0
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    # Low suspense drone rising (55Hz to 110Hz)
    freq = 55 + 55 * (t / dur)**1.8
    phase = 2 * np.pi * np.cumsum(freq) / SR
    drone = np.sin(phase) * (0.3 + 0.7 * (t / dur))
    # Crowbar metallic impact at 2.0s
    idx_c = int(2.0 * SR)
    len_c = int(1.5 * SR)
    tc = np.linspace(0, 1.5, len_c)
    crowbar = (np.sin(2*np.pi*480*tc) + 0.7*np.sin(2*np.pi*730*tc) + 0.4*np.sin(2*np.pi*1620*tc)) * np.exp(-6*tc)
    # Build up to final dramatic chord hit at 6.2s
    idx_end = int(6.2 * SR)
    len_end = int(0.8 * SR)
    te = np.linspace(0, 0.8, len_end)
    hit = (np.sin(2*np.pi*65*te) + np.sin(2*np.pi*130*te) + 0.5*np.sin(2*np.pi*260*te)) * np.exp(-5*te)
    
    audio = drone * 0.4
    if idx_c + len_c < len(audio):
        audio[idx_c:idx_c+len_c] += crowbar * 0.5
    if idx_end + len_end < len(audio):
        audio[idx_end:idx_end+len_end] += hit * 0.7
    write_wav(SFX_DIR / "sfx_cliffhanger_sting.wav", audio)

if __name__ == "__main__":
    print("Generating bespoke SFX assets...")
    gen_cassette_clicks()
    gen_portal_whoosh()
    gen_courtyard_wind()
    gen_garage_clank()
    gen_guitar_chords()
    gen_window_jar()
    gen_cliffhanger_sting()
    print("All SFX generated successfully!")
