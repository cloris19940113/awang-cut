"""Pilot renderer. FX IDs indicate related mechanisms, not interchangeable files."""
from pathlib import Path
import json,sys,subprocess
import sample63 as art
lib=Path(__file__).resolve().parents[1]/'library'
def read(name):return json.loads((lib/(name+'.json')).read_text())
routes,styles,effects=map(read,['routes','styles','effects'])
def frames(kind,duration,font,latin,style=None,**labels):
    key,*refs=routes[kind]
    if any(effects[r]['runtime_status']!='available' for r in refs):raise ValueError(refs)
    if duration<=0:raise ValueError(duration)
    art.font,art.latin=str(font),str(latin)
    art.fn.cache_clear()
    _,start,end,_=next(x for x in art.scenes if x[0]==key)
    n=round(duration*30)
    if n<2:raise ValueError('动画过短')
    for i in range(n):
        yield art.draw(key,i*(end-start)/n,end-start,styles[style] if style else None,**labels)
if __name__=='__main__':
    cfg=json.loads(Path(sys.argv[1]).read_text())
    dst=Path(sys.argv[2])
    if dst.exists() or dst.suffix!='.mov':raise ValueError(dst)
    import action
    seq=action.frames(cfg) if cfg["kind"] in action.KINDS else frames(**cfg)
    first=next(seq)
    with subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgba','-s','720x1280','-r','30','-i','-','-an','-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le',str(dst)],stdin=subprocess.PIPE) as proc:
        proc.stdin.write(first.tobytes())
        for im in seq:proc.stdin.write(im.tobytes())
        proc.stdin.close()
    if proc.returncode:raise RuntimeError(dst)
