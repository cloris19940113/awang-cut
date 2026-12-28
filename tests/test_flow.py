import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_project as flow

class Flow(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.root=self.base/'result'
        self.src=self.base/'src.mp4'
        self.src.write_bytes(b'1')
        self.p=self.base/'cut.json'
        self.p.write_text(json.dumps(dict(source='src.mp4',layers={},duration=2)))
    def state(self):
        return json.loads((self.root/'run.json').read_text())
    def test_failure_then_resume(self):
        calls=[]
        def command(key,*args):
            calls.append(key)
            if key=='layers':args[1].write_bytes(b'ok')
            if key=='export' and calls.count(key)==1:raise RuntimeError('simulated')
        with patch.object(flow,'command',command),patch.object(flow,'validate_preview'),patch.object(flow,'verify'):
            with self.assertRaises(RuntimeError):flow.run(self.p,self.root,True)
            self.assertEqual(self.state()['status'],'blocked')
            flow.run(self.p,self.root,True)
            self.assertEqual(calls.count('layers'),1)
            self.assertEqual(self.state()['editor_reopen'],'pending')
            (self.root/self.state()['preview']).write_bytes(b'bad')
            with self.assertRaises(ValueError):flow.run(self.p,self.root)
            self.assertEqual(self.state()['status'],'blocked')
            self.src.write_bytes(b'2')
            with self.assertRaisesRegex(ValueError,'输入'):flow.run(self.p,self.root)
