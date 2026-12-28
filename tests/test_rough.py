import tempfile,sys,unittest,subprocess as sp
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from rough import compile_plan,render,digest

class Rough(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.source=self.root/'takes.mp4'
        self.t=dict(duration=3,segments=[dict(id=i,start=i+.1,end=i+.9,text=text)
                    for i,text in enumerate(['开头','示例','示例'])])
        self.r=dict(sources=[dict(id='a',source=str(self.source))],decisions=[
          dict(source_id='a',segment=i,category='重复表达' if i==1 else '保留',group='测试',reason='选末次')
          for i in range(3)])
    def test_negation(self):
        self.t['segments'][1]['text']='不支持示例'
        with self.assertRaisesRegex(ValueError,'需复核'):compile_plan(self.t,self.r)
    def test_render(self):
        args=[]
        for color in ('red','green','blue'):
            args+=['-f','lavfi','-i',f'color={color}:size=160x90:rate=30:duration=1']
        sp.run(['ffmpeg','-v','error',*args,'-f','lavfi','-i','sine=frequency=440:duration=3',
                '-filter_complex','[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]','-map','[v]','-map','3:a',str(self.source)],check=True)
        self.t['source_sha256']='bad'
        out=self.root/'out'
        with self.assertRaisesRegex(ValueError,'不匹配'):render(self.t,self.r,out)
        self.t['source_sha256']=digest(self.source)
        lengths=render(self.t,self.r,out)
        self.assertTrue(all(abs(x-2)<.034 for x in lengths))
        data=sp.check_output(['ffmpeg','-v','error','-i',str(out/'rough.mp4'),'-vf','scale=1:1','-pix_fmt','rgb24','-f','rawvideo','-'])
        self.assertEqual(len(data),180)
        self.assertTrue(all(data[3*i+(0 if i<30 else 2)]>200 for i in range(60)))
        self.assertIn('00:00:01,100 --> 00:00:01,900',(out/'rough.srt').read_text())
        self.r.update(speed=1.25,volume=.6)
        fast=self.root/'fast'
        times=render(self.t,self.r,fast)
        self.assertTrue(all(abs(x-1.6)<.034 for x in times))
        self.assertIn('00:00:00,880 --> 00:00:01,520',(fast/'rough.srt').read_text())

    def test_short_gap(self):
        self.t['segments'][1]['end']=2.02
        self.assertAlmostEqual(compile_plan(self.t,self.r)['clips'][1]['in'],2.06)
