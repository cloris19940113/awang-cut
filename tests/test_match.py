import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from match_screen import choose

class Match(unittest.TestCase):
    def setUp(self):
        self.srt='4\n00:00:01,010 --> 00:00:02,020\n导入剪映'
        self.req=dict(quote='导入剪映',terms=['导入','剪映'],cue_ids=[4])
        self.event={'approved_quote':'导入剪映','description':'点击导入剪映','in':2,'out':4,'privacy_checked':True,'approved':True}
    def pick(self,*events):return choose(self.req,self.srt,events,3,5)
    def test_match(self):
        item=self.pick(self.event)
        self.assertAlmostEqual(item['start'],31/30)
        self.assertAlmostEqual(item['seconds'],29/30)
    def test_bad(self):
        for change in [dict(description='导出剪映'),dict(approved_quote='未导入剪映'),dict(approved=False),dict(privacy_checked=False),
                       {'out':6},{'out':2.1}]:
            with self.assertRaises(ValueError):self.pick(dict(self.event,**change))
        with self.assertRaises(ValueError):self.pick(self.event,self.event)
        self.req['quote']='没有导入剪映'
        with self.assertRaises(ValueError):self.pick(self.event)
