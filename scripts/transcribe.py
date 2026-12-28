import sys,json,pathlib
from faster_whisper import WhisperModel
from draft_writer import digest,probe
source,model,target=sys.argv[1:]
path=pathlib.Path(source).resolve(strict=True)
engine=WhisperModel(model,device="cpu",compute_type="int8",local_files_only=True)
segments,_=engine.transcribe(str(path),language="zh",word_timestamps=True)
data=[dict(id=i,start=s.start,end=s.end,text=s.text,
           words=[dict(start=w.start,end=w.end,text=w.word) for w in s.words or []])
      for i,s in enumerate(segments)]
if not data: raise SystemExit("No speech")
result=dict(source_sha256=digest(path),duration=probe(path)['duration'],segments=data)
with open(target,"x",encoding="utf8") as f:json.dump(result,f,ensure_ascii=False,indent=2)
