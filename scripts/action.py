"""Object animation and semantic checks for explainer videos."""
import math,re
from PIL import Image,ImageDraw,ImageFont
from fx import STYLES,ease
import objects
KINDS=objects.KINDS|{'行程筛选','订阅退款','持续提醒','生活分类'}
CARDS={5,7,14,16,17,20,32,35}
WORDS={3,15,21,29,30}
def check_action(kind,p,evidence):
    if kind in objects.KINDS:return objects.validate(kind,p,evidence)
    if kind=='行程筛选':
        h,delta=p['hour'],p['hours']
        if type(h)!=int or type(delta)!=int or not (0<=h<24 and 1<=delta<24):raise ValueError('时刻范围')
        if not re.search(rf'(?<!\d){h}\s*点',evidence) or not re.search(rf'(?<!\d){delta}\s*小时',evidence):raise ValueError('时间缺少依据')
        if not any(x in evidence for x in ['剔除','来不及','筛选']):raise ValueError('缺少筛选动作依据')
    elif kind=='订阅退款':
        if not ('订阅' in evidence and re.search('退款|追回|退回',evidence)):raise ValueError('需同时提及订阅及退款')
    elif kind=='持续提醒':
        if not re.search('提醒|待办',evidence):raise ValueError('缺少待办或提醒')
    elif kind=='生活分类':
        if not all(re.search(x,evidence) for x in ('人际|关系','健身|健康','财务|理财','导购|购物')):raise ValueError('缺少分类依据')

def family(kind):
    if kind=='人物':return kind
    from fx import number
    from bridge63 import routes
    if kind in KINDS:return kind
    if kind in routes:return '文字' if kind=='比例反问' else kind
    n=number(kind)
    return '文字' if n in WORDS else '卡片' if n in CARDS else str(n)

def audit(scenes):
    groups=[family(s['kind']) for s in scenes]
    lengths=[s['end']-s['start'] for s in scenes]
    total=sum(lengths)
    ratio=0 if not total else sum(l for g,l in zip(groups,lengths) if g in ('文字','卡片'))/total
    flags=[]
    if len(groups)>=4 and ratio>.55:flags.append('文字和卡片占包装时间超过55%，删去复述或使用对象动画')
    for i in range(2,len(groups)):
        if groups[i] in ('文字','卡片') and groups[i-2:i+1]==[groups[i]]*3:flags.append(f'第{i+1}段连续三次相同视觉形式')
    return dict(families=groups,text_card_ratio=round(ratio,3),flags=flags)

