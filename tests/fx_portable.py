import sys,subprocess as sp,json,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from fx import *
def main(font,folder):
    folder.mkdir()
    panel=Image.new('RGBA',(620,510),'#1B2846')
    d=ImageDraw.Draw(panel)
    for i in range(5):
        d.rounded_rectangle((46,44+i*95,554-54*(i%3),91+i*95),16,fill=['#84E1BA','#FFCC56','#769FFF'][i%3])
    panel.save(folder/'panel.png')
    person=Image.new('RGBA',(360,640))
    d=ImageDraw.Draw(person)
    d.ellipse((72,55,288,271),fill='#EDB894')
    d.rounded_rectangle((30,282,330,619),91,fill='#466ABD')
    for x in (144,216):d.ellipse((x,145,x+12,160),fill='#122944')
    person.save(folder/'person.png')
    params={3:['重点来了'],5:['第二章',dict(detail='自动剪辑')],6:['提取精彩片段'],7:['分步执行',dict(items=['分析','编排','检查'],result='交付')],13:['资料讲解'],14:['选择处理方式',dict(items=['手动','自动'],selected=1)],15:['生成三种方案'],16:['核对设置',dict(items=['字幕','动效','音量'])],17:['正在处理'],19:['提示音'],20:['工具接力',dict(items=['工具 A','工具 B'])],21:['哪里出了问题？'],22:['完成进度',dict(value=72)],23:['使用率',dict(value=65)],24:['选取音频片段'],25:['参考资料'],26:['图文对照'],27:['人物出框'],28:['突破'],29:['终于成功了'],30:['独立图层',dict(detail='Editable layers')],31:['转场'],32:['明确分工',dict(items=['分析工具','执行工具'],detail='分析问题',selected=0)],33:['想到了！',dict(detail='换个角度')],34:['局部放大',dict(roi=[.1,.2,.55,.4])],35:['来源对照',dict(items=['公告一','公告二'],detail='示例资料')]}
    assert set(CAT)=={f'FX{n:02}' for n in params}
    sheet=Image.new('RGB',(800,1425),'#60718A')
    examples=[];results=[];j=0
    for n,row in params.items():
        key=f'FX{n:02}'
        p=dict(text=row[0],**(row[1] if len(row)>1 else {}))
        for k in MEDIA.get(n,[]):p[k]='panel.png' if k=='image' else 'person.png'
        if n==19:p={}
        examples.append(dict(kind=key,labels=p.copy()))
        cfg=dict(kind=key,labels=p,font=str(font),duration=.8,style='blue-tech-v1')
        for k in MEDIA.get(n,[]):p[k]=str(folder/p[k])
        target=folder/(key+('.wav' if n==19 else '.mov'))
        render(cfg,target)
        if n==19:
            with wave.open(str(target)) as f:assert f.getnframes()==8640 and any(f.readframes(8640))
        else:
            info=probe(target)['video']
            assert info['codec_name']=='prores' and int(info['nb_frames'])==24
            buf=sp.check_output(['ffmpeg','-v','error','-i',str(target),'-vf','scale=160:284','-f','rawvideo','-pix_fmt','rgba','-'])
            size=160*284*4
            assert len(buf)==24*size and buf[:size]!=buf[18*size:19*size],key
            thumb=Image.frombytes('RGBA',(160,284),buf[18*size:19*size])
            lo,hi=thumb.getchannel('A').getextrema()
            assert hi>200 and (lo>245 if n in FULL else lo<10),(key,lo,hi)
            x,y=(j%5)*160,(j//5)*285
            sheet.paste(thumb,(x,y),thumb)
            ImageDraw.Draw(sheet).text((x+6,y+4),key,font=ImageFont.truetype(str(font),14),fill='white',stroke_width=2,stroke_fill='#152841')
            j+=1
            for style in STYLES:
                scene=Scene(dict(cfg,style=style))
                for t in (.1,.6,.95):scene.draw(t)
        results.append(key)
        print(key,flush=True)
    sheet.save(folder/'gallery.jpg',quality=94)
    (folder/'examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2))
    (folder/'passed.json').write_text(json.dumps(results))
if __name__=='__main__':main(*[Path(s).resolve() for s in sys.argv[1:]])
