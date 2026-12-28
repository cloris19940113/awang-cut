import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from preflight63 import check
from scene_rules import validate
from bridge63 import read,styles,routes,effects
class Library(unittest.TestCase):
    def setUp(self):
        self.cfg={'scenes':read('example-scenes')}
        self.sub=[dict(start=0,end=44,text='100%')]
    def test_all(self):
        for style in styles:
            validate(dict(self.cfg,style=style),self.sub,44)
        for key,*refs in routes.values():
            for ref in refs:self.assertEqual(effects[ref]['runtime_status'],'available')
    def test_no_invented_number(self):
        self.sub[0]['text']='85%'
        with self.assertRaises(ValueError):validate(self.cfg,self.sub,44)
    def test_overlap(self):
        self.cfg['scenes'][1]['start']=3
        with self.assertRaises(ValueError):validate(self.cfg,self.sub,44)
    def test_missing_copy(self):
        self.cfg['scenes'][0]['labels']={}
        with self.assertRaises(ValueError):validate(self.cfg,self.sub,44)
    def test_bad_cut(self):
        plan=dict(captions=self.sub,clips=[{'in':0,'out':44,'speed':1.2}])
        raw=dict(segments=[dict(start=1,end=4,id=0,text='最近我，最近我')])
        self.assertEqual(len(check(plan,raw)),3)
