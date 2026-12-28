import unittest
from scripts.review_cuts import audit

class Review(unittest.TestCase):
    def setUp(self):
        self.t=dict(duration=5,segments=[dict(id=71,start=1,end=2,text='AI不收1.5元'),
                                         dict(id=1,start=3,end=4,text='AI不收1.5元')])
        self.r=dict(sources=[dict(id='a',source='a.mov')],decisions=[
            dict(source_id='a',segment=k,category=c,reason='复核',group='费用')
            for k,c in [(1,'保留'),(71,'重复表达')]])
        self.p=dict(clips=[{'source':'a.mov','in':3,'out':4}])
    def check(self):return audit(self.t,self.r,self.p)
    def test_ids(self):
        self.assertEqual(self.check()['needs_semantic_check'],[])
        self.assertEqual(self.check()['rows'][0]['compare_id'],1)
    def test_priority(self):
        self.t['segments'][0]['text']='AR收15元'
        self.assertEqual(len(self.check()['rows'][0]['priority']),3)
        self.assertEqual(self.check()['needs_semantic_check'],[71])
    def test_bad_cut(self):
        self.p['clips'][0].update({'in':1,'out':3.5})
        self.assertEqual(len(self.check()['timeline_errors']),2)
    def test_missing(self):
        self.r['decisions'].pop()
        with self.assertRaises(ValueError):self.check()
