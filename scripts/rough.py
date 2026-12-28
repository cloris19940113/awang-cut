"""Compile single-camera decisions into a 30fps preview and retimed SRT."""
from pathlib import Path
import json,math,sys,subprocess as sp
from draft_writer import digest,probe
from review_cuts import audit

def candidate(t,r):
    speed=r.get('speed',1)
    volume=r.get('volume',1)
    gap=r.get('gap_threshold',.42)
    breath=r.get('breath_side',.1)
    if not (.5<=speed<=2 and 0<=volume<math.inf and 0<=gap<math.inf and 0<=breath<math.inf):
        raise ValueError('无效速度、增益或停顿')
    if r.get('preserve_pauses'):raise ValueError('指定保留的停顿需要单独确认')

    source=r['sources'][0]['source']
    kept={d['segment'] for d in r['decisions'] if d['category']=='保留'}
    rows=sorted(t['segments'],key=lambda s:s['start'])
    clips=[]
    for i,s in enumerate(rows):
        if s['id'] not in kept:continue
        prev=rows[i-1]['end'] if i else 0
        nxt=rows[i+1]['start'] if i+1<len(rows) else t['duration']
        start=max((prev+s['start'])/2 if i else 0,s['start']-breath)
        end=min((nxt+s['end'])/2 if i+1<len(rows) else nxt,s['end']+breath)
        if i and rows[i-1]['id'] in kept and s['start']-prev<=gap:
            clips[-1]['out']=end
        else:
            clips.append({'source':source,'in':start,'out':end,'speed':speed,'volume':volume})
    plan={'clips':clips}
    report=audit(t,r,plan)
    if report['timeline_errors']:raise ValueError(report['timeline_errors'])
    pending=set(report['needs_semantic_check'])
    for d in r['decisions']:
        if d['segment'] in pending and d.get('semantic_checked') is True and d.get('evidence','').strip():
            pending.remove(d['segment'])

    captions=[]
    offset=0
    for c in clips:
        # Match the draft writer's microsecond source boundaries before frame rounding.
        frames=round((round(c['out'],6)-round(c['in'],6))/speed*30)
        if frames<1:raise ValueError('片段短于一帧')
        c['frames']=frames
        for s in rows:
            if s['id'] in kept and c['in']<=s['start'] and s['end']<=c['out']:
                captions.append(dict(id=s['id'],text=s['text'],start=offset+(s['start']-c['in'])/speed,end=offset+min(frames/30,(s['end']-c['in'])/speed)))
        offset+=frames/30
    if len(captions)!=len(kept):raise ValueError('字幕丢失')
    if any(round(s['end']*1000)<=round(s['start']*1000) for s in captions):
        raise ValueError('变速后字幕时长不足')
    return dict(clips=clips,captions=captions,duration=offset,pending=sorted(pending))

def compile_plan(t,r):
    plan=candidate(t,r)
    if plan['pending']:raise ValueError('需复核非等价删除 '+str(plan['pending']))
    return plan

def stamp(sec):
    seconds,ms=divmod(round(sec*1000),1000)
    return f'{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02},{ms:03}'

def render(t,r,folder):
    plan=compile_plan(t,r)
    src=Path(plan['clips'][0]['source']).resolve(strict=True)
    if digest(src)!=t['source_sha256']:raise ValueError('原片与转写不匹配')
    info=probe(src)
    if not info['video'] or not info['audio'] or abs(info['duration']-t['duration'])>.05:
        raise ValueError('原片音视频或时长异常')
    folder.mkdir()
    (folder/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf8')
    chain=[]
    inputs=[]
    for i,c in enumerate(plan['clips']):
        a,b=c['in'],c['out']
        span=f"start={a:.8f}:end={b:.8f}"
        frames=c['frames']
        rate=c['speed']
        gain=c['volume']
        tempo=f'atempo={rate},' if rate!=1 else ''
        chain.extend([f'[0:v]trim={span},settb=AVTB,setpts=(PTS-STARTPTS)/{rate},fps=30,'
                      f'tpad=stop_mode=clone:stop=2,trim=end_frame={frames},setpts=N/(30*TB)[v{i}]',
                      f'[0:a]atrim={span},asetpts=PTS-STARTPTS,aresample=48000,{tempo}'
                      f'volume={gain},apad,atrim=end_sample={frames*1600},asetpts=N/SR/TB[a{i}]'])
        inputs.append(f'[v{i}][a{i}]')
    chain.append(''.join(inputs)+f'concat=n={len(inputs)}:v=1:a=1[vc][ac]')
    chain.append('[vc]fps=30[v]')
    out=folder/'rough.mp4'
    sp.run(['ffmpeg','-v','error','-nostdin','-n','-i',str(src),'-filter_complex',';'.join(chain),
            '-map','[v]','-map','[ac]','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac',str(out)],check=True)
    durations=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=duration','-of','json',str(out)]))['streams']
    lengths=[float(s['duration']) for s in durations]+[plan['duration']]
    if len(lengths)!=3 or max(lengths)-min(lengths)>1/30+.001:raise ValueError('音视频时长偏差超过一帧')
    lines=[f"{i}\n{stamp(s['start'])} --> {stamp(s['end'])}\n{s['text']}\n" for i,s in enumerate(plan['captions'],1)]
    (folder/'rough.srt').write_text('\n'.join(lines),encoding='utf8')
    return lengths

if __name__=='__main__':
    t,r,out=map(Path,sys.argv[1:])
    print(render(json.loads(t.read_text()),json.loads(r.read_text()),out))
