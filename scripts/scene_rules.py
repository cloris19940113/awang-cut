"""Check semantic scene choices before rendering anything."""
import re
from action import KINDS,check_action,audit
from bridge63 import routes,styles,read
fields={s['kind']:set(s['labels']) for s in read('example-scenes')}
def validate(cfg,captions,duration):
    if cfg.get('style') is not None and cfg['style'] not in styles:raise ValueError('未知风格')
    if not cfg['scenes']:raise ValueError('分镜为空')
    prev=0
    history=[]
    for scene in cfg['scenes']:
        kind=scene['kind']
        from fx import number,validate as check_fx
        if kind not in KINDS and kind not in routes and number(kind)==19:
            raise ValueError('FX19 应放在 sounds 中')
        a,b=[round(scene[k]*30)/30 for k in ('start','end')]
        if not prev<=a<b<=duration+.001 or b-a<.7:raise ValueError('分镜时间异常')
        prev=b
        history.append(kind)
        if history[-3:]==[kind]*3:raise ValueError('连续三段重复表现形式')
        evidence=''.join(c['text'] for c in captions if c['start']<b and c['end']>a)
        if not evidence:raise ValueError('缺少字幕依据')
        labels=scene['labels']
        if kind in KINDS:
            check_action(kind,labels,evidence)
            continue
        if kind not in routes:
            n=number(kind)
            check_fx(n,labels)
            if n in (22,23) and str(labels['value'])+'%' not in evidence.replace(' ',''):
                raise ValueError('数字缺少字幕依据')
            continue
        if set(labels)!=fields[kind]:raise ValueError('文案字段不完整 '+kind)
        def short(s,n):
            if not isinstance(s,str) or not s.strip() or len(s)>n or '\n' in s:raise ValueError('文案长度异常 '+kind)
        for key,value in labels.items():
            if key=='days':
                if type(value)!=int or not 1<=value<=14:raise ValueError('日历范围为1至14日')
            elif key in ('tracks','parts'):
                if not isinstance(value,list) or len(value)!=3:raise ValueError(key)
                for text in value:short(text,3)
            elif key=='tools':
                if not isinstance(value,list) or len(value)!=2:raise ValueError(key)
                for row in value:
                    if not isinstance(row,list) or len(row)!=3:raise ValueError(key)
                    for text,n in zip(row,[9,5,12]):short(text,n)
            elif key=='percent':
                if not re.fullmatch(r'\d{1,3}%',value) or value not in evidence.replace(' ',''):raise ValueError('百分比缺少原话依据')
            elif key=='recovery' and value=='':continue
            else:short(value,dict(prefix=2,time=3,resource=5,summary=8,recovery=10,decision=8,result=4).get(key,10))

    flags=audit(cfg['scenes'])['flags']
    if flags:raise ValueError(flags)
