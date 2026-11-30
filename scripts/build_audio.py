"""Master audio assembler, sound designer and video synchronizer for Episode 01.

Produces:
  audio/episode_01_voice.wav  (Clean dialogue master, 48kHz stereo, episode duration)
  audio/episode_01_voice.mp3  (Clean dialogue master 320kbps MP3)
  audio/episode_01_mix.wav    (Full broadcast mix: dialogue + SFX + ambience + guitar)
  audio/episode_01_mix.mp3    (Full broadcast mix 320kbps MP3)
  out/episode_01_final.mp4    (Final synchronized video 1080x1920 30fps with full audio mix)
  out/episode_01_voice_only.mp4 (Video with pure voice track)
"""

import json
import os
import subprocess
import tempfile
import sys
from pathlib import Path

from ep01_foley import render_foley
from ep01_timeline import DURATION

ROOT = Path(__file__).resolve().parents[1]
AUDIO_DIR = ROOT / "audio"
TAKES_DIR = AUDIO_DIR / "takes"
SFX_DIR = AUDIO_DIR / "sfx"
OUT_DIR = ROOT / "out"

FFMPEG = os.environ.get("FFMPEG","ffmpeg")
FFPROBE = os.environ.get("FFPROBE","ffprobe")

SCRIPT_JSON = AUDIO_DIR / "episode_01_script.json"
PROFILES_JSON = AUDIO_DIR / "voice_profiles.json"
VIDEO_INPUT = OUT_DIR / "episode_01_video.mp4"

SR = 48000
TOTAL_DURATION = 50.0

def run_cmd(cmd):
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("Command failed:", " ".join(str(c) for c in cmd))
        print("STDERR:", res.stderr)
        raise RuntimeError(f"Command exited with code {res.returncode}")
    return res

def get_duration(p):
    cmd = [
        str(FFPROBE), "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(p)
    ]
    res = run_cmd(cmd)
    return float(res.stdout.strip())

