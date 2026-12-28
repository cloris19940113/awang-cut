import sys,runpy,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from bridge63 import *
from PIL import Image
sample=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
os.chdir(sample)
ref=runpy.run_path('art.py')
art.font,art.latin=ref['font'],ref['latin']
sheet=Image.new('RGB',(540,960),'#eeeeee')
for k,a,b,_ in art.scenes:
    for p in [.1,.4,.79,.98]:
        args=k,(b-a)*p,b-a
        assert art.draw(*args).tobytes()==ref['draw'](*args).tobytes(),args
for i,style in enumerate(styles.values()):
    for j,t in enumerate([1,3,5]):
        sheet.paste(art.draw('audit',t,5.44,style).resize((180,320)),(180*i,320*j))
sheet.save(out)
print('28 frames matched')
