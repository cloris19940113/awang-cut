"""Build alpha for a single dark card on white, preserving white text inside."""
import subprocess as sp
from pathlib import Path
import tempfile

def mask(gray,w,h):
    if len(gray)!=w*h: raise ValueError('无效帧')
    result=bytearray(w*h)
    for y in range(h):
        row=gray[y*w:(y+1)*w]
        if min(row)>108:continue
        left=next(i for i,v in enumerate(row) if v<=108)
        right=w-next(i for i,v in enumerate(reversed(row)) if v<=108)
        if right-left>4:
            result[y*w+left+1:y*w+right-1]=b'\xff'*(right-left-2)
    return result

def render(source,target,w,h,width,height,x,y):
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'mask.raw'
        with path.open('xb') as out,sp.Popen(['ffmpeg','-nostdin','-v','error','-i',str(source),
                '-vf','format=gray','-f','rawvideo','-'],stdout=sp.PIPE) as proc:
            while True:
                gray=proc.stdout.read(w*h)
                if not gray:break
                out.write(mask(gray,w,h))
        if proc.returncode:raise RuntimeError('遮罩解码失败')
        sp.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(source),'-f','rawvideo','-pix_fmt','gray',
                '-s',f'{w}x{h}','-r','30','-i',str(path),'-filter_complex',
                f'[0:v]format=rgba[card];[card][1:v]alphamerge,pad={width}:{height}:{x}:{y}:color=black@0',
                '-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le',
                '-movie_timescale','30000',str(target)],check=True)
