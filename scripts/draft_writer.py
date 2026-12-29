# SPDX-License-Identifier: Apache-2.0
# Adapted from awang-editing core.py 8a188b0. Removed installer and doctor,
# packaged a supplied font and adjusted caption color.
"""Experimental local draft writer. No bundled editor or private templates."""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import plistlib
import shutil
import subprocess
import time
import uuid

VERSION = '0.1.0-dev.1'

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def write(path, data):
    path = Path(path)
    if not path.parent.is_dir():path.parent.mkdir(parents=True)
    with path.open('x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')

def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

def run(argv):
    return subprocess.check_output([str(v) for v in argv], text=True, stderr=subprocess.PIPE)

def probe(path):
    path = Path(path).resolve()
    if not path.is_file():
        raise ValueError('缺少素材: '+str(path))
    d = json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',path]))
    streams = d['streams']
    v = next((s for s in streams if s['codec_type']=='video'), None)
    duration = float(d.get('format',{}).get('duration',0))
    if not math.isfinite(duration) or duration<=0:
        raise ValueError('无法探测有效时长: '+str(path))
    return {'duration':duration,'video':v,'audio':any(s['codec_type']=='audio' for s in streams),
            'hdr':bool(v and v.get('color_transfer') in ('smpte2084','arib-std-b67')),
            'rotation':int(next((s.get('rotation',0) for s in (v or {}).get('side_data_list',[]) if 'rotation' in s),0)),
            'vfr_suspected':bool(v and v.get('r_frame_rate')!=v.get('avg_frame_rate'))}

def number(value, name, positive=False):
    if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value) or (value<=0 if positive else value<0):
        raise ValueError(name+' 数值无效')
    return value

def normalize(plan, base):
    if plan.get('schema_version') != 1:
        raise ValueError('schema_version 必须为 1')
    allowed = {'schema_version','name','requirement','mode','canvas','fps','clips','captions','audio','overlays','presenter'}
    if set(plan)-allowed:
        raise ValueError('未知方案字段: '+str(sorted(set(plan)-allowed)))
    if plan.get('mode','explicit') not in ('explicit','vlog_explicit'):
        raise ValueError('仅支持明确剪辑清单；自动语义流程尚未接通')
    name = plan.get('name','')
    if not isinstance(name,str) or not name.strip() or name in ('.','..') or any(c in name for c in '/\\\0'):
        raise ValueError('草稿名无效')
    canvas=plan.get('canvas',{'width':1080,'height':1920})
    for k in ('width','height'):
        if not isinstance(canvas.get(k),int) or isinstance(canvas[k],bool) or not 16<=canvas[k]<=8192:
            raise ValueError('画布尺寸无效')
    if set(canvas)-{'width','height'}: raise ValueError('未知画布字段')
    fps=plan.get('fps',30)
    if fps not in (24,25,30,50,60):
        raise ValueError('fps 仅支持24/25/30/50/60')
    if not plan.get('clips'):
        raise ValueError('clips 不能为空')
    result={'schema_version':1,'name':name,'requirement':plan.get('requirement',''),'mode':plan.get('mode','explicit'),
            'canvas':canvas,'fps':fps,'clips':[],'captions':[],'audio':[],'overlays':[]}
    if plan.get('presenter'): result['presenter']=[]
    infos={}
    def media(item,kind):
        full=kind=='overlays' and item.get('fullscreen') is True
        if full:item={k:v for k,v in item.items() if k!='fullscreen'}
        if set(item)-{'source','in','out','speed','volume','start'}:
            raise ValueError('不支持的媒体参数: '+str(sorted(set(item)-{'source','in','out','speed','volume','start'})))
        source=Path(item['source']).expanduser()
        source=(base/source).resolve() if not source.is_absolute() else source.resolve()
        if str(source) not in infos: infos[str(source)]=probe(source)
        info=infos[str(source)]
        if kind in ('clips','overlays','presenter') and not info['video']:
            raise ValueError('素材没有视频')
        if kind=='audio' and not info['audio']:
            raise ValueError('素材没有音轨')
        if info['hdr'] or info['rotation'] or info['vfr_suspected']:
            raise ValueError('素材需要先处理 HDR/旋转/疑似变帧率，禁止静默转换: '+source.name)
        start=number(item.get('in',0),'in'); end=number(item['out'],'out',True)
        speed=number(item.get('speed',1),'speed',True); volume=number(item.get('volume',0 if kind=='overlays' else 1),'volume')
        if end<=start or end>info['duration']+0.001:
            raise ValueError('源范围越界')
        if kind=='overlays':
            v=info['video']
            if volume!=0 or info['audio'] or v['codec_name']!='prores' or 'a' not in v['pix_fmt']:
                raise ValueError('透明副轨须为静音 ProRes Alpha')
            alpha=subprocess.check_output(['ffmpeg','-v','error','-ss',str((start+end)/2),'-i',str(source),'-vf','alphaextract,scale=64:64','-frames:v','1','-f','rawvideo','-pix_fmt','gray','-'])
            if full:
                if not alpha or min(alpha)<250 or (v['width'],v['height'])!=(canvas['width'],canvas['height']):
                    raise ValueError('整屏图解必须覆盖完整画布')
            elif not alpha or min(alpha)!=0 or max(alpha)==0:
                raise ValueError('副轨缺少透明背景或可见内容')
        if 'sha256' not in info: info['sha256']=digest(source)
        result_item={'source':str(source),'sha256':info['sha256'],'in':start,'out':end,'speed':speed,'volume':volume}
        if full:result_item['fullscreen']=True
        if kind!='clips': result_item['start']=number(item['start'],'start')
        return result_item
    result['clips']=[media(i,'clips') for i in plan['clips']]
    duration=sum((c['out']-c['in'])/c['speed'] for c in result['clips'])
    for kind in ('audio','overlays','presenter'):
        for i in plan.get(kind,[]):
            m=media(i,kind)
            if m['start']+(m['out']-m['in'])/m['speed']>duration+1/fps:
                raise ValueError(kind+' 超出主轨')
            result[kind].append(m)
    for i in plan.get('captions',[]):
        if set(i)-{'start','end','text'}: raise ValueError('未知字幕字段')
        start=number(i['start'],'caption.start'); end=number(i['end'],'caption.end',True)
        if end<=start or end>duration+1/fps or not isinstance(i.get('text'),str) or not i['text'].strip():
            raise ValueError('字幕范围或文字无效')
        if result['captions'] and start<result['captions'][-1]['end']:
            raise ValueError('同轨字幕重叠或顺序错误')
        result['captions'].append({'start':start,'end':end,'text':i['text']})
    return result,infos

