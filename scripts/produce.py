"""Build a fresh original-speed master and independent layers from one edit."""
import sys,subprocess as sp,json,re
from pathlib import Path
from draft_writer import digest,read,write,probe,verify
from preflight63 import check
from bridge63 import routes,styles,lib
from rough import stamp
from run_project import command,validate_preview
from fx import number,MEDIA,FULL,sound
from action import KINDS,audit
from finish import SPEED,GAIN_DB

def prepare(job,out):
    cfg=read(job)
    def path(key):return (job.parent/cfg[key]).resolve(strict=True)
    if 'raw' not in cfg:
        if 'plan' in cfg:raise ValueError('已有剪辑计划需要匹配的转写文件')
        target=Path(str(out)+'.transcript.json')
        command('transcribe',path('source'),path('model'),target)
        cfg['raw']=str(target)
    raw=read(path('raw'))
    generated='plan' not in cfg
    if generated:
        from consistent import rough
        if 'scenes' in cfg:raise ValueError('锁定分镜需要对应的已核对时间轴')
        plan=rough(raw,path('source'))
    else:plan=read(path('plan'))
    errors=check(plan,raw)
    if errors:raise ValueError(errors)
    if plan.get('audio') or plan.get('presenter') or plan.get('fps',30)!=30:
        raise ValueError('专用入口只接受单机位原速30fps清单')
    if plan.get('overlays') and not cfg.get('rebuild_overlays'):
        raise ValueError('已有图层，确认从分镜重建后设置 rebuild_overlays')
    clips=plan['clips']
    sources={((job.parent if generated else path('plan').parent)/c['source']).resolve() for c in clips}
    if len(sources)!=1 or digest(next(iter(sources)))!=raw['source_sha256']:
        raise ValueError('原片与转写不匹配')
    src=next(iter(sources))
    if not raw['segments']:raise ValueError('转写为空')
    info=probe(src)
    if info['rotation'] or info['hdr'] or info['vfr_suspected']:
        raise ValueError('需先制作整段恒帧率 SDR 正向工作副本，再转写。保留原片，不裁掉首尾。')
    if info['video']['width']*16!=probe(src)['video']['height']*9:
        raise ValueError('请使用横屏原流程，不自动裁切')
    font=path('font')
    latin=path('latin') if cfg.get('latin') else font
    duration=sum(c['out']-c['in'] for c in clips)
    if plan['captions'][-1]['end']>duration+.001:raise ValueError('字幕越界')
    from scene_rules import validate
    decision=None
    if 'scenes' not in cfg or cfg.get('auto_select'):
        from consistent import build
        if cfg.get('manual_hints') is True:
            from semantic import compile_plan
            decision=compile_plan(plan['captions'],cfg.get('hints'),job.parent)
        else:decision=build(plan['captions'],cfg.get('hints'),job.parent,duration)
        if not decision['scenes']:
            with Path(str(out)+'.review.json').open('x',encoding='utf8') as f:json.dump(decision,f,ensure_ascii=False)
            raise ValueError('基础动效为空，停止自动交付，请核对时轴及证据')
        cfg['scenes']=decision['scenes']
    if cfg['scenes'] or decision is None:validate(cfg,plan['captions'],duration)
    out.mkdir()
    if generated:write(out/'rough-plan.json',plan)
    write(out/'execution.json',dict(version=(Path(__file__).resolve().parents[1]/'VERSION').read_text().strip(),
        source=raw['source_sha256'],raw=digest(path('raw')),job=digest(job),font=digest(font),
        engine={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')},
        cut='automatic' if generated else 'supplied',motion=('bounded' if 'budget' in decision else 'manual') if decision else 'locked'))
    if decision:write(out/"decisions.json",decision)
    write(out/"visual-plan.json",audit(cfg["scenes"]))
    pr=dict(source='base.mp4',font=str(font),layers={'subs':'sub.srt'},starts={},fullscreen=[],locked=['subs'],duration=duration)
    native=dict(schema_version=1,name='original',canvas=dict(width=720,height=1280),fps=30,clips=[],captions=[{k:c[k] for k in ('start','end','text')} for c in plan['captions']],overlays=[])
    srt='\n'.join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}\n" for i,c in enumerate(plan['captions'],1))
    (out/'sub.srt').write_text(srt,encoding='utf8')
    inputs=[];chain=[];links=[]
    for i,c in enumerate(clips):
        a,b=c['in'],c['out']
        if not 0<=a<b<=raw['duration']+.001:raise ValueError('切点越界')
        native['clips'].append({'source':str(src),'in':a,'out':b})
        inputs+=['-ss',str(a),'-t',str(b-a),'-i',str(src)]
        chain.extend([f'[{i}:v]scale=720:1280,fps=30,setpts=PTS-STARTPTS[v{i}]',f'[{i}:a]aresample=48000,asetpts=PTS-STARTPTS[a{i}]'])
        links.append(f'[v{i}][a{i}]')
    chain.append(''.join(links)+f'concat=n={len(clips)}:v=1:a=1[v][a]')
    sp.run(['ffmpeg','-v','error','-n',*inputs,'-filter_complex',';'.join(chain),'-map','[v]','-map','[a]','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac',str(out/'base.mp4')],check=True)
    if cfg.get('sounds'):
        audio=[];filters=[];inputs=[]
        sound(out/'FX19.wav')
        for j,item in enumerate(cfg['sounds'],1):
            t=round(item['start']*30)/30
            if number(item['kind'])!=19 or t<0 or t+.18>duration:raise ValueError('提示音时间错误')
            inputs+=['-i',str(out/'FX19.wav')]
            filters.append(f'[{j}:a]volume=0.35,adelay={round(t*1000)}:all=1[s{j}]')
            audio.append(dict(source='FX19.wav',start=t,out=.18,volume=.35))
        filters.append('[0:a]'+''.join(f'[s{i+1}]' for i in range(len(audio)))+f'amix=inputs={len(audio)+1}:duration=first:normalize=0[mix]')
        sp.run(['ffmpeg','-v','error','-n','-i',str(out/'base.mp4'),*inputs,'-filter_complex',';'.join(filters),'-map','0:v','-map','[mix]','-c:v','copy','-c:a','aac',str(out/'mixed.mp4')],check=True)
        pr['source']='mixed.mp4'
        native['audio']=audio
    for i,s in enumerate(cfg['scenes']):
        kind=s['kind']
        n=-1 if kind in KINDS else None if kind in routes else number(kind)
        key=routes[kind][0] if n is None else f'fx{n:02}'
        a,b=[round(s[k]*30)/30 for k in ('start','end')]
        name=f'{key}{i}'
        settings=dict(kind=kind,duration=b-a,font=str(font),latin=str(latin),style=cfg.get('style'))
        if n is None:settings.update(s['labels'])
        else:
            labels=s['labels'].copy()
            for field in MEDIA.get(n,[]):
                if field=='presenter' and labels[field]=='@main':
                    labels[field]=str(out/'base.mp4')
                    labels['presenter_offset']=a
                else:labels[field]=str((job.parent/labels[field]).resolve(strict=True))
            settings['labels']=labels
        file=name+'.mov'
        write(out/(name+'.json'),settings)
        command('bridge63' if n in (None,-1) else 'fx',out/(name+'.json'),out/file)
        pr['layers'][name]=file
        pr['starts'][name]=a
        entry=dict(source=file,start=a,out=b-a)
        if n==-1 or n in FULL or key in ('audit','direct','team'):
            pr['fullscreen'].append(name)
            entry['fullscreen']=True
        native['overlays'].append(entry)
    write(out/'native.json',native)
    write(out/'project.json',pr)
    command('layers',out/'project.json',out/'master.mp4')
    validate_preview(out/'master.mp4',out/pr['source'],duration)
    return font,duration

if __name__=='__main__':
    job,out=map(lambda s:Path(s).resolve(),sys.argv[1:])
    font,duration=prepare(job,out)
    from verify_layers import inspect
    write(out/'visibility.json',inspect(out))
    command('finish',out/'native.json',out/'master.mp4',font,'delivery')
    verify(out/'delivery')
    command('audit_draft',out/'delivery')
    movie=out/'delivery.mp4'
    meta=probe(movie)
    if abs(meta['duration']-duration/SPEED)>.08 or not meta['audio']:raise ValueError('交付时长或声音异常')
    stat=sp.run(['ffmpeg','-i',str(movie),'-af','volumedetect','-vn','-f','null','-'],capture_output=True,text=True,check=True)
    peak=float(re.search(r'max_volume: ([-.0-9]+) dB',stat.stderr)[1])
    if not -90<peak<0:raise ValueError('峰值异常')
    if (out/'decisions.json').is_file():
        from semantic_review import capture
        capture(out,SPEED)
    write(out/'report.json',dict(speed=SPEED,gain_db=GAIN_DB,peak_db=peak,duration=meta['duration'],sha256=digest(movie),visual_review='pending',editor_reopen='pending'))
