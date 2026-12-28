"""Fit a presenter and a separate, removable screen without cropping."""
from pathlib import Path
import json,subprocess as sp
from draft_writer import probe
from screen import prepare

def regions(w,h):
    if min(w,h)<320 or w%2 or h%2:raise ValueError('画布需为偶数且短边至少 320')
    def box(x,y,bw,bh):return [int(v/2)*2 for v in (x*w,y*h,bw*w,bh*h)]
    if w>h:
        return box(.03,.04,.27,.84),box(.33,.06,.64,.68)
    return box(.06,.02,.88,.44),box(.04,.48,.92,.28)

def build(source,recording,subtitle,font,target,w,h,offset,seconds):
    speaker,screen=regions(w,h)
    info=probe(source)
    if not info['video'] or info['hdr'] or info['rotation'] or not 0<seconds<=info['duration']:
        raise ValueError('检查口播时长、色彩与方向')
    for asset in (source,recording):
        if probe(asset)['video'].get('sample_aspect_ratio','1:1') not in ('1:1','N/A'):
            raise ValueError('仅支持方形像素')
    target.mkdir()
    x,y,bw,bh=speaker
    filt=(f'fps=30,scale={bw}:{bh}:force_original_aspect_ratio=decrease:force_divisible_by=2,'
          f'setsar=1,pad={w}:{h}:{x}+({bw}-iw)/2:{y}+({bh}-ih)/2:color=0x102338')
    sp.run(['ffmpeg','-v','error','-n','-nostdin','-i',str(source),'-t',str(seconds),
            '-vf',filt,'-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-c:a','copy',
            str(target/'speaker.mp4')],check=True)
    prepare(recording,target/'screen.mov',[w,h],screen,offset,seconds)
    data=dict(source='speaker.mp4',duration=seconds,font=str(font.resolve(strict=True)),
              layers=dict(subs=str(subtitle.resolve(strict=True)),screen='screen.mov'),
              layout=dict(canvas=[w,h],presenter=speaker,screen=screen))
    (target/'project.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    for arg in ['source','recording','subtitle','font','target']:p.add_argument(arg,type=Path)
    for arg in ['w','h']:p.add_argument(arg,type=int)
    p.add_argument('--offset',type=float,default=0)
    p.add_argument('--seconds',type=float,required=True)
    build(**vars(p.parse_args()))