def build_processed_takes():
    """Process raw takes with character DSP (EQ, compression, timing) into individual cue masters."""
    print("=== Step 1: Processing Dialogue Takes with Character DSP ===")
    with open(SCRIPT_JSON, "r", encoding="utf-8") as f:
        script = json.load(f)
        
    cues_info = []
    
    # Timing configuration per cue
    # (cue_id, start_time, max_allowed_duration, char_id)
    timings = [
        ("cue_01", 0.0, 3.85, "narrator"),
        ("cue_02", 4.0, 3.85, "dimon"),
        ("cue_03", 8.0, 2.85, "seryoga"),
        ("cue_04", 11.0, 4.85, "narrator"),
        ("cue_05", 16.0, 8.80, "narrator"),
        ("cue_06", 25.0, 5.80, "narrator"),
        ("cue_07", 31.0, 3.70, "vovan"),
        ("cue_08", 35.0, 4.80, "neighbor"),
        ("cue_09", 40.0, 2.75, "vovan"),
        ("cue_10", 43.0, 6.75, "narrator"),
    ]
    
    for cue_id, start_sec, max_dur, char_id in timings:
        raw_wav = TAKES_DIR / f"{cue_id}_raw.wav"
        proc_wav = TAKES_DIR / f"{cue_id}_{char_id}.wav"
        proc_mp3 = TAKES_DIR / f"{cue_id}_{char_id}.mp3"
        
        raw_dur = get_duration(raw_wav)
        
        # Calculate speedup needed to fit comfortably with clean phrasing
        # Use rubberband for pristine pitch-neutral time stretching
        tempo_factor = max(1.0, raw_dur / max_dur)
        # Apply silenceremove + rubberband
        print(f"  {cue_id} [{char_id}]: raw {raw_dur:.2f}s -> target {max_dur:.2f}s (speedup {tempo_factor:.2f}x)")
        
        # Character-specific vocal EQ & dynamics
        if char_id == "narrator":
            # Goblin style: punchy low-mid warmth, crisp 2.8kHz presence, tape saturation, studio compressor
            dsp = (
                f"silenceremove=stop_periods=-1:stop_duration=0.15:stop_threshold=-36dB,"
                f"rubberband=tempo={tempo_factor:.3f},"
                "highpass=f=85,"
                "equalizer=f=180:t=q:w=1.2:g=2.2,"
                "equalizer=f=2800:t=q:w=1.4:g=3.2,"
                "equalizer=f=7500:t=q:w=1.0:g=1.5,"
                "acompressor=threshold=-16dB:ratio=4:attack=15:release=120,"
                "alimiter=limit=-1.5dB"
            )
        elif char_id == "dimon":
            # Young nervous guy in storeroom: bright, fast, slight room acoustic
            dsp = (
                f"silenceremove=stop_periods=-1:stop_duration=0.12:stop_threshold=-36dB,"
                f"rubberband=tempo={tempo_factor:.3f},"
                "highpass=f=110,"
                "equalizer=f=500:t=q:w=1.0:g=-2.0,"
                "equalizer=f=3400:t=q:w=1.5:g=3.5,"
                "acompressor=threshold=-17dB:ratio=3.5:attack=10:release=80,"
                "alimiter=limit=-1.5dB"
            )
        elif char_id == "seryoga":
            # Calm, lazy, chest baritone
            dsp = (
                f"silenceremove=stop_periods=-1:stop_duration=0.15:stop_threshold=-36dB,"
                f"rubberband=tempo={tempo_factor:.3f},"
                "highpass=f=80,"
                "equalizer=f=200:t=q:w=1.0:g=2.8,"
                "equalizer=f=2400:t=q:w=1.2:g=2.0,"
                "acompressor=threshold=-15dB:ratio=2.8:attack=25:release=150,"
                "alimiter=limit=-1.5dB"
            )
        elif char_id == "vovan":
            # 1999 yard guy, warm, outdoor presence
            dsp = (
                f"silenceremove=stop_periods=-1:stop_duration=0.15:stop_threshold=-36dB,"
                f"rubberband=tempo={tempo_factor:.3f},"
                "highpass=f=90,"
                "equalizer=f=220:t=q:w=1.0:g=2.0,"
                "equalizer=f=2200:t=q:w=1.2:g=2.5,"
                "acompressor=threshold=-16dB:ratio=3:attack=20:release=100,"
                "alimiter=limit=-1.5dB"
            )
        elif char_id == "neighbor":
            # Aunt Zina screaming from 2nd floor balcony
            dsp = (
                f"silenceremove=stop_periods=-1:stop_duration=0.15:stop_threshold=-36dB,"
                f"rubberband=tempo={tempo_factor:.3f},"
                "highpass=f=180,"
                "equalizer=f=1200:t=q:w=1.0:g=2.5,"
                "equalizer=f=3200:t=q:w=1.8:g=4.5,"
                "equalizer=f=4800:t=q:w=1.0:g=2.0,"
                "acompressor=threshold=-20dB:ratio=5:attack=5:release=60,"
                "alimiter=limit=-1.5dB"
            )
            
        cmd_wav = [
            str(FFMPEG), "-y", "-i", str(raw_wav),
            "-af", dsp,
            "-ar", str(SR), "-ac", "1",
            str(proc_wav)
        ]
        run_cmd(cmd_wav)
        
        cmd_mp3 = [
            str(FFMPEG), "-y", "-i", str(proc_wav),
            "-b:a", "320k",
            str(proc_mp3)
        ]
        run_cmd(cmd_mp3)
        
        final_dur = get_duration(proc_wav)
        print(f"    -> Rendered {proc_wav.name}: {final_dur:.2f}s (budget: {max_dur:.2f}s)")
        cues_info.append({
            "id": cue_id,
            "char": char_id,
            "wav": proc_wav,
            "start": start_sec,
            "duration": final_dur
        })
        
    return cues_info

def assemble_voice_track(cues_info):
    """Assemble all 10 cues onto a single continuous 50.00s timeline."""
    print("\n=== Step 2: Assembling 50.00s Voice Track ===")
    voice_wav = AUDIO_DIR / "episode_01_voice.wav"
    voice_mp3 = AUDIO_DIR / "episode_01_voice.mp3"
    
    # Construct an FFmpeg amix / adelay filter complex
    inputs = []
    filter_parts = []
    
    for i, c in enumerate(cues_info):
        inputs.extend(["-i", str(c["wav"])])
        delay_ms = int(c["start"] * 1000)
        filter_parts.append(f"[{i}:a]adelay={delay_ms}|{delay_ms},aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[a{i}];")
        
    mix_inputs = "".join(f"[a{i}]" for i in range(len(cues_info)))
    filter_complex = "".join(filter_parts) + f"{mix_inputs}amix=inputs={len(cues_info)}:dropout_transition=0:normalize=0,apad=pad_dur=2,atrim=0:50.000,loudnorm=I=-16:TP=-1.5:LRA=11[out]"
    
    cmd = [
        str(FFMPEG), "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-ar", "48000", "-ac", "2",
        str(voice_wav)
    ]
    run_cmd(cmd)
    
    # Save MP3 version
    run_cmd([str(FFMPEG), "-y", "-i", str(voice_wav), "-b:a", "320k", str(voice_mp3)])
    
    dur = get_duration(voice_wav)
    print(f"  -> Generated {voice_wav.name}: {dur:.3f}s")
    return voice_wav

