"""Export short original audio excerpts for flagged terms."""
import json,sys,subprocess as sp,math
from pathlib import Path
from draft_writer import probe,digest

def export(source,report,folder):
    if digest(source)!=report['source_sha256']:raise ValueError('原片指纹不匹配')
    info=probe(source)
    if not info['audio']:raise ValueError('原片无声音')
    items=[]
    for i,hit in enumerate(report['findings'],1):
        a,b=hit['start'],hit['end']
        if not 0<=a<=b<=info['duration']+.05:raise ValueError('时间越界')
        start=max(0,a-1.25)
        end=min(info['duration'],b+1.25)
        items.append(dict(hit,file=f'{i:03}.wav',clip_start=start,clip_end=end))
    folder.mkdir()
    for item in items:
        sp.run(['ffmpeg','-nostdin','-v','error','-n','-ss',str(item['clip_start']),'-i',str(source),
                '-t',str(item['clip_end']-item['clip_start']),'-vn','-ac','1','-ar','16000',
                str(folder/item['file'])],check=True)
    (folder/'index.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    source,report,folder=map(Path,sys.argv[1:])
    export(source,json.loads(report.read_text(encoding='utf8')),folder)
