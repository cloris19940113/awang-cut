from PIL import Image,ImageDraw,ImageFont
import math,sys,json,subprocess as sp
from pathlib import Path
from functools import lru_cache
from math import sin,cos,pi
W,H=720,1280
ink='#111B32';paper='#FFF5DE';mint='#62E8BF';sun='#FFCE52';red='#FF6240';blue='#324DD1';white='#FFFFFF'
scenes=[('week',1.9,4.74,False),('why',6.9,9.91,False),('audit',10.3,15.74,True),('direct',17.1,21.76,True),('one',23.3,27,False),('team',29.18,35.16,True),('token',39.1,43.78,False)]
@lru_cache(None)
def fn(sz,en):return ImageFont.truetype(latin if en else font,sz)
def text(x,y,s,sz,c=ink,anchor='mm',en=False,stroke=0,limit=630):
 f=fn(round(sz),en)
 if f.getlength(s)>limit:f=fn(int(sz*limit/f.getlength(s)),en)
 D.text((round(x),round(y)),s,font=f,fill=c,anchor=anchor,stroke_width=stroke,stroke_fill=ink)
def box(x,y,w,h,c,r=0):D.rounded_rectangle((x,y,x+w,y+h),r,fill=c)
def dot(x,y,r,c):D.ellipse((x-r,y-r,x+r,y+r),fill=c)
def line(points,c,w=4):D.line(points,fill=c,width=w,joint='curve')
def ease(x):return 1-(1-max(0,min(1,x)))**3
def star(x,y,r,c,angle=0,n=8):
 D.polygon([(x+cos(angle+i*pi/n)*r*(.46 if i%2 else 1),y+sin(angle+i*pi/n)*r*(.46 if i%2 else 1)) for i in range(2*n)],fill=c)
def tag(x,y,s,c=ink,fg=paper,sz=26):
 w=fn(sz,False).getlength(s)+48
 box(x-w/2,y-27,w,54,c,27);text(x,y-2,s,sz,fg)
def circle(x,y,r,c,w=4):D.ellipse((x-r,y-r,x+r,y+r),outline=c,width=w)
def brand(label,fg):
 text(54,109,'AWANG   /   AI',21,fg,'lm',True)
 text(665,107,label,23,fg,'rm')
 line([(54,147),(666,147)],fg,2)