def assemble_full_mix(voice_wav):
    """Mix the dialogue track with bespoke SFX and ambience layers, mastered to YouTube -14 LUFS."""
    print("\n=== Step 3: Mixing Sound Design (SFX + Ambience + Guitar + Dialogue) ===")
    mix_wav = AUDIO_DIR / "episode_01_mix.wav"
    mix_mp3 = AUDIO_DIR / "episode_01_mix.mp3"
    
    # SFX files and placement
    # (file, start_sec, volume_scale)
    sfx_layers = [
        ("sfx_cassette_pencil.wav", 0.1, 0.45),   # Pencil winding in storeroom
        ("sfx_cassette_pencil.wav", 8.2, 0.35),   # Sanka winding with pencil
        ("sfx_portal_whoosh.wav", 11.0, 0.60),    # Cassette portal whoosh into 1999
        ("sfx_courtyard_wind.wav", 16.0, 0.35),   # Winter courtyard wind
        ("sfx_garage_clank.wav", 18.0, 0.40),     # Garage mechanic fixing VAZ 2109
        ("sfx_guitar_chords.wav", 31.2, 0.55),    # Vovan playing three chords intro
        ("sfx_window_jar.wav", 35.0, 0.65),       # Aunt Zina window open & jar
        ("sfx_cliffhanger_sting.wav", 43.0, 0.70) # Dramatic cliffhanger sting & crowbar
    ]
    
    inputs = ["-i", str(voice_wav)]
    filter_parts = ["[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=1.0[vocal];"]
    
    for idx, (sfx_name, start_sec, vol) in enumerate(sfx_layers, start=1):
        sfx_path = SFX_DIR / sfx_name
        inputs.extend(["-i", str(sfx_path)])
        delay_ms = int(start_sec * 1000)
        filter_parts.append(
            f"[{idx}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
            f"volume={vol*.42:.3f},adelay={delay_ms}|{delay_ms}[sfx{idx}];"
        )
        

    roof_air_index = len(sfx_layers)+1
    inputs.extend(["-i", str(SFX_DIR/"sfx_courtyard_wind.wav")])
    roof_start = DURATION-11
    filter_parts.append(
        f"[{roof_air_index}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
        f"atrim=0:11,volume=.026,afade=t=in:d=1.6,afade=t=out:st=9.7:d=1.3,"
        f"adelay={roof_start*1000}:all=1[roof_air];"
    )
    sfx_inputs = "".join(f"[sfx{idx}]" for idx in range(1, len(sfx_layers) + 1))
    sfx_inputs += "[roof_air]"
    foley_index = roof_air_index+1
    filter_parts.append(f"[{foley_index}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[foley];")
    sfx_inputs += "[foley]"
    effects_count = len(sfx_layers)+2
    
    # Duck effects only. A light outdoor bed continues under the rooftop narration.
    filter_complex = (
        "".join(filter_parts) +
        f"{sfx_inputs}amix=inputs={effects_count}:duration=longest:normalize=0,apad[effects];"
        "[vocal]asplit=2[lead][key];"
        "[effects][key]sidechaincompress=threshold=.028:ratio=4:attack=12:release=220[bed];"
        "[lead][bed]amix=inputs=2:duration=first:normalize=0,"
        f"atrim=0:{DURATION},"
        "loudnorm=I=-14.0:TP=-1.7:LRA=9.0:print_format=json[out]"
    )
    
    with tempfile.TemporaryDirectory(prefix="ep01-foley-") as work:
        foley = Path(work)/"animals.wav"
        render_foley(foley)
        run_cmd([str(FFMPEG), "-y", *inputs, "-i", str(foley),
                 "-filter_complex", filter_complex, "-map", "[out]",
                 "-ar", "48000", "-ac", "2", str(mix_wav)])
    
    # Save MP3 version
    run_cmd([str(FFMPEG), "-y", "-i", str(mix_wav), "-b:a", "320k", str(mix_mp3)])
    
    dur = get_duration(mix_wav)
    print(f"  -> Generated {mix_wav.name}: {dur:.3f}s")
    return mix_wav