def frames(cfg):
    if cfg['kind'] in objects.KINDS:
        yield from objects.frames(cfg)
        return
    colors=STYLES[cfg.get('style') or 'blue-tech-v1']['palette']
    ink,accent,paper=colors['ink'],colors['accent'],colors['paper']
    bg=colors.get('background','#F4F0DF')
    blue='#2864E4';green='#008363';red='#CC493A'
    kind=cfg['kind'];p=cfg['labels']
    title={'行程筛选':'时间变了，推荐也会变','订阅退款':'取消订阅与追回款项','生活分类':'生活中的四类需求','持续提醒':'从待办到主动提醒'}[kind]
    fonts={z:ImageFont.truetype(cfg['font'],z) for z in (26,32,42,51,66)}
    count=round(cfg['duration']*30)
    for j in range(count):
        t=j/(count-1)
        im=Image.new('RGBA',(720,1280),bg)
        d=ImageDraw.Draw(im)
        def line(x,y,u,v,c=ink,w=8):d.line((x,y,u,v),c,w)
        def dot(x,y,r,c):d.ellipse((x-r,y-r,x+r,y+r),fill=c)
        def ring(x,y,r,c=ink,w=6):d.ellipse((x-r,y-r,x+r,y+r),outline=c,width=w)
        def label(x,y,s,z=32,c=ink):d.text((x,y),s,font=fonts[z],anchor='mm',fill=c)
        def rect(x,y,w,h,c=paper,r=22):d.rounded_rectangle((x,y,x+w,y+h),r,fill=c)
        def coin(x,y):
            dot(x,y,49,'#FFD35A');ring(x,y,49,ink,4);label(x,y,'¥',51)
        line(69,135,651,135,ink,3);label(150,99,'AWANG / AI',26);label(587,99,'动画示意',26)
        label(360,232,title,51)
        if kind=='行程筛选':
            q=ease((t-.43)*5)
            hour=p['hour']+q*p['hours']
            dot(240,468,148,paper);ring(240,468,148)
            for i in range(12):
                angle=i*math.pi/6
                dot(240+125*math.sin(angle),468-125*math.cos(angle),5,ink)
            for length,v,c in [(76,hour/12,ink),(107,hour,blue)]:
                line(240,468,240+length*math.sin(v*math.tau),468-length*math.cos(v*math.tau),c,11)
            dot(240,468,10,ink)
            minutes=round(hour*60)
            label(530,469,f'{minutes//60%24:02}:{minutes%60:02}',66)
            rect(75,662,570,286,paper)
            for i in range(6):line(90+i*90,685,140+i*90,928,'#D1DEEB',4)
            for i in range(3):line(88,738+i*86,634,704+i*86,'#D1DEEB',5)
            u=ease((t-.58)*4)
            line(169,833,169+361*u,833-77*u,green,9)
            for i,(x,y) in enumerate([(169,833),(341,777),(530,756)]):
                y-=int(38*(1-ease(t*7-i*.3)))
                c=red if i==1 and u else green
                if i==1:y+=round(115*u)
                d.polygon([(x-29,y-34),(x+29,y-34),(x,y+13)],fill=c);dot(x,y-42,34,c);dot(x,y-42,12,paper)
                if i==1 and u:line(x-33,y-72,x+33,y-9,ink,7)
            if u:label(360,986,'剔除来不及的地点',32,red)
        elif kind=='订阅退款':
            rect(128,336,460,516,'#CAD5E1');rect(115,325,460,516,paper)
            for i in range(10):dot(138+i*46,840,12,bg)
            label(225,426,'自动续订',42)
            q=ease((t-.12)*4)
            rect(393,393,127,67,green if q<.5 else '#8190A1',34)
            dot(487-61*q,426,25,paper)
            for i in range(16):line(150+i*25,512,162+i*25,512,ink,3)
            label(343,615,'订阅费用',42)
            if q:line(217,623,217+260*q,603,red,9)
            u=ease((t-.45)*2)
            rect(346,777,268,170,ink);rect(481,818,145,84,accent)
            dot(515,860,10,paper)
            if t>.4:coin(190+245*u,724-170*math.sin(math.pi*u)+88*u)
            if t>.8:label(213,904,'款项退回',32,green)
        elif kind=='持续提醒':
            rect(106,341,508,526,paper)
            for i in range(3):
                y=450+i*126
                ring(182,y,29)
                line(254,y,254+278*ease(t*6-i*.5),y,ink,11)
                if t>.25+i*.12:
                    line(163,y,180,y+16,green);line(180,y+16,210,y-21,green)
            u=ease((t-.5)*3)
            x=round(866-367*u+10*u*math.sin(38*t));y=808
            dot(x,y,123,blue);dot(x,y+53,17,paper)
            d.pieslice((x-50,y-71,x+50,y+29),180,360,fill=paper)
            rect(x-50,y-23,100,57,paper,4);line(x-65,y+33,x+65,y+33,paper,12)
            if u:label(240,930,'主动提醒',42)
        elif kind=='生活分类':
            for i,s in enumerate(['人际关系','健康健身','财务管理','导购']):
                q=ease(t*6-i*1.25)
                if q==0:continue
                x=218+i%2*284;y=438+i//2*324+round(88*(1-q))
                dot(x,y,117,paper)
                if i==0:
                    for dx in (-37,37):
                        dot(x+dx,y-29,29,blue);rect(x+dx-32,y+11,64,54,blue)
                elif i==1:
                    line(x-78,y,x+78,y,green,15)
                    for dx in (-54,54):rect(x+dx-14,y-44,28,88,green,8)
                elif i==2:coin(x,y)
                else:
                    ring(x,y-29,36);rect(x-65,y-29,130,95,blue,9)
                label(x,y+150,s,32)
        yield im
