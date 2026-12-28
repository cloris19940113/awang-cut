"""Compile an editor's cue-linked storyboard to independent ASS motion layers."""
from pathlib import Path
import json,re,sys,unicodedata
from correct_terms import cues
from draft_writer import probe,digest

HEADER="""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Card,{font},40,&H00FFFFFF,&H00FFFFFF,&H001D1711,&H001D1711,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def clock(t):
    m,cs=divmod(round(t*100),6000)
    return f'{m//60}:{m%60:02}:{cs//100:02}.{cs%100:02}'

def color(value):
    if not re.fullmatch('[a-fA-F0-9]{6}',value):raise ValueError('颜色须为六位十六进制')
    return '&H'+value[4:]+value[2:4]+value[:2]+'&'

def safe(text):
    if not text.strip() or any(c in text for c in '{}\\\r\n'):raise ValueError('卡片文案为空或含控制符')
    return text

def compose(scene,rows,w,h,theme):
    first,last=scene['range']
    if first>last or first not in rows or last not in rows:raise ValueError('分镜范围错误')
    start,end=rows[first][0],rows[last][1]
    if end-start<.8:raise ValueError('分镜停留过短')
    items=scene['items']
    if not 1<=len(items)<=3:raise ValueError('每组最多三个重点')
    accent=scene.get('accent',theme)
    c=color(accent)
    s=min(w,h)/720
    y=round(h*scene.get('y',.098 if h>w else .16))
    height=round(100*s)
    if not height/2+12*s<=y<=h*.75-height/2:raise ValueError('卡片越界')
    badge=scene.get('form')=='badge'
    if badge and len(items)!=1:raise ValueError('徽标只承载一个重点')
    width=round(min(w*(.40 if badge else .88),1080*s))
    gap=round(12*s)
    cell=(width-gap*(len(items)-1))//len(items)
    events=[]
    def event(layer,a,tag,body):
        events.append(f'Dialogue: {layer},{clock(a)},{clock(end)},Card,,0,0,0,,{{{tag}}}{body}\n')
    def rect(x,y,bw,bh):
        return f'm {x} {y} l {x+bw} {y} {x+bw} {y+bh} {x} {y+bh}'
    prior=first
    for i,item in enumerate(items):
        cue=item['cue']
        if not prior<=cue<=last or (i==0 and cue!=first):raise ValueError('逐项入场顺序错误')
        prior=cue
        a=rows[cue][0]
        if end-a<.65:raise ValueError('末项停留过短')
        if not item['evidence'] or item['evidence'] not in ''.join(rows[n][2] for n in rows if cue<=n<=last):
            raise ValueError('缺少口播原文依据')
        x=(w-width)//2+i*(cell+gap)
        top=y-height//2
        center=x+cell//2
        dur=round((end-a)*1000)
        move=scene.get('motion','rise')
        dx,dy={'rise':(0,22),'slide':(-26,0),'drop':(0,-18)}[move]
        def style(px,py):
            return rf'\move({px+round(dx*s)},{py+round(dy*s)},{px},{py},0,210)\fad(110,130)'
        bg=c if badge else '&H291D13&'
        event(0,a,style(x,top)+rf'\an7\p1\c{bg}',rect(0,0,cell,height))
        bar='&H291D13&' if badge else c
        event(1,a,style(x,top+height-round(5*s))+rf'\an7\p1\c{bar}\fscx2\t(210,{dur-100},\fscx100)',rect(0,0,cell,round(5*s)))
        for text,dy0,size,ink in [(item['label'],-23,21,c),(item['text'],12,39,'&HFFFFFF&')]:
            length=sum(1 if unicodedata.east_asian_width(ch) in 'WF' else .64 for ch in safe(text))
            fs=min(round(size*s),int((cell-22*s)/length))
            if fs<17*s:raise ValueError('文案过长 '+text)
            pop=''
            if badge:
                ink='&H291D13&'
                if dy0>0:pop=r'\fscx75\fscy75\t(0,160,\fscx125\fscy125)\t(160,330,\fscx105\fscy105)'
            event(2,a,style(center,y+round(dy0*s))+rf'\fs{fs}\c{ink}'+pop,text)
    return start,end,''.join(events),[int(accent[i:i+2],16) for i in (0,2,4)] if not badge else [19,29,41],y,height,width

def build(path,folder):
    req=json.loads(path.read_text(encoding='utf8'))
    source,sub,font=[(path.parent/req[k]).resolve(strict=True) for k in ('source','subs','font')]
    info=probe(source)
    w,h=[info['video'][k] for k in ('width','height')]
    records=list(cues(sub.read_text(encoding='utf-8-sig')))
    rows={i:(a,b,t) for i,a,b,t in records}
    if len(rows)!=len(records) or not req['brief'].strip():raise ValueError('字幕编号重复或缺少要求')
    header=HEADER.format(w=w,h=h,font=safe(req['font_name']))
    layers={'subs':str(sub)}
    checks=[]
    beats=[]
    files={}
    prev=0
    for scene in req['scenes']:
        key=scene['id']
        if not re.fullmatch('[a-z][a-z0-9_]{0,38}',key) or key in layers:raise ValueError('图层编号错误')
        a,b,events,rgb,y,height,width=compose(scene,rows,w,h,req['accent'])
        if a<prev or b>info['duration']+.001:raise ValueError('分镜重叠或越界')
        prev=b
        layers[key]=key+'.ass'
        files[key]=header+events
        beats.append(dict(id=key+'-1',layer=key,group=key,cue=scene['range'][0],start=a,end=b,question=safe(scene['question'])))
        # Sample the actual progress bar, outside the text region.
        box=[(w-width)//2,y-height//2+height-round(5*min(w,h)/720),width,round(5*min(w,h)/720)]
        area=box[2]*box[3]
        checks.append(dict(id=key,layer=key,box=box,rgb=rgb,tolerance=32 if scene.get("form")=="badge" else 65,
            samples=[[a+.25,0,area],[b-.18,max(10,area//6),area]],growth=[0,1,max(5,area//12)]))
    if not beats:raise ValueError('分镜为空')
    project=dict(source=str(source),font=str(font),layers=layers,duration=info['duration'],
        locked=['subs'],visual_checks=checks,pacing=dict(subs='subs',beats=beats,
        limits=dict(min_seconds=.7,units_per_second=9,max_groups=1,max_lead=.8,max_delay=.5)))
    folder.mkdir()
    req['fingerprints']={k:digest(p) for k,p in [('source',source),('subs',sub),('font',font)]}
    (folder/'story.lock.json').write_text(json.dumps(req,ensure_ascii=False,indent=2),encoding='utf8')
    for key,text in files.items():(folder/layers[key]).write_text(text,encoding='utf8')
    (folder/'project.json').write_text(json.dumps(project,ensure_ascii=False,indent=2),encoding='utf8')
    print('scenes',len(beats),'cues',len(rows))

if __name__=='__main__':build(*(Path(x).resolve() for x in sys.argv[1:]))
