"""Resumable local preview and optional draft from a layered cut."""
import argparse,json,subprocess as sp,sys,time,uuid
from pathlib import Path
from visual import check,validate_bindings
from draft_writer import digest,probe,verify

HERE=Path(__file__).resolve().parent

def command(name,*args):
    sp.run([sys.executable,'-B',str(HERE/(name+'.py')),*map(str,args)],check=True)

def snapshot(project):
    data=json.loads(project.read_text(encoding='utf8'))
    paths=[data['source'],*data['layers'].values()]
    if data.get('font'):paths.append(data['font'])
    return dict(project=digest(project),base=str(project.parent),
                assets={name:digest(project.parent/name) for name in paths},
                scripts={p.name:digest(p) for p in HERE.glob('*.py')})

def save(root,state):
    temp=root/(uuid.uuid4().hex+'.tmp')
    with temp.open('x',encoding='utf8') as stream:
        json.dump(state,stream,ensure_ascii=False,indent=2)
    temp.replace(root/'run.json')

def validate_preview(path,src,seconds):
    meta=probe(path)
    if not meta['video'] or abs(meta['duration']-seconds)>.06:
        raise ValueError('预览时长或视频流异常')
    def audio(p):
        return sp.check_output(['ffmpeg','-v','error','-i',str(p),'-t',str(seconds),
                                '-map','0:a','-c','copy','-f','md5','-'])
    if probe(src)['audio'] and (not meta['audio'] or audio(src)!=audio(path)):
        raise ValueError('预览音频不一致')

def run(project,root,draft=False,previous=None):
    project=project.resolve(strict=True)
    root=root.resolve()
    data=json.loads(project.read_text(encoding='utf8'))
    frozen=snapshot(project)
    if root.exists():
        state=json.loads((root/'run.json').read_text(encoding='utf8'))
        if state['inputs']!=frozen:raise ValueError('输入或脚本变化，请用新的输出目录')
    else:
        root.mkdir()
        state=dict(inputs=frozen,attempts=[],manual_review='pending',editor_reopen='pending')
        save(root,state)
    attempt=dict(stage='doctor',draft=draft)
    state['attempts'].append(attempt)
    state['status']='running'
    save(root,state)
    start=time.monotonic()
    try:
        command('doctor')
        attempt['stage']='bindings'
        validate_bindings(data)
        if 'pacing' in data:
            import pacing
            attempt['stage']='pacing'
            state['pacing']=pacing.inspect(project)
            if state['pacing']['flags']:print('待审阅节奏提示',len(state['pacing']['flags']))
        attempt['stage']='preview'
        if 'preview' in state:
            path=root/state['preview']
            if digest(path)!=state['preview_hash']:raise ValueError('预览文件被修改')
            print('reuse',path,flush=True)
        else:
            path=root/f"preview-{len(state['attempts'])}.mp4"
            command('layers',project,path)
        validate_preview(path,project.parent/data['source'],data['duration'])
        if 'visual_checks' in data:
            attempt['stage']='visual'
            state['visual_samples']=check(path,data['visual_checks'],data['duration'])
        state.update(preview=path.name,preview_hash=digest(path))
        save(root,state)
        if draft:
            attempt['stage']='draft'
            if 'export' in state:
                folder=root/state['export']
            else:
                folder=root/f"export-{len(state['attempts'])}"
                command('export',project,folder,*([previous] if previous else []))
            attempt['stage']='audit'
            verify(folder/'draft')
            command('audit_draft',folder/'draft')
            if 'pacing' in data:pacing.compare_tracks(data['pacing']['beats'],folder)
            state['export']=folder.name
        if snapshot(project)!=frozen:raise ValueError('执行中输入发生变化')
        state['status']='technical_pass' if draft else 'preview_pass'
        attempt['stage']='verified'
    except BaseException as e:
        state['status']='blocked'
        attempt['error']=str(e)
        raise
    finally:
        attempt['seconds']=round(time.monotonic()-start,2)
        save(root,state)
    print(state['status'],'pending visual review',root/'run.json')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('project',type=Path)
    parser.add_argument('root',type=Path)
    parser.add_argument('--draft',action='store_true')
    parser.add_argument('--previous',type=Path)
    args=parser.parse_args()
    run(**vars(args))
