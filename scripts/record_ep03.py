"""Record episode three with the same cast and base directions as the previous episodes."""
import argparse
import json
import os
from pathlib import Path

from synthesize_ep01_gemini import record, record_pcm

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("cues", nargs="*", help="Dialogue indices, or 'hook'")
    parser.add_argument("--flash-preview", action="store_true", help="Second model used by the pilot")
    args=parser.parse_args()
    plan=json.loads((ROOT/"handoff/ep03_blocking.json").read_text("utf8"))
    pilot=json.loads((ROOT/"audio/episode_01_dialogue.json").read_text("utf8"))
    voices=pilot["cast"]
    cast={**voices,"sanka":voices["seryoga"],"tape":voices["seryoga"],
          "natka":{"voice":"Leda","style":"Native Russian, a little girl speaking to her older brother. Clear, close and dry."}}
    cues={str(i):cue for i,cue in enumerate(plan["dialogue"])}
    cues["hook"]=plan["prologue"]
    dest=ROOT/"assets/ep03/voices"
    dest.mkdir(exist_ok=True,parents=True)
    key=os.environ.get("GEMINI_API_KEY") or os.environ["GOOGLE_API_KEY"]
    preview=args.flash_preview
    for name in args.cues or cues:
        cue=cues[name]
        path=dest/("hook.wav" if name=="hook" else f"line_{int(name):02}.wav")
        if not args.cues and path.exists():
            continue
        actor=dict(cast[cue["speaker"]])
        actor["style"]+=" "+cue["direction"]
        line={"id":name,"text":cue["text"]}
        if not preview:
            try:
                audio,duration=record(pilot["model"],line,actor,key)
            except RuntimeError as err:
                if "per day" not in str(err).lower() and "daily" not in str(err).lower():
                    raise
                preview=True
        if preview:
            audio,duration=record_pcm("gemini-3.1-flash-tts-preview",line,actor,key)
        tmp=path.with_suffix(".tmp")
        tmp.write_bytes(audio)
        tmp.replace(path)
        print(name,actor["voice"],"3.1" if preview else "3.8",round(duration,2),flush=True)

if __name__=="__main__":
    main()
