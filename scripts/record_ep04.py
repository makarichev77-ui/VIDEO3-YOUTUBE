"""Record the episode with the established voices of the series."""
import argparse
import json
import os
from pathlib import Path

from synthesize_ep01_gemini import record, record_pcm

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "handoff/ep04_edit.json").read_text("utf8"))
PILOT = json.loads((ROOT / "audio/episode_01_dialogue.json").read_text("utf8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cues", type=int, nargs="*")
    parser.add_argument("--preview-model", action="store_true")
    args = parser.parse_args()
    key = os.environ.get("GEMINI_API_KEY") or os.environ["GOOGLE_API_KEY"]
    cast = {**PILOT["cast"], "sanka": PILOT["cast"]["seryoga"]}
    use_preview = args.preview_model
    for i, (_, _, speaker, words) in enumerate(PLAN["dialogue"]):
        output = ROOT / f"assets/ep04/voices/line_{i:02}.wav"
        if args.cues and i not in args.cues or not args.cues and output.exists():
            continue
        actor = dict(cast[speaker])
        actor["style"] += " " + PLAN.get("directions", {}).get(str(i), "Natural spoken Russian, close and unhurried. Speak only the line. Keep it precise, with no background sound.")
        cue = {"id": str(i), "text": words}
        if not use_preview:
            try:
                wav, length = record(PILOT["model"], cue, actor, key)
            except RuntimeError as err:
                if not any(term in str(err).lower() for term in ("per day", "daily")):
                    raise
                use_preview = True
        if use_preview:
            wav, length = record_pcm("gemini-3.1-flash-tts-preview", cue, actor, key)
        temp = output.with_suffix(".tmp")
        temp.write_bytes(wav)
        temp.replace(output)
        print(i, actor["voice"], "3.1" if use_preview else "3.8", round(length, 2), flush=True)


if __name__ == "__main__":
    main()
