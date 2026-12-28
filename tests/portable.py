"""Run three independent synthetic renders in a standalone copy; no user assets."""
import hashlib,json,os,platform,shutil,subprocess as sp,sys,tempfile,time
from pathlib import Path

def run():
    start=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='awang smoke ') as tmp:
        root=Path(tmp)
        code=root/'独立 工程'
        code.mkdir()
        repo=Path(__file__).resolve().parents[1]
        for file in (repo/'scripts').glob('*.py'):
            shutil.copyfile(file,code/file.name)
        assets=root/'合成 素材'
        assets.mkdir()
        env=os.environ.copy()
        for key in ('PYTHONPATH','PYTHONHOME','VIRTUAL_ENV'):
            env.pop(key,None)
        def call(*args):
            return sp.check_output(args,cwd=root,env=env,stderr=sp.STDOUT)
        def py(name,*args):
            return call(sys.executable,'-E','-s','-S','-B',code/(name+'.py'),*args)
        tools=json.loads(py('doctor'))
        assert tools['ok']
        def movie(filter,path):
            call('ffmpeg','-v','error','-f','lavfi','-i',filter+'=s=320x180:r=30:d=2',
                 '-an','-pix_fmt','yuv420p','-c:v','libx264',path)
        movie('testsrc2',assets/'画面.mp4')
        call('ffmpeg','-v','error','-i',assets/'画面.mp4','-f','lavfi','-i','sine=duration=2',
             '-c:v','copy','-c:a','aac',assets/'口播 测试.mp4')
        call('ffmpeg','-v','error','-f','lavfi','-i','color=red:s=80x40:r=30:d=1',
             '-c:v','libx264',assets/'色块.mp4')
        py('motion',assets/'色块.mp4',assets/'标题.mov','320','180','20','20')
        project=assets/'项目.json'
        data=dict(source='口播 测试.mp4',duration=2,layers=dict(title='标题.mov'),
                  visual_checks=[dict(id='red',box=[30,30,40,20],rgb=[255,0,0],
                                      tolerance=32,samples=[[.5,750,800]])])
        project.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
        hashes=[]
        for i in range(3):
            dest=root/f'导出 {i}'
            py('run_project',project,dest)
            report=json.loads((dest/'run.json').read_text(encoding='utf8'))
            assert report['status']=='preview_pass' and report['visual_samples']['red'][0]>=750
            video=dest/report['preview']
            hashes.append(hashlib.sha256(call('ffmpeg','-v','error','-i',video,'-f','rawvideo','-pix_fmt','rgb24','-')).hexdigest())
        if len(set(hashes))!=1:raise ValueError('三次渲染解码后画面不同')
        return dict(os=platform.system(),python=platform.python_version(),isolated_scripts=True,
                    runs=len(hashes),decoded_sha256=hashes[0],elapsed=round(time.monotonic()-start,2))
if __name__=='__main__':
    try:print(json.dumps(run()))
    except sp.CalledProcessError as e:
        print(e.output.decode('utf8',errors='replace')[-1400:],file=sys.stderr)
        raise
