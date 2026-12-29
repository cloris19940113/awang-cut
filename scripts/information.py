# Adapted from awang-editing information.py (Apache-2.0) for the portable renderer.
"""AI discourse choices tied to actual objects; no automatic semantic selection."""
from copy import deepcopy
from pathlib import Path
from draft_writer import read

CATALOG = Path(__file__).parents[1]/'library/ai-information-v1.json'


def catalogue(type_id=None):
    value=read(CATALOG)
    if type_id is not None:
        row=next((r for r in value['types'] if r['id']==type_id),None)
        if row is None:raise ValueError('未知AI信息类型 '+str(type_id))
        return dict(row,forms={key:value['forms'][key] for key in row['candidates']})
    return value


def required(value,label):
    if not isinstance(value,str) or not value.strip():raise ValueError('AI信息规划缺少 '+label)


def validate_information(spec):
    policy=spec.get('editorial',{}).get('ai_information')
    if policy is None:return None
    if not isinstance(policy,dict) or policy.get('version')!=1:raise ValueError('未知 ai_information.version')
    cat=catalogue();types={t['id']:t for t in cat['types']};choices=[]
    for scene in spec['_compositions']:
        objects=scene['objects'];ids={o['id'] for o in objects};duration=scene['end']-scene['start']
        entries=[(o,o.get('information')) for o in objects if o['type']!='audio']
        presenter=scene.get('editorial',{}).get('presenter_information')
        if scene['presenter']['mode']=='full' or any(e['mode']=='full' for e in scene['presenter'].get('events',[])):
            if presenter is None:raise ValueError('真人主画面需说明信息作用 '+scene['id'])
        if presenter is not None:entries.append((dict(id='presenter',type='presenter',role=scene['editorial']['message'],attention='primary' if scene['primary']=='person' else 'secondary'),presenter))
        for obj,info in entries:
            key=scene['id']+'/'+obj['id']
            if not isinstance(info,dict):raise ValueError('显著对象缺少信息选择 '+key)
            tid=info.get('type');form=info.get('presentation')
            if tid not in types:raise ValueError('未知AI信息类型 '+str(tid))
            for field in ('function','reason'):required(info.get(field),key+'.'+field)
            if form not in cat['forms']:raise ValueError('未知呈现方式 '+str(form))
            selected=cat['forms'][form]
            if selected['status']!='supported':raise ValueError('呈现待适配 '+form+'：'+selected['note'])
            if obj['type'] not in selected['types'] or (selected.get('mechanisms') and obj.get('params',{}).get('mechanism') not in selected['mechanisms']):
                raise ValueError('信息呈现与实际组件不符 '+key)
            if selected.get('semantic_kind') and obj.get('semantic',{}).get('kind')!=selected['semantic_kind']:
                raise ValueError('信息呈现需对应时间语义 '+key)
            if form not in types[tid]['candidates']:required(info.get('alternative_reason'),key+'.alternative_reason')
            related=list(obj.get('semantic',{}).get('related_to',[]))
            related += [obj[k] for k in ('target','from','to') if k in obj]
            if obj.get('attach'):related.append(obj['attach']['target'])
            if set(related)-ids:raise ValueError('信息关联对象不存在 '+key)
            if (form=='status' or tid=='progress' or obj.get('semantic',{}).get('kind')=='state') and obj['type']!='presenter' and not related:
                raise ValueError('状态信息必须有所属对象 '+key)
            # These use the real existing fields; no parallel event clock or layout is invented.
            events=[deepcopy(e) for e in scene['events'] if e['target']==obj['id']]
            visible=obj.get('visible',True);start=0 if visible else None;intervals=[]
            for e in events:
                if e['action'] in ('show','enter','draw','connect','reveal','state','count') and start is None:start=e['at']
                elif e['action']=='hide' and start is not None:intervals.append([start,min(duration,e['at']+e['duration'])]);start=None
            if start is not None:intervals.append([start,duration])
            choices.append(dict(key=key,scene=scene['id'],object=obj['id'],type=tid,label=types[tid]['label'],function=info['function'],reason=info['reason'],presentation=form,
                viewer_task=scene['editorial']['message'],role=obj.get('role'),attention=obj.get('attention'),related_to=sorted(set(related)),
                actual={k:deepcopy(obj[k]) for k in ('type','rect','font_size','fill_role','text_role','z','fit_content','attach','semantic','params') if k in obj},
                timing=dict(visible_intervals=intervals,events=events,exit='scene_cut' if start is not None else 'explicit_hide_or_never_shown')))
    return dict(version=1,choices=choices,limits=['类型和字段不证明实际可读；逐对象审查绑定当前状态图','候选可按任务替换，非候选形式记录alternative_reason；未支持形式不得冒充已执行'])


def review_information(receipt,report,state_keys):
    """Validate object-specific reading observations and translate failures to existing blockers."""
    manifest=receipt.get('ai_information')
    if manifest is None:return []
    choices={c['key']:c for c in manifest['choices']};rows=report.get('information_checks',[])
    if len(rows)!=len(choices) or {r.get('key') for r in rows}!=set(choices):raise ValueError('信息审查未覆盖实际对象')
    failures=[]
    for row in rows:
        choice=choices[row['key']]
        for field in ('observed_role','observed_relationship'):required(row.get(field),'information_check.'+field)
        if receipt.get('delivery_contract'):
            from semantic_review import validate_observation
            validate_observation(receipt,row.get('evidence',{}),scene=choice['scene'],
                intervals=choice['timing']['visible_intervals'],playback=receipt.get('render_mode') not in ('states','continuous'))
        refs=row.get('states',[])
        if not refs or not set(refs).issubset(state_keys) or any(k.split('/')[0]!=choice['scene'] for k in refs):raise ValueError('信息审查需绑定本段实际状态图')
        static=receipt.get('render_mode') in ('board','states','continuous')
        if static and row.get('normal_speed_readable') is True:
            raise ValueError('静态/低帧率证据不能判定正常速度可读；normal_speed_readable 必须留空待播放验证')
        reading_field='static_readable' if static and row.get('normal_speed_readable') is None else 'normal_speed_readable'
        for field in ('form_serves_task',reading_field,'relationship_clear'):
            if not isinstance(row.get(field),bool):raise ValueError('信息审查需明确布尔结果 '+field)
        if not all(row[k] for k in ('form_serves_task',reading_field,'relationship_clear')):
            failures.append(dict(key=refs[0],status='failed',difference=row['observed_role']+'；'+row['observed_relationship'],
                task_understood=row['form_serves_task'],critical_content_visible=row[reading_field],expected_focus=row['form_serves_task'],continuity_valid=row['relationship_clear'],claim_supported=True))
    return failures
