"""Portable FX03–35. Original Pillow implementations, no bundled user media."""
import json,math,subprocess,sys,wave,struct
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from draft_writer import read,probe
LIB=Path(__file__).resolve().parents[1]/'library'
CAT=read(LIB/'effects.json')
STYLES=read(LIB/'styles.json')
FULL={5,6,7,13,14,16,17,20,22,23,24,25,26,32,33,34,35}
MEDIA={13:['image','presenter'],25:['image'],26:['image','presenter'],27:['cutout'],28:['cutout'],31:['image'],34:['image']}
NAMES={x['name']:k for k,x in CAT.items()}

def number(kind):
    key=NAMES.get(kind,kind)
    if key not in CAT:raise ValueError('未知特效 '+key)
    return int(key[2:])

def validate(n,p):
    if n==19:return
    if not isinstance(p.get('text'),str) or not p['text'].strip() or len(p['text'])>24:raise ValueError('text 需要1–24字')
    for field in MEDIA.get(n,[]):
        if not p.get(field):raise ValueError('需要素材 '+field)
    if n in (7,14,16,20,32,35):
        items=p.get('items',[])
        if not isinstance(items,list) or not 2<=len(items)<= (2 if n==14 else 3) or any(not isinstance(i,str) or not 0<len(i)<=16 for i in items):raise ValueError('items 数量或长度不合适')
        if n in (14,32) and p.get('selected',0) not in range(len(items)):raise ValueError('selected')
    if n in (22,23) and not 0<=p['value']<=100:raise ValueError('value 0–100')
    if n in (30,32,35) and not 0<len(p['detail'])<=32:raise ValueError('detail')
    if n==34:
        x,y,w,h=p['roi']
        if min(x,y)<0 or min(w,h)<=0 or x+w>1 or y+h>1:raise ValueError('roi 超出素材')

def sound(path):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,48000,0,'NONE','NONE'))
        for i in range(8640):
            t=i/48000
            f.writeframesraw(struct.pack('<h',round(7800*min(1,t*400)*math.exp(-27*t)*math.sin(2*math.pi*(900-1300*t)*t))))

def ease(t):return 1-(1-min(1,max(0,t)))**3

def source(path,count,offset=0):
    path=Path(path)
    if path.suffix.lower() in ('.png','.jpg','.jpeg','.webp'):
        img=ImageOps.exif_transpose(Image.open(path)).convert('RGBA')
        for _ in range(count):yield img
        return
    v=probe(path)['video']
    w,h=v['width'],v['height']
    with subprocess.Popen(['ffmpeg','-v','error','-ss',str(offset),'-noautorotate','-i',str(path),'-vf','fps=30','-frames:v',str(count),'-f','rawvideo','-pix_fmt','rgba','-'],stdout=subprocess.PIPE) as proc:
        try:
            for i in range(count):
                buf=proc.stdout.read(w*h*4)
                if len(buf)!=w*h*4:raise ValueError('素材不足 '+str(path))
                yield Image.frombytes('RGBA',(w,h),buf)
        finally:
            proc.stdout.close()
            if proc.poll() is None:proc.terminate()

