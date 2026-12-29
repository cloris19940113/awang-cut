"""Bind observations to actual output frames and reject stale or incomplete reviews."""
from pathlib import Path
import sys,subprocess
from draft_writer import read,write,digest
from information import review_information

def validate_observation(receipt,evidence,scene,intervals,playback):
    if evidence.get('video')!=receipt['video']:raise ValueError('成片已改变')
    if evidence.get('frame')!=receipt['frames'][scene]:raise ValueError('画面证据不匹配')
    if playback and not evidence.get('played'):raise ValueError('尚未检查正常播放')
    if not intervals:raise ValueError('对象不可见')

def capture(out,speed):
    data=read(out/'decisions.json')
    video=out/'delivery.mp4'
    folder=out/'review';folder.mkdir()
    frames={}
    for row in data['decisions']:
        target=folder/(row['id']+'.jpg')
        t=(row['start']+.78*(row['end']-row['start']))/speed
        subprocess.run(['ffmpeg','-v','error','-n','-ss',str(t),'-i',str(video),'-frames:v','1','-vf','scale=360:640',str(target)],check=True)
        frames[row['id']]=digest(target)
    receipt=dict(ai_information=data['ai_information'],video=digest(video),frames=frames,
                 render_mode='normal',delivery_contract=True,plan=digest(out/'decisions.json'))
    write(folder/'receipt.json',receipt)
    checks=[dict(key=c['key'],states=[c['scene']+'/frame'],observed_role='',observed_relationship='',
                 evidence=dict(frame=frames[c['scene']],video=receipt['video'],played=False),
                 form_serves_task=None,normal_speed_readable=None,relationship_clear=None)
            for c in receipt['ai_information']['choices']]
    write(folder/'observations.json',dict(information_checks=checks))

def assess(out):
    folder=out/'review'
    receipt=read(folder/'receipt.json')
    if receipt['video']!=digest(out/'delivery.mp4') or receipt['plan']!=digest(out/'decisions.json'):raise ValueError('审阅已失效')
    if receipt['ai_information']!=read(out/'decisions.json')['ai_information']:raise ValueError('信息清单变化')
    for key,h in receipt['frames'].items():
        if digest(folder/(key+'.jpg'))!=h:raise ValueError('抽帧已改变')
    return review_information(receipt,read(folder/'observations.json'),{k+'/frame' for k in receipt['frames']})
if __name__=='__main__':
    errors=assess(Path(sys.argv[1]))
    print(errors or '逐对象审阅已通过')
    sys.exit(bool(errors))
