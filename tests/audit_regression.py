import copy,sys,subprocess
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_draft import audit,load
from doctor import supports
root=Path(sys.argv[1])
plan=load(root,'plan.lock.json')
draft=load(root,'draft_info.json')
print('baseline',audit(plan,draft))
for fault in ['missing','swap','speed','length','overlap']:
    d=copy.deepcopy(draft)
    t={x['name']:x['segments'] for x in d['tracks']}
    m=t['main_track'][0]
    if fault=='missing':m['material_id']='missing'
    if fault=='swap':t['overlays_0'][0]['material_id']=t['overlays_2'][0]['material_id']
    if fault=='speed':m['speed']=2
    if fault=='length':d['duration']=1
    if fault=='overlap':
        a,b=[x['target_timerange'] for x in t['captions'][:2]]
        a['duration']+=33333
        b['start']-=33333
        b['duration']+=33333
    try:audit(plan,d)
    except ValueError as e: print(fault,e)
    else:raise AssertionError(fault)
with patch('doctor.subprocess.run',return_value=subprocess.CompletedProcess([],0,' ... ass V->V Render subtitles')):
    if supports('ffmpeg','-filters','subtitles'):raise AssertionError('false positive')
print('PASS 6')
