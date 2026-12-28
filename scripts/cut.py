import json,sys,subprocess as sp
from pathlib import Path

mode,project,out=sys.argv[1:]
p=Path(project)
data=json.loads(p.read_text(encoding="utf8"))
fx=data["effects"]
palette={"blue":(30,"0088ff",2),"gold":(110,"ffbb00",0)}
filters=[]
for name,(a,b) in fx.items():
    y,color,_=palette[name]
    if not 0<=a<b<=data["duration"]: raise ValueError(name)
    filters.append(f"drawbox=x=30:y={y}:w=180:h=45:color=0x{color}:t=fill:enable='between(t,{a},{b})'")
def ff(*args):
    return sp.check_output(["ffmpeg","-nostdin","-loglevel","error",*args])
if mode=="render":
    ff("-n","-ss",str(data["start"]),"-i",str(p.parent/data["source"]),"-t",str(data["duration"]),
       "-vf",",".join(filters) or "null","-c:v","libx264","-c:a","aac",out)
elif mode=="check":
    for name,(a,b) in fx.items():
        y,_,channel=palette[name]
        for factor in (.2,.5,.8):
            frame=ff("-ss",str(a+(b-a)*factor),"-i",out,"-vf",f"crop=16:16:50:{y+8}",
                     "-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-")
            if len(frame)!=768 or sum(frame[channel::3])/256<210 or sum(frame[2-channel::3])/256>70:
                raise SystemExit("missing: "+name)
    print("color checks passed:",list(fx))
else: raise SystemExit("use render or check")
