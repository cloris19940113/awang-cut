import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from story import compose

class Story(unittest.TestCase):
    def setUp(self):
        self.rows={1:(0,1.5,'第一步导入'),2:(1.5,3,'第二步导出')}
        self.scene=dict(range=[1,2],items=[dict(cue=1,label='01',text='导入',evidence='导入'),
                                          dict(cue=2,label='02',text='导出',evidence='导出')])
    def render(self):return compose(self.scene,self.rows,720,1280,'74EAD0')
    def test_timing(self):
        body=self.render()[2]
        self.assertEqual(body.count('Dialogue:'),8)
        self.assertEqual(body.count('0:00:01.50,0:00:03.00'),4)
    def test_evidence(self):
        self.scene['items'][1]['evidence']='免费'
        with self.assertRaises(ValueError):self.render()
    def test_order(self):
        self.scene['items'].reverse()
        with self.assertRaises(ValueError):self.render()
    def test_short(self):
        self.rows[2]=(1.5,1.8,'第二步导出')
        with self.assertRaises(ValueError):self.render()
    def test_badge(self):
        self.scene['form']='badge'
        with self.assertRaises(ValueError):self.render()
        self.scene['items'].pop()
        self.assertIn('fscx125',self.render()[2])
