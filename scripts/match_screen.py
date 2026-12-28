"""Match reviewed recording intervals to exact, timed subtitle cues."""
import json,sys,math,re
from pathlib import Path
from draft_writer import digest,probe
from correct_terms import cues
from screen import prepare

def choose(request,subtitles,events,duration,source_duration):
    rows=list(cues(subtitles))
    ids=request['cue_ids']
    selected=[row for row in rows if row[0] in ids]
    if not ids or [r[0] for r in selected]!=ids or len(set(ids))!=len(ids):
        raise ValueError('字幕编号缺失、重复或顺序有误')
    if selected!=rows[rows.index(selected[0]):rows.index(selected[-1])+1]:
        raise ValueError('字幕不连续')
    text=''.join(r[3] for r in selected)
    if text!=request['quote']:raise ValueError('口播原句已变化')
    start=math.ceil(selected[0][1]*30)/30
    end=math.floor(selected[-1][2]*30)/30
    if not 0<=start<end<=duration:raise ValueError('口播时间越界')
    terms=request['terms']
    if not terms or any(not t.strip() or t not in text for t in terms):
        raise ValueError('匹配词缺少口播依据')
    candidates=[]
    for event in events:
        if event.get('approved') is not True or event.get('privacy_checked') is not True:continue
        if event.get('approved_quote')!=text:continue
        if not all(t in event['description'] for t in terms):continue
        if not 0<=event['in']<event['out']<=source_duration:raise ValueError('录屏标注越界')
        if event['out']-event['in']+.0001>=end-start:candidates.append(event)
    if len(candidates)!=1:raise ValueError('缺少唯一可用录屏，需复核或改用标明的示意图')
    return dict(start=start,seconds=round(end-start,8),offset=candidates[0]['in'],
                description=candidates[0]['description'],quote=text,cue_ids=ids)

def attach(project,manifest,dest):
    data=json.loads(project.read_text(encoding='utf8'))
    spec=json.loads(manifest.read_text(encoding='utf8'))
    source=manifest.parent/spec['source']
    key=spec['layer']
    if not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,63}',key) or key in data['layers']:
        raise ValueError('图层编号无效或已存在')
    if digest(source)!=spec['source_sha256']:raise ValueError('录屏已变化')
    sub=project.parent/data['layers'][spec['subtitle_layer']]
    if sub.suffix.lower()!='.srt':raise ValueError('需要 SRT')
    match=choose(spec,sub.read_text(encoding='utf-8-sig'),spec['events'],data['duration'],probe(source)['duration'])
    main=(project.parent/data['source']).resolve()
    video=probe(main)['video']
    dest.mkdir()
    target=dest/(key+'.mov')
    prepare(source,target,[video['width'],video['height']],spec['box'],match['offset'],match['seconds'])
    for field in ('source','font'):
        if field in data:data[field]=str((project.parent/data[field]).resolve())
    for name,path in data['layers'].items():data['layers'][name]=str((project.parent/path).resolve())
    data['layers'][key]=target.name
    data.setdefault('starts',{})[key]=match['start']
    match.update(layer=key,source_sha256=spec['source_sha256'],output_sha256=digest(target))
    for name,obj in [('evidence',match),('project',data)]:
        (dest/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':attach(*(Path(p).resolve() for p in sys.argv[1:]))
