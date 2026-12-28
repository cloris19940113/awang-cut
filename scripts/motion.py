"""Place a rendered silent animation on a transparent full-frame canvas."""
from pathlib import Path
import subprocess as sp
from draft_writer import probe

def place(source, target, width, height, x, y, dark_panel=False):
    info=probe(source)
    v=info['video']
    if not v or info['audio'] or v['r_frame_rate']!='30/1':
        raise ValueError('需要无音轨的 30fps 动画')
    if min(x,y)<0 or x+v['width']>width or y+v['height']>height:
        raise ValueError('动画超出画布')
    if dark_panel:
        from panel_mask import render
        return render(source,target,v['width'],v['height'],width,height,x,y)
    sp.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(source),
        '-vf',f'format=rgba,pad={width}:{height}:{x}:{y}:color=black@0',
        '-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le',
        '-movie_timescale','30000',str(target)],check=True)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('target',type=Path)
    for field in ('width','height','x','y'):parser.add_argument(field,type=int)
    parser.add_argument('--dark-panel',action='store_true')
    place(**vars(parser.parse_args()))
