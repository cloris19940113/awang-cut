"""Export a pre-cut 30 fps source, SRT and ASS layers into a new Mac test draft."""
import sys,json,re,shutil,subprocess,math
from pathlib import Path
from draft_writer import probe,build,digest,fingerprint

def clock(s):
    h,m,v=s.replace(',','.').split(':')
    return int(h)*3600+int(m)*60+float(v)

def export(project,root,previous=None):
    cache={}
    if previous is not None:
        cache=json.loads((previous/'render-index.json').read_text())['entries']
    entries={}
    reused=[]
    renderer=subprocess.check_output(['ffmpeg','-version'],text=True)

    d=json.loads(project.read_text(encoding='utf8'))
    base=project.parent
    source=(base/d['source']).resolve()
    v=probe(source)['video']
    duration=round(d['duration']*30)/30
    w,h=v['width'],v['height']
    if v['r_frame_rate']!='30/1': raise ValueError('30fps required')
    root.mkdir(parents=True,exist_ok=False)
    (root/'fonts').mkdir()
    font=root/'fonts'/'caption.otf'
    shutil.copyfile(base/d['font'],font)
    font_hash=digest(font)
    plan=dict(schema_version=1,name=root.name,canvas=dict(width=w,height=h),fps=30,
              clips=[dict(source=str(source),out=duration)],captions=[],overlays=[])
    labels=[]
    for key,file in d['layers'].items():
        path=base/file
        if path.suffix.lower()=='.mov':
            info=probe(path)
            video=info['video']
            if not video or (video['width'],video['height'],video['r_frame_rate'])!=(w,h,'30/1'):
                raise ValueError('动画尺寸或帧率不匹配')
            start=float(d.get('starts',{}).get(key,0))
            if not 0<=start<=duration-info['duration']+1e-6:
                raise ValueError('动画时间越界')
            plan['overlays'].append(dict(source=str(path.resolve()),start=start,out=info['duration']))
            if key in d.get('fullscreen',[]):plan['overlays'][-1]['fullscreen']=True
            labels.append(key)
            continue
        text=path.read_text(encoding='utf-8-sig')
        if path.suffix=='.srt':
            for block in re.split(r'\n\s*\n',text.strip()):
                _,span,line=block.split('\n',2)
                start,end=map(clock,span.split(' --> '))
                if start<duration:
                    plan['captions'].append(dict(start=start,end=min(end,duration),text=line))
            continue
        if path.suffix!='.ass': raise ValueError(file)
        header,events=text.split('Dialogue:',1)
        rows=['Dialogue:'+row for row in events.split('Dialogue:')]
        groups=[[row] for row in rows] if key in d.get('split',[]) else [rows]
        for i,group in enumerate(groups):
            tag='fx'+str(len(labels))
            spans=[tuple(map(clock,row.split(',')[1:3])) for row in group]
            a=math.floor(min(x for x,y in spans)*30)/30
            b=min(duration,math.ceil(max(y for x,y in spans)*30)/30)
            (root/(tag+'.ass')).write_text(header+''.join(group),encoding='utf8')
            token=fingerprint([1,renderer,font_hash,w,h,a,b,header,group])
            hit=cache.get(token,{})
            name=hit.get('file','')
            target=root/(tag+'.mov')
            if (re.fullmatch(r'fx[0-9]+[.]mov',name) and
                    (previous/name).is_file() and not (previous/name).is_symlink() and
                    digest(previous/name)==hit.get('sha256')):
                shutil.copyfile(previous/name,target)
                reused.append(f'{key}-{i+1}')
            else:
                filt=f"setpts=N+{round(a*30)},subtitles={tag}.ass:fontsdir=fonts:alpha=1,setpts=N"
                subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-f','lavfi','-i',
                    f'color=black@0:s={w}x{h}:r=30,format=rgba','-vf',filt,'-frames:v',str(round((b-a)*30)),
                    '-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le',tag+'.raw.mov'],cwd=root,check=True)
                subprocess.run(['ffmpeg','-v','error','-n','-ignore_editlist','1','-i',tag+'.raw.mov','-c','copy','-movie_timescale','30000',tag+'.mov'],cwd=root,check=True)
                (root/(tag+'.raw.mov')).unlink()
            entries[token]=dict(file=target.name,sha256=digest(target))
            # Only ignore the edit list on our own zero-based intermediate.
            actual=probe(root/(tag+'.mov'))['video']
            if int(actual['nb_frames'])!=round((b-a)*30):
                raise ValueError('动画帧数不符 '+tag)
            plan['overlays'].append(dict(source=tag+'.mov',start=a,out=b-a))
            labels.append(f'{key}-{i+1}')
    path=root/'plan.json'
    path.write_text(json.dumps(plan,ensure_ascii=False))
    report=build(path,root/'draft',font,side_by_side=bool(d.get('layout') and w>h))
    (root/'render-index.json').write_text(json.dumps(dict(entries=entries,reused=reused,labels=labels),indent=2))
    print('verified',report['structure_verified'],'reused',reused,'total',len(labels))

if __name__=='__main__':
    export(*(Path(p).resolve() for p in sys.argv[1:]))
