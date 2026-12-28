"""WorkBuddy fixture: verify detection against actual altered preview frames."""
from pathlib import Path
import tempfile,json,sys,subprocess as sp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from visual import check
project,original,missing=map(Path,sys.argv[1:])
checks=json.loads(project.read_text())['visual_checks'][:1]
def reject(name,path):
    try:check(path,checks,4)
    except ValueError as e:
        if 'title-progress' not in str(e):raise
        print('caught',name,e)
    else:raise AssertionError(name)
print('original',check(original,checks,4))
reject('missing',missing)
with tempfile.TemporaryDirectory() as tmp:
    for name,filt in [('frozen','trim=start_frame=45:end_frame=46,loop=loop=119:size=1:start=0,setpts=N/(30*TB)'),
                      ('late','tpad=start_duration=1:start_mode=clone')]:
        out=Path(tmp)/(name+'.mp4')
        sp.run(['ffmpeg','-v','error','-i',str(original),'-vf',filt,'-an','-t','4','-preset','ultrafast',str(out)],check=True)
        count=sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(out)])
        assert int(count)==120
        reject(name,out)
