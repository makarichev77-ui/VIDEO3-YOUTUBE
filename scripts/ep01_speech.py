"""Map the clean dialogue envelopes to individual performers."""
import json
from pathlib import Path

def animate_speech(head, actor):
    path = Path(__file__).resolve().parents[1] / "audio/episode_01_lipsync.json"
    curves = json.loads(path.read_text(encoding="utf-8"))
    for frame, value in curves[actor]:
        head["speech_open"] = float(value)
        head.keyframe_insert(data_path='["speech_open"]', frame=frame)
