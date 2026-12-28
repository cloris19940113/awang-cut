import json,sys,tempfile,unittest,subprocess as sp
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from screen import prepare
from run_project import validate_preview
from visual import coverage

class Screen(unittest.TestCase):
    def test_timing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def make(dst,filter_,freq):
                sp.run(['ffmpeg','-v','error','-f','lavfi','-i',filter_,
                        '-f','lavfi','-i',f'sine=frequency={freq}:duration=3',
                        '-c:v','libx264','-c:a','aac',str(root/dst)],check=True)
            make('main.mp4','color=black:s=180x320:r=30:d=3',300)
            make('record.mp4',"color=blue:s=320x180:r=25:d=3,drawbox=color=red:t=fill:enable='gte(t,1)'",800)
            layer=root/'demo.mov'
            args=(root/'record.mp4',layer,[180,320],[10,40,160,120])
            with self.assertRaises(ValueError):prepare(*args,2.5,1)
            prepare(*args,1.2,1)
            with self.assertRaises(FileExistsError):prepare(*args,0,1)
            plan=root/'p.json'
            plan.write_text(json.dumps(dict(source='main.mp4',duration=3,layers=dict(demo='demo.mov'),starts=dict(demo=1))))
            out=root/'preview.mp4'
            sp.run([sys.executable,'-B',str(Path(__file__).resolve().parents[1]/'scripts/layers.py'),str(plan),str(out)],check=True)
            validate_preview(out,root/'main.mp4',3)
            def red(t,y):return coverage(out,t,[20,y,80,8],[255,0,0],40)
            self.assertEqual([red(t,65) for t in (.9,1.1,1.9,2.1)],[0,640,640,0])
            self.assertEqual(red(1.5,42),0)
