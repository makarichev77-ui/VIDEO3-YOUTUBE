import argparse,json,math,os,subprocess as sp
from concurrent.futures import ThreadPoolExecutor,as_completed
from fractions import Fraction
from pathlib import Path

def stream(path):
    data=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=avg_frame_rate,width,height,nb_frames,duration','-of','json',str(path)])
    return json.loads(data)['streams'][0]

def convert(source,dest,speed=Fraction(1,1)):
    info=stream(source)
    source_rate=Fraction(info['avg_frame_rate'])
    source_length=Fraction(int(info['nb_frames']),source_rate)
    frames=round(60*source_length/speed)
    dest.parent.mkdir(parents=True,exist_ok=True)
    temp=dest.with_suffix('.partial.mp4')
    if (info["width"], info["height"]) != (1080, 1920):
        raise ValueError(f"Expected 1080x1920, got {info}")
    rate=source_rate*speed/60
    decode=['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(source),
            '-map','0:v:0','-an','-f','rawvideo','-pix_fmt','yuv420p','-']
    synth=[str(ENGINE),str(frames),str(rate.numerator),str(rate.denominator)]
    encode=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','yuv420p',
            '-s','1080x1920','-r','60','-i','-','-c:v','libx264','-preset','veryfast','-threads','3',
            '-crf','19','-maxrate','5200k','-bufsize','8000k','-movflags','+faststart',str(temp)]
    with sp.Popen(decode,stdout=sp.PIPE) as reader:
        with sp.Popen(synth,stdin=reader.stdout,stdout=sp.PIPE) as flow:
            reader.stdout.close()
            try:
                sp.run(encode,stdin=flow.stdout,check=True)
            finally:
                flow.stdout.close()
            if flow.wait():
                raise RuntimeError(f"Motion interpolation failed for {source}")
        if reader.wait():
            raise RuntimeError(f"Input decode failed for {source}")
    result=stream(temp)
    assert Fraction(result['avg_frame_rate'])==60 and int(result['nb_frames'])==frames,result
    assert (result['width'],result['height'])==(info['width'],info['height']),result
    sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','2','-i',str(temp),'-f','null','-'],check=True)
    temp.replace(dest)
    return dict(fps=60,frames=frames,duration=frames/60)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('library',type=Path)
    parser.add_argument('--workers',type=int,default=5)
    parser.add_argument('--engine',type=Path,required=True)
    opts=parser.parse_args()
    global ENGINE
    ENGINE=opts.engine.resolve(strict=True)
    base=opts.library
    latest=base/'flow-2026-12-07'
    inventory=latest/'inventory.json'
    inv=json.loads(inventory.read_text(encoding='utf-8'))
    names={'83400e60':'dialogue/typing-to-wide','7e2d3c03':'dialogue/ceiling-to-desk',
           'f7113c81':'dialogue/overhead-droplets','da000886':'dialogue/overhead-typing',
           'dbafb68a':'hands/dark-screen-over-shoulder','5ef09e44':'dialogue/over-astra-shoulder'}
    for item in inv:
        key=item.get('id')
        if key in names:
            old=latest/item['path'];new=latest/(names[key]+'-'+key+'.mp4')
            if old!=new:
                new.parent.mkdir(exist_ok=True,parents=True);old.rename(new)
                item['path']=new.relative_to(latest).as_posix()
    inventory.write_text(json.dumps(inv,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    clips=list(base.glob('flow-*/**/*.mp4'))
    clips.sort(key=lambda p: ('2026-12-07' not in p.parts, p.name))
    # Start with the short reaction and dark screen for picture review.
    order=['451969e0','57239c14','dbafb68a','5ef09e44','4324c3a1','83400e60','7e2d3c03']
    clips.sort(key=lambda p:next((i for i,k in enumerate(order) if k in p.name),len(order)))
    def build(src):
        rel=src.relative_to(base)
        dest=base/'60fps'/rel
        result=convert(src,dest) if not dest.exists() else {'fps':60,'frames':int(stream(dest)['nb_frames']),'duration':float(stream(dest)['duration'])}
        return dict(source=rel.as_posix(),derived=dest.relative_to(base).as_posix(),speed=1,**result)
    records=[]
    with ThreadPoolExecutor(opts.workers) as pool:
        future=[pool.submit(build,p) for p in clips]
        # An on-demand example at 65% uses new intermediate motion, with no audio stretch.
        react=next(p for p in clips if '5ef09e44' in p.name)
        slow=base/'60fps/slow/over-astra-shoulder-5ef09e44-speed65.mp4'
        def make_slow():
            result=convert(react,slow,Fraction(65,100))
            return dict(source=react.relative_to(base).as_posix(),derived=slow.relative_to(base).as_posix(),speed=.65,**result)
        future.insert(0,pool.submit(make_slow))
        for i,job in enumerate(as_completed(future),1):
            rec=job.result();records.append(rec);print(i,len(future),rec['derived'],rec['frames'],flush=True)
            index=base/'60fps/index.json'
            index.write_text(json.dumps(sorted(records,key=lambda item:item['derived']),indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
