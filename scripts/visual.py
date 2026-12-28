"""Sample planned color coverage and changing area in specified regions."""
import subprocess as sp
import json

def validate_bindings(data):
    layers=data['layers']
    for v in data.get('visual_checks',[]):
        if 'layer' in v and v['layer'] not in layers:raise ValueError('视觉检查引用已删除图层')
        if 'absent_layer' in v and v['absent_layer'] in layers:raise ValueError('删除检查引用现存图层')
    for beat in data.get('pacing',{}).get('beats',[]):
        if beat['layer'] not in layers:raise ValueError('节奏检查引用已删除图层')


def coverage(path,t,box,color,tolerance):
    x,y,w,h=box
    if any(type(v)!=int or v<0 for v in box) or not w*h:
        raise ValueError('无效区域')
    raw=sp.check_output(['ffmpeg','-nostdin','-v','error','-ss',str(t),'-i',str(path),
        '-frames:v','1','-vf',f'crop={w}:{h}:{x}:{y}:exact=1','-pix_fmt','rgb24','-f','rawvideo','-'],timeout=30)
    if len(raw)!=w*h*3:raise ValueError('采样帧缺失')
    r,g,b=color
    return sum(abs(a-r)<=tolerance and abs(c-g)<=tolerance and abs(d-b)<=tolerance
        for a,c,d in zip(raw[::3],raw[1::3],raw[2::3]))

def check(path,checks,duration):
    if not checks:raise ValueError('没有视觉检查项')
    stream=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','stream=width,height','-of','json',str(path)],timeout=30))['streams'][0]
    report={}
    for spec in checks:
        label=spec['id']
        if not label or label in report:raise ValueError('检查编号缺失或重复')
        x,y,w,h=spec['box']
        if x+w>stream['width'] or y+h>stream['height']:raise ValueError('采样区域超出画面')
        if not 0<=spec['tolerance']<255 or not all(0<=c<=255 for c in spec['rgb']):
            raise ValueError('无效颜色或容差')
        samples=spec['samples']
        values=[]
        last=-1
        for t,lo,hi in samples:
            if not 0<=t<duration or t<=last or not 0<=lo<=hi:
                raise ValueError('无效采样范围')
            last=t
            n=coverage(path,t,spec['box'],spec['rgb'],spec['tolerance'])
            if not lo<=n<=hi:
                raise ValueError(f'{label} {t}s 色块像素 {n} 超出 {lo}..{hi}')
            values.append(n)
        if not values:raise ValueError('缺少采样点')
        if 'growth' in spec:
            i,j,minimum=spec['growth']
            if not 0<=i<j<len(values) or not minimum>0 or values[j]-values[i]<minimum:
                raise ValueError(f'{label} 动画变化不足 {values}')
        report[label]=values
    return report
