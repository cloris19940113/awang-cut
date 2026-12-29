import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from action import audit,check_action
class Actions(unittest.TestCase):
    def test_card(self):
        scenes=[dict(kind=k,start=i,end=i+1) for i,k in enumerate(['FX03','FX21','FX07','FX32'])]
        self.assertTrue(audit(scenes)['flags'])
    def test_time(self):
        check_action('行程筛选',dict(hour=12,hours=2),'12 点出发，2 小时后剔除过期项目')
        with self.assertRaises(ValueError):check_action('行程筛选',dict(hour=12,hours=2),'12点出发')
    def test_incomplete(self):
        with self.assertRaises(ValueError):check_action('订阅退款',{},'取消订阅')
