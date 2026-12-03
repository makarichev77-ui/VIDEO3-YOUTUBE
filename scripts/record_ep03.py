"""Record individual replacements with the established episode-one cast."""
import argparse
import json
import os
from pathlib import Path
from synthesize_ep01_gemini import record, record_pcm

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("indices",nargs="*",type=int)
    parser.add_argument("--pilot-model", action="store_true")
    args=parser.parse_args()
    plan=json.loads((ROOT/"handoff/ep03_blocking.json").read_text("utf8"))
    voices=json.loads((ROOT/"audio/episode_01_dialogue.json").read_text("utf8"))["cast"]
    cast={**voices,"sanka":voices["seryoga"],"tape":voices["seryoga"],"natka":{"voice":"Leda"}}
    dest=ROOT/"assets/ep03/voices"
    dest.mkdir(exist_ok=True,parents=True)
    key=os.environ.get("GEMINI_API_KEY") or os.environ["GOOGLE_API_KEY"]
    for i,cue in enumerate(plan["dialogue"]):
        path=dest/f"line_{i:02}.wav"
        if (args.indices and i not in args.indices) or (not args.indices and path.exists()):
            continue
        actor=dict(cast[cue["speaker"]])
        actor["style"]="Native conversational Russian in a contemporary film. Clean close mic, dry, no sound effects. "+cue["direction"]
        if args.pilot_model:
            primary=json.loads((ROOT/"audio/episode_01_dialogue.json").read_text("utf8"))["model"]
            audio,duration=record(primary,{"id":str(i),"text":cue["text"]},actor,key)
        else:
            audio,duration=record_pcm("gemini-3.1-flash-tts-preview",{"text":cue["text"]},actor,key)
        tmp=path.with_suffix(".tmp")
        tmp.write_bytes(audio)
        tmp.replace(path)
        print(i,round(duration,2),flush=True)
if __name__=="__main__":
    main()
