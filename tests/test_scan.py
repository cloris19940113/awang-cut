import copy,unittest
from scripts.term_scan import scan

class Scan(unittest.TestCase):
    def setUp(self):
        self.data=dict(source_sha256='sample',segments=[dict(id=23,start=1,end=5,text='试用Acmee和甲乙',words=[
            dict(text='试用',start=1,end=2),dict(text='Ac',start=2,end=2.4),
            dict(text='mee',start=2.4,end=3),dict(text='和甲乙',start=3,end=5)])])
    def test_raw(self):
        original=copy.deepcopy(self.data)
        hit,=scan(self.data,{})['findings']
        self.assertEqual((hit['term'],hit['start'],hit['end'],hit['candidates']),('Acmee',2,3,[]))
        self.assertEqual(original,self.data)
    def test_ambiguous(self):
        a,b=scan(self.data,{'Acme':[],'甲一':['甲乙'],'甲二':['甲乙']})['findings']
        self.assertEqual(a['candidates'],['Acme'])
        self.assertEqual(len(b['candidates']),2)
    def test_known(self):
        self.assertFalse(scan(self.data,{'ACMEE':[],'Ac':['Ac']})['findings'])
    def test_fallback(self):
        del self.data['segments'][0]['words']
        self.assertEqual(scan(self.data,{})['findings'][0]['precision'],'segment')
