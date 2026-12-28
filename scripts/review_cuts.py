"""Audit a single-source edit against reviewed transcript IDs and source times."""
import json,sys,math,re
from difflib import SequenceMatcher
from pathlib import Path

def norm(text):
    return re.sub(r'[，。！？、；：…“”\s]+','',text.casefold())

def signals(text):
    text=text.replace('一下','')
    return {name:re.findall(pattern,text.casefold()) for name,pattern in (
        ('数字',r'[+-]?\d+(?:[.,]\d+)*[%％]?|[零一二三四五六七八九十百千万亿两]+'),
        ('否定',r'不|没有|没|未|别(?!的)|无|禁止'),
        ('英文名称',r'[a-z][a-z0-9_-]*'))}

def audit(transcript,review,plan):
    segs=sorted(transcript['segments'],key=lambda s:s['start'])
    decisions=review['decisions']
    clips=plan['clips']
    if not segs or not clips or len(review['sources'])!=1:
        raise ValueError('需要单一原片和非空时间线')
    src=review['sources'][0]
    index={d['segment']:d for d in decisions}
    ids={s['id'] for s in segs}
    if len(index)!=len(decisions) or len(ids)!=len(segs) or ids!=set(index):
        raise ValueError('句子编号重复、遗漏或多余')
    for d in decisions:
        if (d['category'] not in ('保留','重复表达','失败重录') or
            d['source_id']!=src['id'] or not d['reason'].strip() or not d['group'].strip()):
            raise ValueError('缺少有效的逐句结论')
    duration=transcript['duration']
    if not math.isfinite(duration):raise ValueError('时长无效')
    def spans(rows,a,b):
        last=0
        for r in rows:
            if not last<=r[a]<r[b]<=duration:raise ValueError('时间重叠、倒序或越界')
            last=r[b]
    spans(segs,'start','end')
    spans(clips,'in','out')
    if any(c['source']!=src['source'] for c in clips):raise ValueError('原片路径不匹配')
    keep=[s for s in segs if index[s['id']]['category']=='保留']
    if not keep:raise ValueError('没有保留内容')
    rows=[]
    errors=[]
    pending=[]
    for s in segs:
        k=s['id']
        d=index[k]
        overlap=sum(max(0,min(s['end'],c['out'])-max(s['start'],c['in'])) for c in clips)
        row=dict(id=k,start=s['start'],end=s['end'],text=s['text'],decision=d['category'],
                 group=d['group'],reason=d['reason'],used_seconds=round(overlap,4))
        if d['category']=='保留':
            if s['end']-s['start']-overlap>0.001:errors.append([k,'保留句被截断'])
        else:
            if overlap>0.001:errors.append([k,'删除句仍在片中'])
            candidates=[x for x in keep if index[x['id']]['group']==d['group']]
            if not candidates:errors.append([k,'同组无保留句'])
            else:
                t=norm(s['text'])
                best=max(candidates,key=lambda x:SequenceMatcher(None,t,norm(x['text'])).ratio())
                row['compare_id']=best['id']
                row['compare_text']=best['text']
                left,right=signals(s['text']),signals(best['text'])
                row['priority']=[name for name in left if left[name]!=right[name]]
                if not t or t!=norm(best['text']) or row['priority']:pending.append(k)
        rows.append(row)
    return dict(timeline_errors=errors,kept=len(keep),needs_semantic_check=pending,rows=rows)

if __name__=='__main__':
    a,b,c,out=map(Path,sys.argv[1:])
    report=audit(*(json.loads(p.read_text()) for p in (a,b,c)))
    with out.open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
    print('kept',report['kept'],'review',len(report['needs_semantic_check']),'errors',report['timeline_errors'])
    if report['timeline_errors']:sys.exit(1)
    if report['needs_semantic_check']:sys.exit(2)
