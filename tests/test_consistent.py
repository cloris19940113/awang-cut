import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from consistent import rough,build,reserve
from action import family

def transcript(*items):
    return dict(duration=len(items)*2,segments=[dict(id=i,text=t,start=i*2,end=i*2+1.9) for i,t in enumerate(items)])

class Stable(unittest.TestCase):
    def test_restart(self):
        p=rough(transcript('首先我们在','首先我们在做测试','基础版每月19元','基础版每月99元','支持导入','不支持导入'),'src')
        self.assertEqual([c['text'] for c in p['captions']],['首先我们在做测试','基础版每月19元','基础版每月99元','支持导入','不支持导入'])
        self.assertAlmostEqual(p['clips'][0]['in'],1.9)  # 100 ms of silence, no discarded speech
    def test_bad_time(self):
        r=transcript('一整句话不能挤在一帧里')
        r['segments'][0]['end']=.04
        with self.assertRaises(ValueError):rough(r,'src')
    def test_empty(self):
        d=build([dict(start=0,end=2,text='今天聊一聊')],[],Path.cwd(),2)
        self.assertEqual(d['budget']['slots'],[])
        self.assertEqual(family('人物'),'人物')
    def test_steps(self):
        caps=[dict(start=i*2,end=i*2+2,text=v) for i,v in enumerate(['先导入原片','然后移除背景','最后导出透明视频'])]
        self.assertEqual(build(caps,[],Path.cwd(),6)['scenes'][0]['kind'],'分类拼图')
    def test_budget(self):
        caps=[dict(start=0,end=10,text='我卡了两周'),dict(start=10,end=11.5,text='文件交给团队'),dict(start=11.5,end=13,text='音频交给同事')]
        hint=dict(range=[2,2],items=['文件','团队'])
        wrong=dict(range=[2,2],items=['虚构','团队'])
        other=dict(range=[3,3],items=['音频','同事'])
        trials=[build(caps,h,Path.cwd(),13) for h in ([],[hint],[wrong],[other],[hint,other],[None])]
        self.assertEqual(trials[1]['budget']['used'],['s2'])
        self.assertEqual(trials[2]['budget']['used'],[])
        for trial in trials:
            self.assertEqual(trial['budget']['base'],trials[0]['scenes'])
            self.assertEqual(trial['budget']['slots'],['s2'])
        for speed in (1,1.2):
            tracks=[{n:str(s) for s in t['scenes'] for n in range(round(30*s['start']/speed),round(30*s['end']/speed))} for t in trials]
            for a in tracks:
                for b in tracks:
                    union=a.keys()|b.keys()
                    self.assertLessEqual(sum(a.get(t)!=b.get(t) for t in union)/len(union),.14)
