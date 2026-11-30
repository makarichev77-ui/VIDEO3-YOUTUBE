"""Record the annotated Russian dialogue using the Gemini speech endpoint."""
import argparse
import base64
import json
import os
import time
import wave
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SCORE = ROOT / "audio/episode_01_dialogue.json"
URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


def record(model, line, voice, key):
    part = {"type":"text", "text":line["text"], "annotations":[
        {"type":"speech_metadata", "style":voice["style"]}]}
    payload = {
        "model":model, "store":False,
        "input":[{"type":"user_input","content":[part]}],
        "response_format":{"type":"audio"},
        "generation_config":{"speech_config":[{"voice":voice["voice"]}]},
    }
    request = Request(URL,json.dumps(payload,ensure_ascii=False).encode("utf-8"),
                      {"Content-Type":"application/json","x-goog-api-key":key})
    for attempt in range(3):
        try:
            with urlopen(request,timeout=75) as response:
                reply = json.load(response)
            break
        except HTTPError as error:
            message = json.load(error).get("error",{}).get("message",str(error.code))
            if error.code not in (429,500,503) or attempt==2:
                raise RuntimeError(f'{line["id"]}: Gemini {error.code}: {message}') from None
            time.sleep(min(50,float(error.headers.get("Retry-After",str(12+attempt*25)))))
    clips = [item["data"] for step in reply.get("steps",[]) if step["type"]=="model_output"
             for item in step.get("content",[]) if item["type"]=="audio"]
    if len(clips)!=1:
        raise ValueError(f'{line["id"]}: expected one Gemini WAV')
    audio = base64.b64decode(clips[0],validate=True)
    with wave.open(BytesIO(audio)) as stream:
        if stream.getnchannels()!=1 or stream.getsampwidth()!=2 or stream.getnframes()==0:
            raise ValueError("Gemini returned an unexpected audio format")
        length=stream.getnframes()/stream.getframerate()
    return audio, length


def record_pcm(model, line, voice, key):
    payload={"contents":[{"parts":[{"text":voice["style"]+" Read exactly this Russian dialogue:\n"+line["text"]}]}],
             "generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{
                 "voiceConfig":{"prebuiltVoiceConfig":{"voiceName":voice["voice"]}}}}}
    url="https://generativelanguage.googleapis.com/v1beta/models/"+model+":generateContent"
    request=Request(url,json.dumps(payload).encode(),{"Content-Type":"application/json","x-goog-api-key":key})
    for attempt in range(3):
        try:
            with urlopen(request,timeout=120) as response:
                result=json.load(response)
            break
        except HTTPError as error:
            message=json.load(error)["error"]["message"]
            if error.code!=429 or "minute" not in message.lower() or attempt==2:
                raise RuntimeError(message) from None
            time.sleep(61)
    item=result["candidates"][0]["content"]["parts"][0]["inlineData"]
    if not item["mimeType"].lower().startswith("audio/l16"):
        raise ValueError("Unexpected speech encoding: "+item["mimeType"])
    pcm=base64.b64decode(item["data"],validate=True)
    rate=int(next((p.split("=")[1] for p in item["mimeType"].split(";") if p.strip().startswith("rate=")),24000))
    buf=BytesIO()
    with wave.open(buf,"wb") as out:
        out.setparams((1,2,rate,0,"NONE","not compressed"))
        out.writeframes(pcm)
    return buf.getvalue(),len(pcm)/(2*rate)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cue",nargs="*",help="Optional cue IDs to record")
    parser.add_argument("--replace",action="store_true",help="Replace selected takes")
    args=parser.parse_args()
    score=json.loads(SCORE.read_text(encoding="utf-8"))
    key=os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        parser.error("Set an authorised Gemini API key in the environment")
    folder=ROOT / "audio/gemini"
    folder.mkdir(exist_ok=True)
    for line in score["lines"]:
        if args.cue and line["id"] not in args.cue:
            continue
        out=folder/(line["id"]+".wav")
        if out.exists() and not args.replace:
            continue
        model=line.get("model",score["model"])
        synth=record if model==score["model"] else record_pcm
        audio,length=synth(model,line,score["cast"][line["cast"]],key)
        candidate=out.with_suffix(".tmp")
        candidate.write_bytes(audio)
        candidate.replace(out)
        print(f"{out.name}: {length:.2f} s",flush=True)


if __name__=="__main__":
    main()
