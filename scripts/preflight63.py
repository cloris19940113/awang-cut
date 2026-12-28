"""Preflight original-speed timelines. Flags require editorial review."""
import re,json,sys
from pathlib import Path
from correct_terms import cues
def check(plan,raw,subs=None):
    errors=[]
    if plan.get('pending'):errors.append(['未完成复核',plan['pending']])
    if not raw.get('segments'):errors.append(['缺少原始转写'])
    rows=list(cues(subs)) if subs else [(i,c['start'],c['end'],c['text']) for i,c in enumerate(plan['captions'],1)]
    if not rows or not plan['clips']:raise ValueError('缺少字幕或主轨')
    prev=0
    for i,a,b,text in rows:
        if a<prev-.001 or b<=a or not text.strip():errors.append(['字幕时间或内容',i])
        if b-a>4 or len(re.sub(r'\s','',text))>22:errors.append(['字幕过长',i,round(b-a,2)])
        prev=b
    for clip in plan['clips']:
        if clip.get('speed',1)!=1 or clip.get('volume',1)!=1:errors.append(['非原速或已调音',clip['in']])
        for seg in raw['segments']:
            if seg['start']<clip['in']-.05 or seg['end']>clip['out']+.05:continue
            t=re.sub(r'\W','',seg['text'])
            if re.search(r'([\u4e00-\u9fff]{3,16})\1',t):errors.append(['疑似句内重录',seg['id']])
    return errors
if __name__=='__main__':
    plan,raw,*subs=sys.argv[1:]
    errors=check(json.loads(Path(plan).read_text()),json.loads(Path(raw).read_text()),Path(subs[0]).read_text() if subs else None)
    print(json.dumps(errors,ensure_ascii=False))
    sys.exit(bool(errors))