def draw(k,t,d,style=None, title="系统验收单",result="有误",decision="PASS",**copy):
 global D
 bg={'audit':paper,'direct':ink,'team':'#103B37'}.get(k)
 if style:

  pal=style['palette']
  if k=='audit':bg=pal.get('background',pal['paper'])
  elif bg:bg=pal['ink']
 sun=pal['accent'] if style else '#FFCE52'
 mint=pal.get('accent_tint',pal['paper']) if style else '#62E8BF'
 radius=style['containers'].get('document',{}).get('radius_px',0) if style else 30
 if style and k in ('team','one','week','why','token') and sun=='#1765E8':sun='#ABC9F9'
 im=Image.new('RGBA',(W,H),bg or (0,0,0,0));D=ImageDraw.Draw(im)
 p=ease(t/.24);rise=round(38*(1-p))
 def soft(x,y,s,z,c=white,en=False):
  from PIL import ImageFilter
  f=fn(round(z),en)
  a=Image.new('L',(680,160))
  ImageDraw.Draw(a).text((340,82),s,font=f,anchor='mm',fill=200,stroke_width=3)
  im.paste(ink,(round(x)-340,round(y)-76,round(x)+340,round(y)+84),a.filter(ImageFilter.GaussianBlur(8)))
  text(x,y,s,z,c,en=en)
 if k=='week':
  soft(216,170+rise,copy.get('prefix','卡了'),55)
  count=copy.get("days",14)
  for i in range(count if t<1.52 else 0):
   x=312+i%7*33;y=139+i//7*34
   box(x,y,26,26,sun if t>1.54*i/count else paper,6)
  if t>1.52:soft(422,165,copy.get('time','两周'),81+12*sin(14*(t-1.52))*math.exp(-4*(t-1.52)),sun)
 elif k=='why':
  soft(332,162,copy.get('percent','100%'),94,sun,True)
  if t>.58:soft(529,146+6*cos(6*t),'?',93,paper,True)
 elif k=='audit':
  fg=pal['ink'] if style else ink
  brand('验收流程  /  示意',fg)
  text(360,287,title,74,fg,limit=580)
  if style:
   doc=style['containers'].get('document')
   if doc:
    if 'shadow' in doc:
     from PIL import ImageFilter
     shadow=doc['shadow'];layer=Image.new('RGBA',im.size)
     y=shadow['offset_y_px']
     ImageDraw.Draw(layer).rectangle((77,406+y,643,882+y),fill=tuple(shadow['rgba']))
     im.alpha_composite(layer.filter(ImageFilter.GaussianBlur(shadow['gaussian_blur_px'])))
    D.rounded_rectangle((77,406,643,882),doc['radius_px'],doc['fill'],doc['border_color'],doc['border_width_px'])
   else:
    box(88,418,566,476,fg)
    D.rectangle((77,406,643,882),white,fg,5)
    for i in range(12):dot(103+i*46,882,12,fg)
   box(77,356,566,12,pal['accent'])
  else:
   box(77,406,566,476,white,24)
   for i in range(12):dot(103+i*46,882,12,paper)
  text(125,486,'检查结果',34,fg,'lm')
  for i in range(20):box(125+i*24,573,13,3,fg)
  if t<2.5:
   for i in range(3):dot(489+38*i,486+9*sin(8*t-i),9,blue)
  else:
   text(518,485,result,46,'#BF331D',limit=180)
   line([(456,518),(456+123*ease((t-2.5)/.27),518)],red,6)
  text(125,669,'最终判定',34,fg,'lm')
  if t>3.84:
   a=Image.new('RGBA',(330,166));b=ImageDraw.Draw(a)
   b.rounded_rectangle((12,12,316,151),radius=15,outline='#08795B',width=10)
   b.text((165,77),decision,font=fn(min(83,int(275*83/max(1,fn(83,decision.isascii()).getlength(decision)))),decision.isascii()),anchor='mm',fill='#08795B')
   z=1+.46*(1-ease((t-3.84)/.21))
   a=a.resize((int(330*z),int(166*z))).rotate(12,expand=True,resample=Image.Resampling.BICUBIC)
   im.alpha_composite(a,(451-a.width//2,721-a.height//2))
 elif k=='direct':
  brand('剪辑指令  /  示意',white)
  text(360,263,copy.get('heading','一步步讲清楚'),66,paper)
  for i,(s,c) in enumerate(zip(copy.get('tracks',['内容','字幕','动效']),[mint,sun,'#94A7FF'])):
   q=ease((t-i*.66)/.53)
   if not q:continue
   y=434+135*i;text(116,y,s,34,white)
   for j in range(3):
    w=[125,174,98][j];x=202+sum([125,174,98][:j])+j*9
    box(x,y-43,max(1,w*q),86,c,11)
  x=202+410*ease(t/4)
  line([(x,355),(x,794)],white,4)
  D.polygon([(x-14,354),(x+14,354),(x,374)],fill=white)
  if t>3:text(360,884,copy.get('outcome','剪得很好'),52,mint)
 elif k=='one':
  if t<1.66:
   for i,s in enumerate(copy.get('parts',['规则','规则','规则'])):
    x=360+(i-1)*181*(1-ease((t-.65)/.92))
    box(x-82,114,164,92,[paper,sun,mint][i],18);text(x,157,s,39)
  else:soft(360,159,copy.get('summary','一句话调用'),69,sun if style else paper)
 elif k=='team':
  brand('我的工作流',paper)
  for i,row in enumerate(copy.get('tools',[('GPT','6.3','分析问题',mint),('Codex','6.2','调整工程结构',sun)])):
   title,ver,desc=row[:3];c=[mint,sun][i]
   q=ease((t-2.25*i)/.4)
   if not q:continue
   y=243+367*i+round(68*(1-q))
   box(78,y,564,269,c,radius)
   text(120,y+79,title,69,ink,'lm',title.isascii(),limit=305)
   tag(545,y+79,ver,ink,c,33)
   text(121,y+187,desc,48,ink,'lm',limit=468)
  if t>1.73:
   y=520+73*ease((t-1.73)/.45)
   line([(360,516),(360,y)],white,6);line([(340,y-19),(360,y),(380,y-19)],white,6)
 elif k=='token':
  if style:mint=sun
  soft(253,164+rise,copy.get('resource','Token'),56,paper,copy.get('resource','Token').isascii())
  D.rounded_rectangle((391,132,538,198),radius=13,outline=paper,width=6)
  box(542,152,9,26,paper,4)
  q=max(.09,1-t*1.28) if t<3 or not copy.get("recovery",True) else .09+.72*ease((t-3)/1.5)
  box(403,144,123*q,42,red if q<.23 else mint,5)
  if t>3.1 and copy.get("recovery",True):soft(360,242,copy.get('recovery','快 快 恢 复'),39,paper)
 if not bg:
  im.putalpha(im.getchannel('A').point(lambda a:int(a*min(p,ease((d-t)/.2)))))
 return im
