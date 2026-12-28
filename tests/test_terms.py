import unittest
from scripts.correct_terms import correct

class Terms(unittest.TestCase):
    def setUp(self):
        self.raw=dict(source_sha256='a',segments=[dict(id=7,text='剪印',words=[
            dict(text='剪',start=0,end=.3),dict(text='印',start=.3,end=.6)])])
        self.rules=dict(source_sha256='a',changes=[{'id':7,'from':'剪印','to':'剪映'}])
        self.srt='1\n00:00:00,000 --> 00:00:01,000\n导入剪映'
    def test_bounds(self):
        row=correct(self.raw,self.rules,self.srt)['segments'][0]
        self.assertEqual(row['original_words'],self.raw['segments'][0]['words'])
        self.assertEqual(row['words'],[dict(text='剪映',start=0,end=.6,corrected=True)])
        self.assertEqual(self.raw['segments'][0]['text'],'剪印')
    def test_conflict(self):
        for ref in [self.srt+'剪印',self.srt+'剪映',self.srt.replace('00:00:00,000','00:00:00,700')]:
            with self.assertRaises(ValueError):correct(self.raw,self.rules,ref)
    def test_wrong_source(self):
        self.rules['source_sha256']='b'
        with self.assertRaises(ValueError):correct(self.raw,self.rules,self.srt)
