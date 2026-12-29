"""Apply delivery settings once to an original native timeline and preview."""
from pathlib import Path
import subprocess,sys
from draft_writer import read,write,build
SPEED=1.2
GAIN_DB=7.5
def adjust(plan):
    for key in ('clips','audio','presenter','overlays'):
        for seg in plan.get(key,[]):
            seg['speed']=seg.get('speed',1)*SPEED
            if 'start' in seg: seg['start']/=SPEED
            if key in ('clips','audio'):
                seg['volume']=seg.get('volume',1)*10**(GAIN_DB/20)
    for cue in plan.get('captions',[]):
        for k in ('start','end'): cue[k]/=SPEED
    return plan
if __name__=='__main__':
    src,video,font,name=sys.argv[1:]
    p=Path(src).resolve()
    if Path(name).name!=name:raise ValueError('需要新草稿名')
    data=adjust(read(p))
    data['name']=name
    target=p.parent/(name+'.json')
    if target.exists():raise FileExistsError(target)
    write(target,data)
    print(build(target,p.parent/name,Path(font)),flush=True)
    subprocess.run(['ffmpeg','-v','error','-n','-i',video,'-vf',f'settb=AVTB,setpts=PTS/{SPEED},fps={data["fps"]}','-af',f'atempo={SPEED},volume={GAIN_DB}dB,alimiter=limit=0.85:level=false:latency=true','-c:v','libx264','-preset','veryfast','-crf','16','-c:a','aac','-b:a','192k','-movflags','+faststart',str(p.parent/(name+'.mp4'))],check=True)
    from jianying import guide
    guide(p.parent/name,p.parent/(name+'-import'))
