import sys,json,pathlib
from faster_whisper import WhisperModel
from draft_writer import digest,probe
source,model,target=sys.argv[1:]
path=pathlib.Path(source).resolve(strict=True)
engine=WhisperModel(model,device="cpu",compute_type="int8",local_files_only=True)
import subprocess,numpy as np
pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-ac','1','-ar','16000','-f','s16le','-'])
audio=np.frombuffer(pcm,dtype='<i2').astype(np.float32)/32768
segments,_=engine.transcribe(audio,language="zh",word_timestamps=True,temperature=0)
data=[dict(id=i,start=s.start,end=s.end,text=s.text,
           words=[dict(start=w.start,end=w.end,text=w.word) for w in s.words or []])
      for i,s in enumerate(segments)]
if not data: raise SystemExit("No speech")
result=dict(source_sha256=digest(path),duration=probe(path)['duration'],segments=data)
with open(target,"x",encoding="utf8") as f:json.dump(result,f,ensure_ascii=False,indent=2)
