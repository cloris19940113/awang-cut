"""WorkBuddy fixture: count teal labels in the top strip at cue times."""
import subprocess as sp,sys
def read(path,*args):
    return sp.check_output(['ffmpeg','-v','error','-i',path,*args])
def verify(path,title):
    for t,n in [(2,title),(5,0),(8,1),(10,2),(12,3),(14,0)]:
        raw=read(path,'-ss',str(t),'-frames:v','1','-vf','crop=720:160:0:90','-pix_fmt','rgb24','-f','rawvideo','-')
        if len(raw)!=720*160*3: raise ValueError('missing frame')
        cols=[0]*3
        for i in range(0,len(raw),3):
            r,g,b=raw[i:i+3]
            if g-r>55 and b-r>45 and g>150:
                cols[i//3%720//240]+=1
        want=[False,bool(title),False] if t==2 else [j<n for j in range(3)]
        if [x>45 for x in cols]!=want: raise ValueError((path,t,cols))
    return read(path,'-map','0:a','-c','copy','-f','md5','-')
if verify(sys.argv[1],1)!=verify(sys.argv[2],0): raise ValueError('audio changed')
print('PASS: 12 frame checks and matching audio')