def uid(): return uuid.uuid4().hex.upper()
def tr(start,duration): return {'start':int(start),'duration':int(duration)}

def build(plan_path, output, font, side_by_side=False):
    resume=False
    plan_path=Path(plan_path).resolve(); output=Path(output).resolve()
    normalized,infos=normalize(read(plan_path),plan_path.parent)
    if output.exists():
        if resume and read(output/'base_edit_receipt.json')['plan_fingerprint']==fingerprint(normalized):
            return dict(verify(output),resumed=True)
        raise ValueError('拒绝覆盖已有输出或方案改变: '+str(output))
    output.mkdir(parents=True)
    # Failed stages remain for diagnosis and are never installed automatically.
    write(output/'plan.lock.json',normalized)
    plan_hash=fingerprint(normalized)
    mats={k:[] for k in ['videos','audios','texts','speeds','canvases','sound_channel_mappings','material_animations','audio_fades','effects','transitions','stickers','images','beats','masks','video_effects','vocal_separations']}
    tracks=[]; assets={}; media_ids={}
    fps=normalized['fps']
    def frame(seconds): return round(seconds*fps)
    def us(frames): return round(frames*1000000/fps)
    def material(item,kind):
        key=(item['sha256'],kind)
        if key in media_ids: return media_ids[key]
        source=Path(item['source']); token=item['sha256']; rel='media/'+token+source.suffix.lower()
        dest=output/rel
        if not dest.parent.is_dir():dest.parent.mkdir()
        if not dest.exists():
            if platform.system()=='Darwin':
                subprocess.run(['/bin/cp','-cp',str(source),str(dest)],check=True)
            else:
                shutil.copy2(source,dest)
        assets[rel]=token
        info=infos[str(source)]; mid=uid()
        m={'id':mid,'type':'video' if kind=='video' else 'extract_music','path':str(dest),'name':source.name,'material_name':source.name,
           'duration':round(info['duration']*1e6),'local_material_id':'','material_id':mid,'category_name':'local','category_id':''}
        if kind=='video':
            v=info['video']; m.update(width=v['width'],height=v['height'],audio_fade=None,check_flag=63487,crop_ratio='free',crop_scale=1.0,
                crop={'upper_left_x':0.,'upper_left_y':0.,'upper_right_x':1.,'upper_right_y':0.,'lower_left_x':0.,'lower_left_y':1.,'lower_right_x':1.,'lower_right_y':1.})
        mats['videos' if kind=='video' else 'audios'].append(m); media_ids[key]=mid; return mid
    def segment(mid,start,duration,source_start=None,source_duration=None,speed=1,volume=1,render=0,y=0):
        sid=uid(); mats['speeds'].append({'id':sid,'type':'speed','mode':0,'speed':speed,'curve_speed':None})
        return {'id':uid(),'material_id':mid,'target_timerange':tr(start,duration),
            'source_timerange':tr(source_start,source_duration) if source_start is not None else None,
            'speed':speed,'volume':volume,'last_nonzero_volume':volume,'extra_material_refs':[sid],
            'common_keyframes':[],'keyframe_refs':[],'reverse':False,'visible':True,'is_tone_modify':False,
            'track_attribute':0,'track_render_index':render,'render_index':render,
            'clip':{'alpha':1.0,'flip':{'horizontal':False,'vertical':False},'rotation':0.0,'scale':{'x':1.0,'y':1.0},'transform':{'x':0.0,'y':y}},
            'uniform_scale':{'on':True,'value':1.0},'round_corner':0.06,'enable_adjust':True,'enable_lut':False}
    def track(kind,name,segments):
        tracks.append({'id':uid(),'type':kind,'name':name,'attribute':0,'flag':0,'is_default_name':False,'segments':segments})
    cursor=0; segs=[]; mapping=[]
    for item in normalized['clips']:
        length=frame((item['out']-item['in'])/item['speed'])
        if length<=0: raise ValueError('片段短于一帧')
        segs.append(segment(material(item,'video'),us(cursor),us(cursor+length)-us(cursor),round(item['in']*1e6),round((item['out']-item['in'])*1e6),item['speed'],item['volume']))
        mapping.append({'source_sha256':item['sha256'],'in_us':round(item['in']*1e6),'out_us':round(item['out']*1e6),'start_frame':cursor,'duration_frames':length,'speed':item['speed'],'volume':item['volume']})
        cursor+=length
    track('video','main_track',segs)
    main_hash=fingerprint(mapping)
    for kind in ('audio','overlays','presenter'):
        for n,item in enumerate(normalized.get(kind,[])):
            start=frame(item['start']); end=start+frame((item['out']-item['in'])/item['speed'])
            track('audio' if kind=='audio' else 'video',kind+'_'+str(n),[segment(material(item,'audio' if kind=='audio' else 'video'),us(start),us(end)-us(start),round(item['in']*1e6),round((item['out']-item['in'])*1e6),item['speed'],item['volume'],n+1)])
    presenter_segments=[]
    for item, track_data in zip(normalized.get('presenter',[]), [t for t in tracks if t['name'].startswith('presenter_')]):
        seg=track_data['segments'][0]
        video=infos[item['source']]['video']
        canvas=normalized['canvas']
        aspect_ratio=(video['width']/video['height'])/(canvas['width']/canvas['height'])
        width_factor=min(1,aspect_ratio)
        height_factor=min(1,1/aspect_ratio)
        scale=min(.28/width_factor,.34/height_factor)
        seg['clip']['scale']={'x':scale,'y':scale}
        seg['uniform_scale']['value']=scale
        seg['clip']['transform']={'x':.92-scale*width_factor,'y':-.74+scale*height_factor}
        seg['render_index']=1
        seg['track_render_index']=1
        presenter_segments.append(seg)
        tracks.remove(track_data)
    if presenter_segments: track('video','presenter',presenter_segments)
    captions=[]
    wide_presenter=bool(presenter_segments and normalized['canvas']['width']>normalized['canvas']['height'])
    caption_font=output/'caption.otf'
    shutil.copyfile(font,caption_font)
    assets['caption.otf']=digest(caption_font)
    for item in normalized['captions']:
        mid=uid(); text=item['text']; count=len(text.encode('utf-16-le'))//2
        content={'text':text,'styles':[{'range':[0,count],'size':5.0 if wide_presenter else 10.0,'bold':False,'font':{'path':str(caption_font),'id':''},'fill':{'alpha':1.,'content':{'render_type':'solid','solid':{'alpha':1.,'color':[1.,1.,1.]}}}}]}
        mats['texts'].append({'id':mid,'type':'subtitle','content':json.dumps(content,ensure_ascii=False),'alignment':1,'typesetting':0,'line_spacing':0.02,'letter_spacing':0.0,'line_max_width':0.82,'global_alpha':1.0,'check_flag':15})
        start=frame(item['start']); end=frame(item['end'])
        if end<=start: raise ValueError('字幕短于一帧')
        captions.append(segment(mid,us(start),us(end)-us(start),render=len(tracks)+1,y=-0.58 if wide_presenter else (-0.25 if presenter_segments else -0.65)))
    if side_by_side:
        for caption in captions:
            caption['clip']['transform'].update(x=.30,y=-.68)
        for text_material in mats['texts']:
            text_material['line_max_width']=.60
    if wide_presenter:
        for caption in captions: caption['clip']['transform']['x']=-0.11
    if captions: track('text','captions',captions)
    now=int(time.time()*1e6); draft_id=uid()
    d={'id':draft_id,'name':normalized['name'],'version':360000,'new_version':'110.0.0','fps':float(fps),
       'canvas_config':dict(normalized['canvas'],ratio='original'),'color_space':0,'duration':us(cursor),'create_time':now,'update_time':now,
       'config':{'maintrack_adsorb':True,'video_mute':False,'material_save_mode':0},'materials':mats,'tracks':tracks,
       'keyframes':{},'keyframe_graph_list':[],'relationships':[],'group_container':None,'source':'default','path':str(output),
       'platform':{'app_id':3704,'app_source':'lv','app_version':'11.6.0','os':'mac','os_version':platform.mac_ver()[0]},
       'render_index_track_mode_on':True,'free_render_index_mode_on':True}
    write(output/'draft_info.json',d)
    write(output/'draft_meta_info.json',{'draft_id':draft_id,'draft_name':normalized['name'],'draft_fold_path':str(output),'draft_root_path':str(output.parent),'draft_timeline_materials_size':0,'tm_draft_create':now,'tm_draft_modified':now,'tm_duration':us(cursor),'draft_cover':'','draft_materials':[],'draft_type':'','draft_removable_storage_device':''})
    write(output/'media-manifest.json',{'schema_version':1,'assets':assets})
    write(output/'base_edit_receipt.json',{'schema_version':1,'fps':fps,'plan_fingerprint':plan_hash,'main_track_fingerprint':main_hash,'mapping':mapping,'semantic_reviewed':False})
    report=verify(output)
    write(output/'verification.json',report)
    return report

