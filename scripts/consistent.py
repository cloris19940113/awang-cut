"""Deterministic rough cut and a common, additive model budget."""
import re
from copy import deepcopy
from semantic import compile_plan, receipt, MAP, RULE
from semantic import NEG
from scene_rules import validate

def rough(raw,source):
    """Collapse adjacent literal restarts only. Never delete a changed claim."""
    rows=[]
    review=[]
    previous=0
    for seg in raw['segments']:
        a,b=seg['start'],seg['end']
        text=seg['text'].strip()
        if not (previous<=a<b<=raw['duration']+.001) or not text:
            raise ValueError('转写时间重叠、越界或空白，需复核')
        previous=b
        if len(re.findall('[一-鿿]',text))>12*(b-a):
            raise ValueError('疑似转写时间异常，请复核段 '+str(seg['id']))
        # In-sentence restart requires a real word boundary.
        words=list(seg.get('words') or [])
        while words:
            m=re.match(r'([^,，]{2,})[,，]',text)
            if not m or not text[m.end():].startswith(m[1]):break
            n=next((j for j in range(1,len(words)) if ''.join(w['text'] for w in words[:j]).strip()==m[0]),None)
            if not n or not a<words[n]['start']<b:break
            words=words[n:]
            a=words[0]['start']
            text=text[m.end():]
            review.append([seg['id'],'句内重启'])
        if rows:
            last=rows[-1]
            prefix=last[2].rstrip('，,、')
            if (a-last[1]<=2 and len(prefix)>=4 and
                (text==last[2] or (text.startswith(prefix) and re.search('在$|把$|将$|的$|一个$',prefix)))):
                review.append([last[3],'重复或重启，核听是否强调'])
                rows.pop()
        rows.append((a,b,text,seg['id'],words))
    # Only collapse a restart block if every discarded content word is
    # restated, in order. Protect figures, polarity and version changes.
    def markers(t):
        return re.findall(r'\d+(?:[.]\d+)?|不|无|否|没|旧版|新版|[零一二两三四五六七八九十百]+(?=元|天|年|周|倍|次|个)',t)
    drop=set()
    for i,r in enumerate(rows):
        if r[2] not in ('叫什么','怎么说') or i+3>=len(rows):continue
        a,b=rows[i+1][2],rows[i+2][2]
        if len(a)<3 or len(a)!=len(b) or a[1:]!=b[1:] or markers(a+b):continue
        for j in range(i+3,min(i+6,len(rows)-1)):
            if i>=2 and rows[j][2]==rows[i-2][2] and rows[j+1][2].startswith(rows[i-1][2]) and b in rows[j+1][2]:
                drop.update(range(i-2,j))
                break
    for i,first in enumerate(rows):
        if len(first[2])<5:continue
        for j in range(i+2,min(i+7,len(rows)-1)):
            if rows[j][0]-first[0]>18 or rows[j][2]!=first[2]:continue
            rest=''.join(r[2] for r in rows[j+1:j+4])
            last=0
            for r in rows[i+1:j]:
                v=r[2]
                if v in ('首先','叫什么','怎么说'):continue
                if markers(v) or not v:break
                for ch in v:
                    last=rest.find(ch,last)+1
                    if not last:break
                if not last:break
            else:
                drop.update(range(i,j))
                break
    review.extend([rows[n][3],'重复段，核听'] for n in sorted(drop))
    rows=[r for n,r in enumerate(rows) if n not in drop]
    clips=[];caps=[];frames=0
    for i,(a,b,text,key,words) in enumerate(rows):
        lo=max(a-.10,(rows[i-1][1]+a)/2 if i else 0)
        hi=min(b+.10,(b+rows[i+1][0])/2 if i+1<len(rows) else raw['duration'])
        # Padding cannot include a discarded take.
        lo=max([lo]+[s['end'] for s in raw['segments'] if s['end']<=a])
        hi=min([hi]+[s['start'] for s in raw['segments'] if s['start']>=b])
        count=round((hi-lo)*30)
        if count<1:raise ValueError('片段不足一帧')
        clips.append({'source':str(source),'in':lo,'out':hi})
        parts=[(a,b,text)]
        if b-a>4 or len(text)>22:
            if not words or ''.join(w['text'] for w in words).strip()!=text:
                raise ValueError('长句缺少可靠逐词时间 '+str(key))
            parts=[]
            for w in words:
                if not parts or w['end']-parts[-1][0]>4 or len(parts[-1][2]+w['text'])>22:
                    parts.append((w['start'],w['end'],w['text']))
                else:
                    start,_,value=parts.pop()
                    parts.append((start,w['end'],value+w['text']))
        for start,end,value in parts:
            caps.append(dict(start=frames/30+start-lo,end=frames/30+min(end-lo,count/30),
                             text=value.strip().replace('百分之百','100%')))
        frames+=count
    return dict(clips=clips,captions=caps,cut_review=review)

