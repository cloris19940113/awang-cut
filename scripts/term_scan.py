"""Read-only term triage. No subtitle reference required."""
import json,re,sys
from pathlib import Path
from difflib import SequenceMatcher

LATIN=re.compile(r'[A-Za-z][A-Za-z0-9]*(?:[.+_-][A-Za-z0-9]+)*')

def scan(raw,glossary):
    aliases={}
    known={}
    for name,variants in glossary.items():
        if not name.strip() or not isinstance(variants,list):raise ValueError('词表格式错误')
        key=name.casefold()
        if key in known:raise ValueError('标准名称重复')
        known[key]=name
        for v in variants:
            if not v.strip():raise ValueError('空别名')
            aliases.setdefault(v.casefold(),set()).add(name)
    findings=[]
    for seg in raw['segments']:
        text=seg['text']
        words=seg.get('words') or []
        accurate=bool(words) and ''.join(w['text'] for w in words)==text
        offsets=[]
        pos=0
        if accurate:
            for word in words:
                offsets.append((pos,pos+len(word['text']),word))
                pos=offsets[-1][1]
        spans={m.span() for m in LATIN.finditer(text)}
        for alias in aliases:
            if LATIN.fullmatch(alias):continue
            spans.update(m.span() for m in re.finditer(re.escape(alias),text,re.I))
        for start,end in sorted(spans):
            token=text[start:end]
            k=token.casefold()
            if k in known:continue
            choices=sorted(aliases.get(k,()))
            if not choices and LATIN.fullmatch(token) and len(token)>=4:
                choices=[name for key,name in known.items() if LATIN.fullmatch(name)
                         and SequenceMatcher(None,k,key).ratio()>=.75]
            covered=[w for a,b,w in offsets if a<end and b>start]
            a,b=(covered[0]['start'],covered[-1]['end']) if covered else (seg['start'],seg['end'])
            findings.append(dict(id=seg['id'],start=a,end=b,term=token,candidates=choices,
                                 context=text,precision='word' if covered else 'segment'))
    return dict(source_sha256=raw['source_sha256'],review_only=True,findings=findings)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('report',type=Path)
    parser.add_argument('--terms',type=Path)
    args=parser.parse_args()
    data=scan(json.loads(args.source.read_text(encoding='utf8')),
              json.loads(args.terms.read_text(encoding='utf8')) if args.terms else {})
    with args.report.open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
    print('review',len(data['findings']))