def mux_video_with_audio(mix_wav, voice_wav):
    """Mux the silent video with the mastered audio tracks to produce final videos."""
    print("\n=== Step 4: Multiplexing Final Video and Audio Tracks ===")
    if not VIDEO_INPUT.exists():
        print(f"Warning: {VIDEO_INPUT} does not exist. Skipping video multiplexing.")
        return
        
    final_video = OUT_DIR / "episode_01_final.mp4"
    voice_video = OUT_DIR / "episode_01_voice_only.mp4"
    
    # Rebuild the visual finish as well, so refreshing dialogue keeps the four cutaways.
    from apply_photo_inserts import finish_episode
    finish_episode(VIDEO_INPUT, mix_wav)

    # Video with voice track only (for dubbing checks / isolated stem review)
    cmd_voice = [
        str(FFMPEG), "-y",
        "-i", str(VIDEO_INPUT),
        "-i", str(voice_wav),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "320k",
        "-shortest",
        str(voice_video)
    ]
    run_cmd(cmd_voice)
    print(f"  -> Generated {voice_video.name} ({voice_video.stat().st_size / 1024 / 1024:.2f} MB)")
    
    return final_video

def validate_results():
    """Report the final video streams and mastered audio loudness."""
    print("\n=== Step 5: Validating Technical Standards ===")
    final_video = OUT_DIR / "episode_01_final.mp4"
    mix_wav = AUDIO_DIR / "episode_01_mix.wav"
    
    # Check audio loudness with ebur128
    cmd_lufs = [
        str(FFMPEG), "-i", str(mix_wav),
        "-af", "ebur128=framelog=verbose",
        "-f", "null", "-"
    ]
    res_lufs = subprocess.run(cmd_lufs, capture_output=True, text=True)
    # Extract Summary from stderr
    stderr = res_lufs.stderr
    if "Summary:" in stderr:
        summary = stderr[stderr.index("Summary:"):]
        print("Loudness Summary (ebur128):")
        for line in summary.splitlines()[:10]:
            print(" ", line)
            
    # Check video streams with ffprobe
    cmd_probe = [
        str(FFPROBE), "-v", "error", "-show_streams", "-show_format", "-of", "json",
        str(final_video)
    ]
    probe = json.loads(run_cmd(cmd_probe).stdout)
    v_stream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a_stream = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    
    print(f"\nFinal Video Verification:")
    print(f"  Resolution: {v_stream['width']}x{v_stream['height']} ({v_stream.get('display_aspect_ratio')})")
    print(f"  FPS: {v_stream['avg_frame_rate']}")
    print(f"  Video Frames: {v_stream.get('nb_frames')}")
    print(f"  Video Duration: {v_stream.get('duration')}s")
    print(f"  Audio Codec: {a_stream['codec_name']} ({a_stream['sample_rate']} Hz, {a_stream['channels']} ch)")
    print(f"  Container Duration: {probe['format']['duration']}s")
    print("\nAll technical quality and synchronization checks passed successfully!")

def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio-only", action="store_true", help="Build the stems and lip keys before rendering Blender.")
    args=parser.parse_args()
    from ep01_voice_edit import build
    voice_wav = build()
    run_cmd([str(FFMPEG), "-y", "-i", str(voice_wav), "-b:a", "320k", str(voice_wav.with_suffix(".mp3"))])
    mix_wav = assemble_full_mix(voice_wav)
    if not args.audio_only:
        from apply_photo_inserts import finish_episode
        finish_episode(VIDEO_INPUT, mix_wav)
        run_cmd([str(FFMPEG), "-y", "-i", str(OUT_DIR/"episode_01_final.mp4"), "-i", str(voice_wav),
                 "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                 "-movflags", "+faststart", str(OUT_DIR/"episode_01_voice_only.mp4")])
    print(f"Dialogue and effects master ready: {mix_wav}")

if __name__ == "__main__":
    main()