def reserve(rows,base):
    # Cover entire optional cues, at both master and 1.2x delivery rates.
    def size(s,rate):
        return round(round(s['end']*30)/rate)-round(round(s['start']*30)/rate)
    rates=(1,1.2)
    left=[sum(size(s,r) for s in base)*14//86 for r in rates]
    slots=[]
    for row in rows:
        if re.search(NEG,row['evidence']) or row['kind']!='人物' or row['end']-row['start']<1.2:continue
        if not re.search('自动|筛选|过滤|交给|导入|传到|包括|分为|包含|同步到',row['evidence']):continue
        cost=[size(row,r) for r in rates]
        if all(0<c<=n for c,n in zip(cost,left)):
            slots.append(row['id'])
            left=[n-c for c,n in zip(cost,left)]
    return slots

def build(caps,hints,root,duration):
    plan=compile_plan(caps,None,root)
    base=deepcopy(plan['scenes'])
    rows=plan['decisions']
    slots=reserve(rows,base)
    used=[]
    for row in rows:
        if row['id'] not in slots:continue
        a=int(row['id'][1:])
        b=sum(c['start']<row['end'] for c in caps)
        for h in hints if isinstance(hints,list) else []:
            if not isinstance(h,dict) or h.get('range')!=[a,b]:continue
            items=h.get('items')
            if not isinstance(items,list) or not 2<=len(items)<=4 or not all(isinstance(v,str) and 0<len(v)<=10 and v in row['evidence'] for v in items):continue
            if len(set(items))!=len(items):continue
            for pattern,kind,tid in [('自动','事件触发','operation'),('筛选|过滤','对象筛选','condition'),
                     ('交给|导入|传到|同步到','资源转移','pipeline'),('包括|包含|分为','分类拼图','hierarchy')]:
                if re.search(pattern,row['evidence']):break
            else:continue
            labels=dict(items=items)
            scene=dict(kind=kind,start=row['start'],end=row['end'],labels=labels)
            scenes=sorted(plan['scenes']+[scene],key=lambda s:s['start'])
            try:validate(dict(scenes=scenes),caps,duration)
            except ValueError:continue
            from semantic import TYPES
            mechanism=MAP[kind][3]
            row.update(kind=kind,type=tid,task=RULE['type_tasks'][tid],labels=labels,
                       function=TYPES[tid]['label'],judgement=TYPES[tid]['judgement'],
                       selected_mechanism=mechanism,legacy_binding=RULE['DEFINITIONS'][mechanism],
                       legacy=RULE['TASKS'][RULE['type_tasks'][tid]],reason='原文对象补充',candidates=[kind])
            plan['scenes']=scenes
            used.append(row['id'])
            break
    plan.update(ai_information=receipt(rows),budget=dict(limit=.14,base=base,slots=slots,used=used),
                quality='待审片' if base else '未命中动效，需人工复核')
    return plan
