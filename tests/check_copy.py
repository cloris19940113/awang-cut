"""Check a copied draft against its original without opening the editor."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from copy_draft import duplicate,read,verify
src,dst=[Path(p).resolve() for p in sys.argv[1:]]
a,b=[read(p/'draft_info.json') for p in (src,dst)]
meta=read(dst/'draft_meta_info.json')
assert a['id']!=b['id']==meta['draft_id']
assert b['path']==meta['draft_fold_path']==str(dst)
assert str(src) not in json.dumps(b,ensure_ascii=False)
assert verify(src)['main_track_fingerprint']==verify(dst)['main_track_fingerprint']
for item in b['materials']['texts']:
    for style in json.loads(item['content'])['styles']:
        assert Path(style['font']['path'])==dst/'caption.otf'
for unsafe in (dst,src,src/'nested'):
    try:duplicate(src,unsafe)
    except ValueError:pass
    else:raise AssertionError('unsafe destination')
print('PASS independent ID, paths, fonts, timeline, overwrite and nesting guards')
