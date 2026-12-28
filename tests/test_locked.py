import json,tempfile,unittest
from pathlib import Path
from scripts.edit_layers import edit_project

class LockTests(unittest.TestCase):
    def test_locked(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'v1.json'
            dst=Path(tmp)/'v2.json'
            data=dict(layers=dict(subs='a.srt',design='a.ass',title='a.mov'),
                      locked=['subs','title'],split=['design'],starts=dict(design=3))
            src.write_text(json.dumps(data))
            for instruction in ('删除图层 #subs','删除标题','删除图层 #design 和 #subs','删除图层 #absent'):
                with self.assertRaises(ValueError):
                    edit_project(src,instruction,dst)
                self.assertFalse(dst.exists())
            edit_project(src,'删除图层 #design',dst)
            self.assertEqual(json.loads(src.read_text()),data)
            self.assertEqual(json.loads(dst.read_text()),dict(layers=dict(subs='a.srt',title='a.mov'),
                             locked=['subs','title'],split=[],starts={}))

    def test_deletion_proof(self):
        from scripts.visual import validate_bindings
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'src.json'
            dst=Path(tmp)/'dst.json'
            check=dict(id='bar',layer='title',rgb=[1,2,3],tolerance=4,
                       samples=[[1,20,300],[2,0,5]],box=[0,0,20,20],absence_max=20)
            project=dict(layers=dict(title='bar.mov'),visual_checks=[check])
            src.write_text(json.dumps(project))
            with self.assertRaises(ValueError):edit_project(src,'删除标题',dst)
            check['absence_max']=5
            src.write_text(json.dumps(project))
            edit_project(src,'删除标题',dst)
            result=json.loads(dst.read_text())
            self.assertEqual(result['visual_checks'][0]['samples'],[[1,0,5]])
            validate_bindings(result)
            result['layers']['title']='bar.mov'
            with self.assertRaises(ValueError):validate_bindings(result)
            project['layers'].clear()
            with self.assertRaises(ValueError):validate_bindings(project)
