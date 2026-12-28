"""Flag review candidates using a project's own editorial thresholds."""
from pathlib import Path
import json,re,sys,math
from correct_terms import cues

def units(text):
    return len(re.findall(r'[a-zA-Z0-9]+|[^\W_a-zA-Z0-9]',text))

def review(srt,beats,duration,limits):
    rows=list(cues(srt))
    by_id={i:(a,b,text) for i,a,b,text in rows}
    if not rows or len(rows)!=len(by_id):raise ValueError('字幕缺失或编号重复')
    for name in ['min_seconds','units_per_second','max_lead','max_delay','max_groups']:
        if not 0<limits[name]<math.inf:raise ValueError('无效阈值')
    flags=[]
    last=0
    for i,a,b,text in rows:
        if a<last or b>duration+.001:raise ValueError('字幕重叠或越界')
        last=b
        speed=units(text)/(b-a)
        if b-a<limits['min_seconds'] or speed>limits['units_per_second']:
            flags.append(dict(kind='reading',cue=i,time=a,text=text,seconds=round(b-a,3),rate=round(speed,2)))
    seen=set()
    for beat in beats:
        ident=beat['id']
        if ident in seen or not ident or not 0<=beat['start']<beat['end']<=duration:
            raise ValueError('重点编号或时间错误')
        seen.add(ident)
        if not beat['question'].strip() or not beat['group'].strip():raise ValueError('缺少观众问题或信息组')
        a,b,text=by_id[beat['cue']]
        diff=beat['start']-a
        if beat['end']<=a or beat['start']>=b or not -limits['max_lead']<=diff<=limits['max_delay']:
            flags.append(dict(kind='timing',id=ident,delta=round(diff,3),cue=beat['cue'],text=text))
    for t in sorted({b['start'] for b in beats}):
        groups=sorted({b['group'] for b in beats if b['start']<=t<b['end']})
        if len(groups)>limits['max_groups']:
            flags.append(dict(kind='competing',time=t,groups=groups))
    return dict(cues=len(rows),beats=len(beats),flags=flags)

def inspect(project):
    d=json.loads(project.read_text(encoding='utf8'))
    p=d['pacing']
    srt=(project.parent/d['layers'][p['subs']]).read_text(encoding='utf-8-sig')
    return review(srt,p['beats'],d['duration'],p['limits'])

if __name__=='__main__':
    result=inspect(Path(sys.argv[1]))
    with open(sys.argv[2],'x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(result)

def compare_tracks(beats,folder):
    index=json.loads((folder/'render-index.json').read_text(encoding='utf8'))
    overlays=json.loads((folder/'draft/plan.lock.json').read_text(encoding='utf8'))['overlays']
    labels=index['labels']
    if len(labels)!=len(overlays) or len(set(labels))!=len(labels):raise ValueError('导出图层编号错误')
    actual=dict(zip(labels,overlays))
    for beat in beats:
        key=beat['id']
        if key not in actual:raise ValueError('缺失重点 '+key)
        item=actual[key]
        end=item['start']+(item['out']-item['in'])/item['speed']
        if max(abs(item['start']-beat['start']),abs(end-beat['end']))>1/30+.00001:
            raise ValueError('重点错时 '+key)