class Scene:
    def __init__(self,cfg):
        self.c=cfg
        self.n=number(cfg['kind'])
        self.p=cfg['labels']
        validate(self.n,self.p)
        self.style=cfg.get('style') or 'black-yellow-paper'
        self.colors=STYLES[self.style]['palette']
        self.font=lru_cache(64)(lambda sz:ImageFont.truetype(cfg['font'],sz))
        self.inputs={k:source(self.p[k],round(cfg['duration']*30),self.p.get(k+'_offset',0)) for k in MEDIA.get(self.n,[])}

    def draw(self,t):
        n,p,c=self.n,self.p,self.colors
        media={k:next(v) for k,v in self.inputs.items()}
        ink,accent,paper=c['ink'],c['accent'],c['paper']
        dark=self.style=='blue-tech-v1'
        fg='#FFFFFF' if dark else ink
        bg=c.get('background',paper)
        im=Image.new('RGBA',(720,1280),bg if n in FULL else (0,0,0,0))
        d=ImageDraw.Draw(im)
        r={'blue-tech-v1':24,'white-minimal-v1':8,'black-yellow-paper':2}[self.style]
        def box(x,y,w,h,color,edge=False):
            if w<=0 or h<=0:return
            if edge and r==2:d.rectangle((x+8,y+8,x+w+8,y+h+8),ink)
            d.rounded_rectangle((x,y,x+w,y+h),min(r,w/2,h/2),fill=color,outline=ink if edge else None,width=3)
        def text(x,y,s,size=44,col=ink,width=566):
            font=self.font(size)
            size=min(size,int(width*size/max(1,font.getlength(s))))
            if size<20:raise ValueError('请缩短文案 '+s)
            d.text((x,y),s,font=self.font(size),fill=col,anchor='mm')
        def dot(x,y,rad,color):
            d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=color)
        def pic(image,x,y,w,h,fit=False):
            w,h=int(w),int(h)
            a=(ImageOps.fit if fit else ImageOps.contain)(image,(w,h))
            if fit:
                mask=Image.new('L',a.size)
                ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),24,fill=255)
                a.putalpha(mask)
            im.alpha_composite(a,(int(x+(w-a.width)/2),int(y+(h-a.height)/2)))
        a=ease(t*4);title=p['text'];items=p.get('items',[])
        if n in FULL:
            box(60,135,70,12,accent)
            text(360,228+25*(1-a),title,58)
        if n in (3,15,21,29):
            y=154+round((1-a)*38)
            box(72,y,576,134,accent if n==3 else paper,True)
            if n==21:
                dot(182,y+150,20,paper);dot(150,y+186,10,ink)
            if n==29:
                dot(144,y+68,46,accent)
                for x in [128,160]:dot(x,y+59,5,fg)
                d.arc((123,y+52,165,y+94),10,170,fill=fg,width=5)
            s=title[:math.ceil(len(title)*min(1,t*1.5))] if n in (15,21) else title
            if n==15 and t<.66:s+='▏'
            text(411 if n==29 else 360,y+65,s,round(40+16*a),fg if n==3 else ink,402 if n==29 else 518)
        elif n==5:
            for i in range(0,596,22):
                if i<596*a:d.polygon([(62+i,354),(73+i,340),(84+i,354)],fill=accent)
            box(62,354,596*a,492,accent,True)
            if a>.95:text(360,589,p.get('detail',title),72,fg,510)
        elif n in (6,24):
            q=ease((t-.3)*2)
            if n==24:
                for x in (207,511):
                    d.line((x,380,x,714),fill='#E55235',width=4)
            for i in range(12):
                x=55+i*51
                if n==6:
                    box(x,450,45,180,ink)
                    for y in (462,607):box(x+13,y,19,10,paper)
                else:
                    for j in range(5):
                        h=20+abs(math.sin(i*5+j))*90
                        box(x+10*j,542-h,6,2*h,ink)
            d.rectangle((54+153*a,413,664-153*a,665),outline=accent,width=9)
            for i in range(6):
                box(207+i*51+(i-3)*32*(1-q),694+92*q,46,85*q,accent)
                if n==24 and q>.4:
                    for j in range(4):
                        h=abs(math.sin(i+j))*29
                        box(213+i*51+j*10,823-h,4,2*h,fg)
        elif n==35:
            i=min(len(items)-1,int(t*len(items)))
            x=72+round(655*(1-ease((t*len(items)-i)*4)))
            box(x,362,576,420,paper,True)
            box(x,362,576,105,accent)
            text(x+288,414,items[i],42,fg,512)
            text(x+288,612,p['detail'],48,ink,512)
            for k in range(len(items)):dot(360+45*(k-(len(items)-1)/2),865,10,accent if k==i else ink)
        elif n in (7,14,16,32):
            sel=p.get('selected',0);step=min(len(items)-1,int(t*len(items)*1.6))
            for i,s in enumerate(items):
                q=ease((t-i*.17)*6)
                if not q:continue
                y=353+i*162+round(35*(1-q))
                active=(i==sel and t>.45) if n in (14,32) else (i<=step if n==16 else i==step)
                if n==7 and i:d.line((360,y-48,360,y),fill=ink,width=6)
                box(78,y,564,118,accent if active else paper,True)
                label=('✓ ' if n==16 and active else '')+s
                text(360,y+57,label,42,fg if active else ink,502)
            if n==16 and t>.7:
                box(218,872,284,89,ink);text(360,914,p.get('button','开始'),37,paper,245)
            if n==7 and t>.68:text(360,899,'↓  '+p.get('result','完成'),38)
            if n in (32,35) and t>.58:text(360,899,p['detail'],37)
        elif n==17:
            box(82,414,556,354,paper,True)
            if t<.66:
                for j in range(3):dot(286+74*j,575+20*math.sin(t*25+j),17,accent)
            else:text(360,582,p.get('result','已完成'),54,ink,500)
        elif n==20:
            i=min(len(items)-1,int(t*len(items)))
            x=72+int(680*(1-ease((t*len(items)-i)*3)))
            box(x,453,576,254,accent,True);text(x+288,580,items[i],65,fg,512)
        elif n in (22,23):
            v=p['value']*ease(t*1.35)
            if n==22:
                box(76,636,568,68,ink);box(84,644,552*v/100,52,accent)
            else:
                d.arc((118,421,602,905),180,360,fill=ink,width=28)
                u=math.pi*(1+v/100)
                d.line((360,663,360+207*math.cos(u),663+207*math.sin(u)),fill=accent,width=16);dot(360,663,23,ink)
            text(360,805,f'{v:g}%' if t>=.75 else f'{v:.0f}%',86)
        elif n in (13,26):
            if n==13:
                pic(media['image'],64,325,592,506)
                pic(media['presenter'],435,751,201,251,True)
            else:
                pic(media['image'],38-300*(1-a),350,330,504)
                pic(media['presenter'],386+300*(1-a),350,288,504,True)
        elif n==25:
            tile=Image.new('RGBA',(530,536),paper)
            img=ImageOps.contain(media['image'],(500,500))
            tile.alpha_composite(img,((530-img.width)//2,(536-img.height)//2))
            im.alpha_composite(tile.rotate(-6*a,expand=True),(66,320+round(65*(1-a))))
            dot(365,363,19,accent)
        elif n in (27,28):
            cut=media['cutout']
            if cut.getchannel('A').getextrema()!=(0,255):raise ValueError('需要带透明背景的人物素材')
            if n==27:
                box(95,440,530,480,accent,True)
                obj=ImageOps.contain(cut,(580,690))
                outline=Image.new('RGBA',obj.size,paper)
                outline.putalpha(obj.getchannel('A').filter(ImageFilter.MaxFilter(11)))
                pos=((720-obj.width)//2,921-obj.height+int(120*(1-a)))
                im.alpha_composite(outline,pos);im.alpha_composite(obj,pos)
                box(90,159,540,112,paper,True);text(360,214,title,48,ink,490)
            else:
                d.text((360,349),title,font=self.font(min(166,int(620/max(1,self.font(100).getlength(title))*100))),anchor='mm',fill=accent,stroke_width=4,stroke_fill=ink)
                pic(cut,0,270+105*(1-a),720,1010)
        elif n==30:
            y=839+round(64*(1-a))
            box(58,y,604,160,ink)
            text(360,y+49,title,44,paper,558);text(360,y+111,p['detail'],30,paper,558)
        elif n==31:
            target=ImageOps.fit(media['image'],im.size)
            mask=Image.new('L',im.size)
            m=ImageDraw.Draw(mask)
            for x,y,f in [(126,839,.25),(210,720,.52),(360,530,1)]:
                z=890*f*t*t
                m.ellipse((x-z,y-z,x+z,y+z),fill=255)
            im.paste(target,(0,0),mask)
        elif n==33:
            y=600+round(25*math.sin(10*t))
            for x in (262,458):dot(x,y-94,64,ink)
            dot(360,y,158,ink);dot(360,y,146,accent)
            for x in (307,413):dot(x,y-19,14,fg)
            d.arc((300,y-6,420,y+67),5,175,fill=fg,width=10)
            text(360,865,p.get('detail',''),43)
        elif n==34:
            img=media['image'];w,h=img.size;x,y,rw,rh=p['roi']
            q=ease(min(t,1-t)*3)
            crop=img.crop((int(x*w*q),int(y*h*q),math.ceil(w*(1-(1-x-rw)*q)),math.ceil(h*(1-(1-y-rh)*q))))
            pic(crop,54,313,612,658)
        else:raise ValueError(n)
        return im

def render(cfg,dst):
    n=number(cfg['kind'])
    if dst.exists():raise FileExistsError(dst)
    if n==19:
        if dst.suffix!='.wav':raise ValueError('FX19 使用 WAV')
        return sound(dst)
    scene=Scene(cfg);count=round(cfg['duration']*30)
    if count<2 or dst.suffix!='.mov':raise ValueError('时长或输出格式错误')
    with subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgba','-s','720x1280','-r','30','-i','-','-an','-c:v','prores_ks','-threads','3','-profile:v','4','-pix_fmt','yuva444p10le',str(dst)],stdin=subprocess.PIPE) as proc:
        for i in range(count):proc.stdin.write(scene.draw(i/(count-1)).tobytes())
        proc.stdin.close()
    if proc.returncode:raise RuntimeError(dst)

if __name__=='__main__':
    path,dst=map(Path,sys.argv[1:])
    cfg=read(path)
    if number(cfg['kind'])!=19:
        cfg['font']=str(path.parent/cfg['font'])
        for k in MEDIA.get(number(cfg['kind']),[]):cfg['labels'][k]=str(path.parent/cfg['labels'][k])
    render(cfg,dst)
