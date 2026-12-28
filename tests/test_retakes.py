import unittest
from scripts.retakes import propose

def transcript(*phrases):
    return dict(duration=len(phrases)+1,source_sha256='fixture',segments=[
        dict(id=100+i,start=i,end=i+.9,text=text) for i,text in enumerate(phrases)])

class Retakes(unittest.TestCase):
    def test_emphasis(self):
        result=propose(transcript('坚持到底','坚持到底'))
        self.assertEqual(result['preserve'],[100,101])
        self.assertFalse(result['exact'])
    def test_tie(self):
        result=propose(transcript('这是完整的一句话','然后啊','这是完整的一句话'))
        self.assertIsNone(result['exact'][0]['preferred'])
    def test_numbers(self):
        result=propose(transcript('今天总共花了10元','今天总共花了15元'))
        self.assertFalse(result['exact'])
        self.assertIn('数字',result['similar'][0]['differences'])
    def test_context(self):
        result=propose(transcript('进入设置页面','嗯','进入设置页面','点击导出按钮','选择保存位置'))
        self.assertEqual(result['exact'][0]['preferred'],102)
        self.assertTrue(result['review_only'])
