"""Check the 22s fixture using decoded alpha, and independent media references."""
import json,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from draft_writer import verify
root=Path(sys.argv[1])
verify(root)
d=json.loads((root/'draft_info.json').read_text())
tracks={t['name']:t['segments'] for t in d['tracks']}
assert len(tracks['captions'])==19 and len(tracks)==6
videos={v['id']:v['path'] for v in d['materials']['videos']}
paths=set()
for i in range(4):
    s,=tracks['overlays_'+str(i)]
    path=videos[s['material_id']]
    paths.add(path)
    assert abs(s['target_timerange']['start']/1e6-[.3,7.3,9.1,11][i])<.034
    alpha=subprocess.check_output(['ffmpeg','-v','error','-ss','1','-i',path,'-vf','alphaextract,scale=72:152','-frames:v','1','-pix_fmt','gray','-f','rawvideo','-'])
    assert len(alpha)==72*152 and max(alpha[30*72:])<10
    cols=[max(alpha[y*72+x] for y in range(30) for x in range(j*24,(j+1)*24))>128 for j in range(3)]
    assert cols==([True]*3 if i==0 else [j==i-1 for j in range(3)]),cols
assert len(paths)==4
print('PASS: separate title, three cards, 19 subtitles')
