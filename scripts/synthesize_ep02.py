"""Record episode two with the dialogue cast of the released pilot."""
import argparse
import json
import os
from pathlib import Path
from synthesize_ep01_gemini import record,record_pcm

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pilot-fallback',action='store_true',help='Use the second TTS model used in episode one')
    fallback=parser.parse_args().pilot_fallback
    pilot=json.loads((ROOT/'audio/episode_01_dialogue.json').read_text('utf-8'))
    plan=json.loads((ROOT/'handoff/ep02_workprint.json').read_text('utf-8'))
    cast={**pilot['cast'],'sanka':pilot['cast']['seryoga'],
          'kolyan':{'voice':'Achird','style':'Native Russian, young neighborhood friend. Soft midrange male voice under pressure. Conversational, dry recording.'}}
    key=os.environ.get('GEMINI_API_KEY') or os.environ['GOOGLE_API_KEY']
    dest=ROOT/'assets/ep02/gemini'
    dest.mkdir(exist_ok=True)
    for i,cue in enumerate(plan['dialogue']):
        name=f'line_{i:02}'
        path=dest/(name+'.wav')
        if path.exists():continue
        line={'id':name,'text':cue['text']}
        try:
            if fallback:
                audio,duration=record_pcm('gemini-3.1-flash-tts-preview',line,cast[cue['speaker']],key)
            else:
                audio,duration=record(pilot['model'],line,cast[cue['speaker']],key)
        except RuntimeError as err:
            if fallback:raise
            fallback='per day' in str(err).lower()
            print(f'{name}: primary model unavailable: {err}',flush=True)
            audio,duration=record_pcm('gemini-3.1-flash-tts-preview',line,cast[cue['speaker']],key)
        temp=path.with_suffix('.tmp')
        temp.write_bytes(audio)
        temp.replace(path)
        print(f'{name} {cast[cue["speaker"]]["voice"]} {duration:.2f}s',flush=True)
if __name__=='__main__':main()
