"""Portable diagrams. All text and quantities are grounded in cue text."""
import math
from PIL import Image,ImageDraw,ImageFont
from fx import STYLES,ease
from functools import lru_cache

KINDS={'对象筛选','资源转移','分类拼图','事件触发','同量对照'}
def validate(kind,p,evidence):
    items=p['items']
    if not isinstance(items,list) or len(items) not in ([2,3,4] if kind=='分类拼图' else [2]):
        raise ValueError('对象数量不符')
    text=''.join(evidence.split())
    for word in items:
        if not isinstance(word,str) or not 0<len(word)<=12 or ''.join(word.split()) not in text:
            raise ValueError('对象没有原话依据 '+str(word))
    if kind=='同量对照':
        if not p.get('unit') or len(p['values'])!=2 or max(p['values'])<=0:raise ValueError('对照需要同单位数据')
        for item,v in zip(items,p['values']):
            if v<0 or item!=f"{v:g}"+p['unit']:raise ValueError('计量不符')
    if kind=='对象筛选' and not any(x in text for x in ['筛选','过滤','剔除','排除','去掉','去重','淘汰']):raise ValueError('缺少筛选依据')
    if kind=='资源转移' and not any(x in text for x in ['传','交给','转','发送','移','保存到','导入','同步','退回','发到','导出']):raise ValueError('缺少流转依据')
    if kind=='事件触发' and not any(x in text for x in ['自动','一旦','触发','之后','然后','就','提醒','通知','时','完成后']):raise ValueError('缺少触发依据')
    if kind!='同量对照' and text.index(items[0].replace(' ',''))>text.index(items[1].replace(' ','')):raise ValueError('对象顺序与原话不符')

def frames(cfg):
    k,p=cfg['kind'],cfg['labels']
    items=p['items']
    c=STYLES[cfg.get('style') or 'blue-tech-v1']['palette']
    bg=c.get('background',c['paper']);ink=c['ink'];accent=c['accent']
    hi='#fff' if cfg.get('style') in ('blue-tech-v1',None) else ink
    mint='#67E2BB';red='#F46D52'
    @lru_cache(None)
    def font(z):return ImageFont.truetype(cfg['font'],z)
    count=round(cfg['duration']*30)
    for frame in range(count):
        t=frame/(count-1)
        im=Image.new('RGBA',(720,1280),bg);d=ImageDraw.Draw(im)
        def txt(x,y,s,size=44,color=ink,w=580):
            z=min(size,int(size*w/max(1,font(size).getlength(s))))
            d.text((x,y),s,font=font(z),fill=color,anchor='mm')
        def line(x,y,u,v,col=ink,z=7):d.line((x,y,u,v),fill=col,width=z)
        def circle(x,y,r,col):d.ellipse((x-r,y-r,x+r,y+r),fill=col)
        def box(x,y,w,h,col,r=16):d.rounded_rectangle((x,y,x+w,y+h),min(r,w/2,h/2),fill=col)
        def icon(x,y,s,color):
            if any(a in s for a in ['音','声','歌','播客']):
                for i,h in enumerate([15,35,50,25,10]):box(x-46+i*21,y-h,10,h*2,color)
            elif any(a in s for a in ['图','照','画','视频']):
                box(x-60,y-46,120,92,color);circle(x+28,y-19,11,ink)
                d.polygon([(x-51,y+34),(x-15,y-12),(x+37,y+34)],ink)
            elif any(a in s for a in ['云','网络']):
                for dx,dy,r in [(-35,6,29),(0,-10,42),(39,4,31)]:circle(x+dx,y+dy,r,color)
                box(x-32,y,75,35,color)
            elif any(a in s for a in ['提醒','通知','消息']):
                box(x-59,y-41,118,75,color)
                d.polygon([(x-30,y+30),(x-30,y+56),(x-3,y+30)],color)
                for a in (-25,0,25):circle(x+a,y,6,ink)
            elif any(a in s for a in ['表','数据','分析']):
                for i,h in enumerate([40,90,65]):box(x-52+i*38,y+43-h,26,h,color,5)
            else:
                box(x-42,y-54,84,108,color,9)
                for a in (-23,0,23):line(x-24,y+a,x+24,y+a,ink,5)
        line(62,146,658,146,ink,3)
        txt(151,102,'AWANG / AI',26);txt(568,102,'过程示意',26)
        txt(360,250,k,55)
        q=ease((t-.17)*1.75)
        if k=='分类拼图':
            for i,item in enumerate(items):
                u=ease((t-i*.68/len(items))*4)
                if u<=0:continue
                x=218+i%2*284;y=(606 if len(items)==2 else 474+i//2*284)+round(72*(1-u))
                box(x-128,y-122,256,247,ink,24);icon(x,y-18,item,mint if i%2 else '#FCDA7E')
                txt(x,y+78,item,35,'white',222)
        elif k=='同量对照':
            for i,(v,item) in enumerate(zip(p['values'],items)):
                x=215+i*290
                h=round(365*ease((t-i*.25)*2.3)*v/max(p['values']))
                if h:box(x-84,850-h,168,h,ink if not i else accent)
                if t>i*.25:txt(x,797-h,item,49,ink,248)
                txt(x,917,['原来','现在'][i],33)
            line(81,851,639,851)
        elif k=='对象筛选':
            for i,item in enumerate(items):txt(360,359+i*567,item,41)
            d.polygon([(93,502),(627,502),(416,651),(416,699),(304,699),(304,651)],ink)
            for i in range(7):
                x=126+i*78
                u=ease((t-i*.035)*1.6)
                if i in (1,3,5):
                    x=x+(360-x)*u+(i-3)*51*u
                    y=445+348*u
                    circle(x,y,26,mint);line(x-10,y,x,y+9);line(x,y+9,x+12,y-10)
                else:
                    y=445+21*u
                    circle(x,y,23,red);line(x-8,y-8,x+8,y+8);line(x+8,y-8,x-8,y+8)
        else:
            for i,item in enumerate(items):
                x=170+380*i
                circle(x,583,108,ink);icon(x,583,item,mint if i==0 or q>.94 else '#8793A8')
                txt(x,760,item,39,ink,286)
            line(278,583,442,583,ink)
            if k=='资源转移':
                for j in range(3):
                    u=min(1,max(0,(t-j*.11-.08)*1.63))
                    x=274+176*u;y=583-98*math.sin(math.pi*u)
                    box(x-14,y-14,28,28,accent,6)
            else:
                circle(280+161*q,583,17,accent)
                if q>.92:
                    for i in range(5):
                        a=math.pi*(1.15+i*.17)
                        line(550+128*math.cos(a),583+128*math.sin(a),550+155*math.cos(a),583+155*math.sin(a),accent)
        yield im
