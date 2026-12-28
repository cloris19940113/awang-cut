"""Compare rendered frames with the clean main track outside subtitle area."""
import subprocess as sp
from PIL import Image,ImageChops
from draft_writer import read
from pathlib import Path
import sys
def frame(path,time):
    raw=sp.check_output(['ffmpeg','-v','error','-ss',str(time),'-i',str(path),'-vf','scale=180:320','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
    return Image.frombytes('RGB',(180,320),raw).crop((0,0,180,224))
def inspect(out):
    results=[]
    for item in read(out/'native.json')['overlays']:
        counts=[]
        for point in (.28,.81):
            t=item['start']+point*item['out']
            diff=ImageChops.difference(frame(out/'base.mp4',t),frame(out/'master.mp4',t))
            counts.append(sum(diff.convert('L').histogram()[36:]))
        if max(counts)<40:raise ValueError('未检测到图层 '+item['source'])
        results.append(dict(layer=item['source'],changed_pixels=counts))
    return results
if __name__=='__main__':print(inspect(Path(sys.argv[1])))
