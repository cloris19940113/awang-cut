"""Compare top-strip pixels each second, plus bit-exact audio, on two previews."""
import subprocess as sp,sys
a,b,start,end=sys.argv[1:]
def read(path,*args):
    return sp.check_output(['ffmpeg','-v','error','-i',path,*args])
def frames(path):
    return read(path,'-vf','fps=1,crop=640:160:40:90,scale=160:40','-pix_fmt','gray','-f','rawvideo','-')
x,y=frames(a),frames(b)
if len(x)!=len(y) or len(x)<float(end)*6400:raise ValueError('length')
inside=outside=0
for i in range(0,len(x),6400):
    t=i/6400+.5
    diff=sum(abs(j-k) for j,k in zip(x[i:i+6400],y[i:i+6400]))/6400
    if float(start)+.25<t<float(end)-.25:
        if diff<5:raise ValueError(('missing change',t,diff))
        inside+=1
    elif t<float(start)-.25 or t>float(end)+.25:
        if diff>3:raise ValueError(('unexpected change',t,diff))
        outside+=1
def audio(path):
    return read(path,'-map','0:a','-c','copy','-f','md5','-')
if not inside or not outside or audio(a)!=audio(b):raise ValueError('audio or coverage')
print('PASS changed',inside,'unchanged',outside,'audio matches')
