import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from layout import regions

class Layout(unittest.TestCase):
    def test_safe(self):
        for w,h in ((720,1280),(1280,720),(1080,1080),(720,1520),(854,480)):
            a,b=regions(w,h)
            for x,y,bw,bh in (a,b):
                self.assertTrue(0<x<x+bw<=w and 0<y<y+bh<=h)
            self.assertTrue(a[0]+a[2]<=b[0] or a[1]+a[3]<=b[1])
            self.assertLess(b[1]+b[3],h*.77)
    def test_invalid(self):
        with self.assertRaises(ValueError):regions(361,640)