def verify(folder):
    folder=Path(folder).resolve(); d=read(folder/'draft_info.json'); media=read(folder/'media-manifest.json')['assets']
    for rel,sha in media.items():
        p=(folder/rel).resolve()
        if not p.is_relative_to(folder) or not p.is_file() or digest(p)!=sha:
            raise ValueError('素材缺失、越界或校验值不符: '+rel)
    by_id={m['id']:m for group in d['materials'].values() for m in group}
    mains=[t for t in d['tracks'] if t.get('name')=='main_track' and t['type']=='video']
    if len(mains)!=1 or not mains[0]['segments'] or not d['config'].get('maintrack_adsorb'):
        raise ValueError('主轨或磁吸无效')
    cursor=0; mapping=[]; fps=d['fps']
    for t in d['tracks']:
        end=0
        for s in t['segments']:
            r=s['target_timerange']; start=r['start']; length=r['duration']; m=by_id.get(s['material_id'])
            if not m or start<end or length<=0 or start+length>d['duration']:
                raise ValueError('轨道范围或引用无效')
            end=start+length
            if t is mains[0]:
                if start!=cursor: raise ValueError('主轨不连续')
                cursor=end
            if s['source_timerange'] is not None:
                src=s['source_timerange']
                if src['start']<0 or src['duration']<=0 or src['start']+src['duration']>m['duration']+1000:
                    raise ValueError('源素材范围无效')
                p=Path(m['path']).resolve()
                if not p.is_relative_to(folder) or p.relative_to(folder).as_posix() not in media:
                    raise ValueError('素材路径未重定位或未登记')
                if abs(src['duration']/s['speed']-length)>1000000/fps+1:
                    raise ValueError('变速与目标时长不一致')
                if t is mains[0]:
                    mapping.append({'source_sha256':media[p.relative_to(folder).as_posix()],'in_us':src['start'],'out_us':src['start']+src['duration'],'start_frame':round(start*fps/1e6),'duration_frames':round(length*fps/1e6),'speed':s['speed'],'volume':s['volume']})
            for ref in s['extra_material_refs']:
                if ref not in by_id: raise ValueError('附加素材引用丢失')
    receipt=read(folder/'base_edit_receipt.json')
    if cursor!=d['duration'] or fingerprint(mapping)!=receipt['main_track_fingerprint']:
        raise ValueError('主轨指纹改变')
    return {'structure_verified':True,'installed':False,'ui_reopened':False,'edit_save_reopened':False,
            'draft':str(folder),'main_segments':len(mains[0]['segments']),'duration_seconds':cursor/1e6,
            'main_track_fingerprint':receipt['main_track_fingerprint'],'plan_fingerprint':receipt['plan_fingerprint']}

