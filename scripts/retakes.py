"""Rank repeated speech as review suggestions only. Never discard source segments."""
import json,sys,math,re
from pathlib import Path
from difflib import SequenceMatcher
if __package__:
    from .review_cuts import norm,signals
else:
    from review_cuts import norm,signals

def propose(transcript):
    rows=sorted(transcript['segments'],key=lambda x:x['start'])
    if len({s['id'] for s in rows})!=len(rows):raise ValueError('重复编号')
    duration=transcript['duration']
    if not math.isfinite(duration):raise ValueError('时长无效')
    text=[norm(s['text']) for s in rows]
    grouped={}
    emphasis=set()
    for i,s in enumerate(rows):
        if not 0<=s['start']<s['end']<=duration:raise ValueError('时间越界')
        if not text[i]:continue
        if i and text[i-1]==text[i] and s['start']-rows[i-1]['end']<.65 and len(text[i])<=6:
            emphasis.update((i-1,i))
        grouped.setdefault(text[i],[]).append(i)
    def fragment(i):
        key=text[i]
        if not key or re.search(r'(.{2,8})\1',key):return True
        if re.fullmatch(r'(然后|嗯|啊|那个|呃|就是)+',key):return True
        return any(other.startswith(key) and len(other)>=len(key)+3
                   and abs(rows[i]['start']-rows[j]['start'])<=6
                   for j,other in enumerate(text) if j!=i)
    fragments=[fragment(i) for i in range(len(rows))]
    def restart(i):
        if i<1:return False
        if rows[i]['start']-rows[i-1]['end']>.42:return False
        return (min(len(text[i-1]),len(text[i]))>=5 and
                SequenceMatcher(None,text[i-1],text[i]).ratio()>.8)
    def context(i):
        left=right=i
        while left>0 and rows[left]['start']-rows[left-1]['end']<=.42 and i-left<8:
            if fragments[left-1] or restart(left):break
            left-=1
        while right+1<len(rows) and rows[right+1]['start']-rows[right]['end']<=.42 and right-i<8:
            if fragments[right+1] or restart(right+1):break
            right+=1
        return (right-left,right-i)
    recommendations=[]
    for key,indices in grouped.items():
        eligible=[i for i in indices if i not in emphasis]
        if len(key)<4 or len(eligible)<2:continue
        while eligible:
            group=[j for j in eligible if rows[j]['start']-rows[eligible[0]]['start']<=90]
            eligible=eligible[len(group):]
            if len(group)<2:continue
            ranks=sorted(group,key=lambda i:(context(i),i),reverse=True)
            pick=ranks[0]
            tied=fragments[pick] or context(pick)==context(ranks[1]) or context(pick)[0]<2
            # A closely reworded take with stronger context needs semantic review.
            if not tied:
                tied=any(j not in group and abs(rows[j]['start']-rows[pick]['start'])<=90
                         and SequenceMatcher(None,key,text[j]).ratio()>=.9
                         and context(j)>context(pick) for j in range(len(rows)))
            recommendations.append(dict(text=rows[pick]['text'],ids=[rows[i]['id'] for i in group],
                preferred=None if tied else rows[pick]['id'],context=[list(context(i)) for i in group]))
    near=[]
    for i,a in enumerate(text):
        if len(a)<6 or i in emphasis:continue
        for j in range(i+1,len(rows)):
            if rows[j]['start']-rows[i]['start']>90:break
            b=text[j]
            if a==b or j in emphasis or len(b)<6:continue
            if min(len(a),len(b))/max(len(a),len(b))<.65:continue
            score=SequenceMatcher(None,a,b,autojunk=False).ratio()
            if score<.78:continue
            left,right=signals(a),signals(b)
            near.append(dict(ids=[rows[i]['id'],rows[j]['id']],similarity=round(score,3),
                             differences=[k for k in left if left[k]!=right[k]]))
    return dict(review_only=True,source_sha256=transcript['source_sha256'],exact=recommendations,
                preserve=[rows[i]['id'] for i in sorted(emphasis)],similar=near)

if __name__=='__main__':
    src,out=map(Path,sys.argv[1:])
    result=propose(json.loads(src.read_text(encoding='utf8')))
    with out.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(result['exact'],result['preserve'],len(result['similar']))
