"""Apply project-specific corrections supported by overlapping reviewed subtitles."""
import copy,json,re,sys
from pathlib import Path

def seconds(text):
    h,m,s=text.replace(',','.').split(':')
    return int(h)*3600+int(m)*60+float(s)

def cues(srt):
    for block in re.split(r'\n\s*\n',srt.strip()):
        number,span,text=block.split('\n',2)
        a,b=map(seconds,span.split(' --> '))
        if not 0<=a<b:raise ValueError('字幕时间错误')
        yield int(number),a,b,text.replace('\n','')

def correct(raw,rules,srt):
    result=copy.deepcopy(raw)
    if result.get('corrections') or rules['source_sha256']!=raw['source_sha256']:
        raise ValueError('原片不匹配或重复校对')
    captions=list(cues(srt))
    rows=result['segments']
    index={s['id']:s for s in rows}
    if len(index)!=len(rows):raise ValueError('句子编号重复')
    changes=[]
    for rule in rules['changes']:
        s=index[rule['id']]
        old,new=rule['from'],rule['to']
        if not old.strip() or not new.strip() or old==new or s['text'].count(old)!=1:
            raise ValueError('原词不唯一或无效')
        words=s['words']
        if ''.join(w['text'] for w in words)!=s['text']:
            raise ValueError('词与原文不一致')
        start=s['text'].index(old)
        end=start+len(old)
        offsets=[0]
        for w in words:offsets.append(offsets[-1]+len(w['text']))
        if start not in offsets or end not in offsets:raise ValueError('替换跨越词边界')
        i,j=offsets.index(start),offsets.index(end)
        group=words[i:j]
        if any(w.get('corrected') for w in group):raise ValueError('重复替换')
        a,b=group[0]['start'],group[-1]['end']
        refs=[(n,t) for n,x,y,t in captions if x<b and y>a]
        evidence=''.join(t for n,t in refs)
        if evidence.count(new)!=1 or old in evidence:
            raise ValueError(f"第 {s['id']} 句缺少明确字幕依据")
        if 'original_text' not in s:
            s['original_text']=s['text']
            s['original_words']=copy.deepcopy(words)
        words[i:j]=[dict(text=new,start=a,end=b,corrected=True)]
        s['text']=''.join(w['text'] for w in words)
        changes.append(dict(rule,start=a,end=b,cues=[n for n,t in refs]))
    result['corrections']=changes
    return result

if __name__=='__main__':
    raw,rules,ref,dst=map(Path,sys.argv[1:])
    data=correct(json.loads(raw.read_text()),json.loads(rules.read_text()),ref.read_text(encoding='utf-8-sig'))
    with dst.open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
    print('verified corrections',len(data['corrections']))
