"""Trim and fit one explicitly selected screen recording into a silent overlay."""
from pathlib import Path
import argparse,math,subprocess as sp,tempfile
from draft_writer import probe

def prepare(source,target,canvas,box,offset,seconds):
    w,h=canvas
    x,y,bw,bh=box
    if min(w,h,bw,bh)<2 or min(x,y)<0 or x+bw>w or y+bh>h or (bw==w and bh==h):
        raise ValueError('录屏区域须在画布内并预留透明区域')
    info=probe(source)
    if not info['video'] or info['hdr'] or info['rotation']:
        raise ValueError('请先检查录屏方向和色彩')
    if not (0<=offset and 0<seconds and offset+seconds<=info['duration']+.001):
        raise ValueError('录屏片段越界')
    frames=round(seconds*30)
    if not frames or abs(frames/30-seconds)>.0001:raise ValueError('时长须对齐 30fps 帧')
    if target.exists() or target.is_symlink():raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        work=Path(tmp)/'screen.mov'
        filt=(f'fps=30,scale={bw}:{bh}:force_original_aspect_ratio=decrease,setsar=1,'
              f'format=rgba,pad={w}:{h}:{x}+({bw}-iw)/2:{y}+({bh}-ih)/2:color=black@0')
        sp.run(['ffmpeg','-nostdin','-v','error','-n','-ss',str(offset),'-i',str(source),
                '-map','0:v:0','-an','-vf',filt,'-frames:v',str(frames),'-c:v','prores_ks',
                '-profile:v','4','-pix_fmt','yuva444p10le','-movie_timescale','30000',str(work)],check=True)
        out=probe(work)
        if out['audio'] or int(out['video']['nb_frames'])!=frames or abs(out['duration']-seconds)>.001:
            raise ValueError('录屏输出校验失败')
        import shutil
        with work.open('rb') as src,target.open('xb') as dst:shutil.copyfileobj(src,dst)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('target',type=Path)
    p.add_argument('--canvas',type=int,nargs=2,required=True)
    p.add_argument('--box',type=int,nargs=4,required=True)
    p.add_argument('--offset',type=float,default=0)
    p.add_argument('--seconds',type=float,required=True)
    prepare(**vars(p.parse_args()))
