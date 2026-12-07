import argparse,subprocess as sp,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
def run(*args):
    sp.run(['ffmpeg','-hide_banner','-v','error','-y',*map(str,args)],check=True)

def graphic(path):
    img=Image.new('RGBA',(1080,1920));d=ImageDraw.Draw(img)
    box=(73,185,925,315)
    d.rounded_rectangle(box,31,fill=(16,25,26,232),outline=(153,212,190,115),width=2)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',74)
    d.text((115,200),'«Ок.» — это грубо?',font=font,fill='#fff2dd')
    img.save(path)

def build(master,out):
    with tempfile.TemporaryDirectory() as work:
        temp=Path(work);overlay=temp/'opening.png';graphic(overlay)
        # 2.75 seconds is the first editorial cut and a source keyframe.
        run('-i',master,'-map','0:v:0','-c','copy','-f','segment','-segment_times','2.75',
            '-segment_time_delta','0.007','-reset_timestamps','1','-avoid_negative_ts','disabled',temp/'crop-%d.mp4')
        run('-i',temp/'crop-0.mp4','-i',overlay,'-filter_complex','[0:v][1:v]overlay=eof_action=repeat[opening]',
            '-map','[opening]','-an','-c:v','libx264','-preset','veryfast','-threads','6','-crf','16','-pix_fmt','yuv420p',
            '-maxrate','5700k','-bufsize','8400k','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
            '-video_track_timescale','15360',temp/'new-opening.mp4')
        files=temp/'join.txt'
        files.write_text("ffconcat version 1.0\nfile 'new-opening.mp4'\nduration 2.75\nfile 'crop-1.mp4'\n",encoding='ascii')
        run('-f','concat','-safe','0','-i',files,'-i',master,'-map','0:v:0','-map','1:a:0','-c','copy','-movflags','+faststart',out)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--master',type=Path,default=HERE/'reel-03-ok.mp4')
    p.add_argument('--out',type=Path,default=HERE/'reel-03-opening-test.mp4')
    args=p.parse_args();build(args.master,args.out)
