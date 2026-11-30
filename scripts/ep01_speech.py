"""Map the clean dialogue envelopes to individual performers."""
import json
from pathlib import Path

def animate_speech(head, actor):
    path = Path(__file__).resolve().parents[1] / "audio/episode_01_lipsync.json"
    curves = json.loads(path.read_text(encoding="utf-8"))
    for frame, value, *rounding in curves[actor]:
        for prop, amount in (("speech_open",value),("speech_round",rounding[0] if rounding else 0)):
            head[prop] = float(amount)
            head.keyframe_insert(data_path=f'["{prop}"]',frame=frame)
