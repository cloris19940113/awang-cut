import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from pacing import review

class Pace(unittest.TestCase):
    srt='1\n00:00:01,000 --> 00:00:01,500\n打开剪映'
    limits=dict(min_seconds=.7,units_per_second=9,max_groups=1,max_lead=.5,max_delay=.5)
    beat=dict(id='a',group='demo',start=1,end=2,question='打开哪个工具？',cue=1)
    def test_groups(self):
        b=dict(self.beat,id='b',start=.1,group='other')
        result=review(self.srt,[self.beat,b],3,self.limits)
        self.assertEqual([r['kind'] for r in result['flags']],['reading','timing','competing'])
    def test_one_group(self):
        result=review(self.srt,[self.beat,dict(self.beat,id='b')],3,self.limits)
        self.assertEqual(len(result['flags']),1)
    def test_overlap(self):
        with self.assertRaises(ValueError):review(self.srt+'\n\n'+self.srt,[],3,self.limits)
