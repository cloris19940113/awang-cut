"""Sample 21 theme/scene combinations using local fonts only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from bridge63 import *
from PIL import Image
from scene_rules import validate
cfg=json.loads(Path(sys.argv[1]).read_text())
sheet=Image.new('RGB',(7*130,3*231),'#77828F')
for j,style in enumerate(styles):
    for i,s in enumerate(read('example-scenes')):
        images=list(frames(s['kind'],.4,cfg['font'],cfg['latin'],style,**s['labels']))
        assert images[2].tobytes()!=images[10].tobytes()
        im=images[10].resize((130,231))
        sheet.paste(im,(i*130,j*231),im)
sheet.save(sys.argv[2])
