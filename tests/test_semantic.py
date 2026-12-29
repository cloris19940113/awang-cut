import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import semantic as s
from scene_rules import validate
from information import review_information

def run(*sentences,hints=None):
    caps=[dict(start=i*3,end=i*3+3,text=t) for i,t in enumerate(sentences)]
    d=s.compile_plan(caps,hints)
    if d['scenes']:validate(d,caps,len(caps)*3)
    return d

class SemanticTests(unittest.TestCase):
    def test_coverage(self):
        self.assertEqual([len(s.TYPES),len(s.CAT['forms']),len(s.RULE['TASKS'])],[41,19,25])
        for tid in s.TYPES:
            self.assertIn(s.RULE['type_tasks'][tid],s.RULE['TASKS'])
            self.assertEqual(run('我说一下',hints=[dict(range=[1,1],type=tid)])['decisions'][0]['type'],tid)
    def test_transfer(self):
        for a,b in [('文件','云端'),('任务','同事'),('视频','相册')]:
            self.assertEqual(run('把'+a+'交给'+b)['scenes'][0]['labels']['items'],[a,b])
    def test_cross(self):
        d=run('从清单中筛选，只保留订单','上传完成后，自动通知客户','包含表格、图片和音频','从60秒降到15秒')
        self.assertEqual([c['kind'] for c in d['scenes']],['对象筛选','事件触发','分类拼图','同量对照'])
    def test_roles(self):
        d=run('支持10秒','最多10秒','从40秒降到10秒')
        self.assertEqual([i['type'] for i in d['decisions']],['specification','condition','delta'])
        self.assertEqual(len(d['scenes']),1)
    def test_no_invented_facts(self):
        for t in ['不会自动发送通知','取消订阅但尚未退款','从50元到10秒','可能会从50秒降到20秒','我认为很好','点击菜单','这是实测截图','趋势曲线','代码如下']:
            self.assertFalse(run(t)['scenes'],t)
    def test_missing_evidence(self):
        d=run('点击菜单',hints=[dict(range=[1,1],image='absent.png')])
        self.assertFalse(d['scenes'])
        self.assertTrue(d['decisions'][0]['rejected'])
    def test_ranges(self):
        with self.assertRaises(ValueError):run('今天',hints=[dict(range=[1,2])])
        with self.assertRaises(ValueError):run('请把文件传到云端',hints=[dict(range=[1,1],items=['文件','硬盘'])])
    def test_merge(self):
        self.assertEqual(run('取消订阅，','追回消费款')['scenes'][0]['kind'],'订阅退款')
        self.assertFalse(run('取消订阅，','没有追回消费款')['scenes'])
    def test_repeat(self):
        d=run('把文件传到云端','把订单传到总部','把资料传到后台')
        self.assertLess(len(d['scenes']),3)
    def test_unreviewed(self):
        with self.assertRaises(ValueError):review_information(run('从30秒降到5秒'),{},set())
