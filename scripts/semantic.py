"""Select executable visual mechanisms from caption evidence. No network or model."""
import re,sys,json
from pathlib import Path
from draft_writer import read,write
from information import catalogue,validate_information
from action import family,audit
import objects,fx
from bridge63 import routes
RULE=read(fx.LIB/'decision.json')
CAT=catalogue()
TYPES={r['id']:r for r in CAT['types']}
# renderer -> legacy form, real object type, module/action
MAP={
 '分类拼图':('steps','module','checklist','puzzle'),
 '资源转移':('handoff','module','handoff','handoff'),
 '对象筛选':('branches','module','branches','branches'),
 '事件触发':('connection','connection',None,'handoff'),
 '同量对照':('bars','module','bars','bars'),
 'FX34':('annotation','annotation',None,'focus'),
 'FX25':('media','media',None,'focus'),
 'FX24':('timeline','module','timeline','film'),
 'FX22':('quantity','number',None,'bars'),
 'FX16':('steps','module','checklist','checklist'),
 'FX14':('branches','module','branches','branches'),
 'FX15':('label','text',None,'reveal'),
 'FX03':('label','text',None,'emphasis'),
 '行程筛选':('clock','clock',None,'timeline'),
 '持续提醒':('steps','module','checklist','checklist'),
 '生活分类':('steps','module','checklist','puzzle'),
 '订阅退款':('handoff','module','handoff','handoff'),
 '时间累积':('timeline','module','timeline','timeline'),
 '比例反问':('label','text',None,'emphasis'),
 '验收矛盾':('comparison','module','compare','compare'),
 '多轨剪辑':('timeline','module','timeline','film'),
 '规则合并':('connection','connection',None,'handoff'),
 '工具分工':('handoff','module','handoff','handoff'),
 '额度耗尽':('quantity','number',None,'bars'),
 '人物':('person','presenter',None,'stable')}
UNIT=r'(?:毫秒|秒|分钟|小时|天|元|万|次|个|条|%|MB|GB)'
PAIR=re.compile(r'(?:从|原来|以前|过去|之前)(\d+(?:\.\d+)?)('+UNIT+r')(?:[，,]?)(?:变成|降到|涨到|增加到|减少到|缩短到|提高到|提升到|降至|升至|变为|到|现在(?:只需|只要)?)(\d+(?:\.\d+)?)\2')
NEG=r'不一定|可能会|不确定|据说|未经验证|假设|尚未|并未|并没有|没能|没有|不会|无法|未能|不能|不支持|失败|不要|未成功|未退款|不退款|不自动|不再|避免|是否'
def classify(text):
    if re.search('验收|检查结果',text) and re.search('有误|不对|错误',text) and re.search('仍然|还是|却',text) and re.search('PASS|通过',text,re.I) and not re.search('没通过|未通过|不通过',text):return 'troubleshooting'
    if re.search(r'无法[0-9]+%',text) and ('？' in text or '?' in text):return 'uncertainty'
    if re.search(NEG,text):return 'uncertainty'
    if '验书的时候' in text and '不对' in text and not re.search('没通过|未通过|不通过',text):return 'troubleshooting'
    if re.search('耗尽|用完|不够用',text):return 'scalar'
    if re.search('两周|天时间|耗时',text):return 'time'
    if '一句话' in text and '规则' in text:return 'pipeline'
    if re.search('剪.*视频|视频.*剪',text):return 'deliverable'
    if re.search('分析',text) and re.search('负责|调整|执行',text):return 'division'
    if PAIR.search(text):return 'delta'
    for pattern,tid in [
        ('代码|命令行|终端日志','code'),('官方原话|引用|原文','quotation'),
        ('生成结果|生成的作品','generated_result'),('登录后才能|前置条件|必须先','prerequisite'),
        ('修复|报错|排查','troubleshooting'),('提示词|参数设置','configuration'),
        ('截图|录屏|实测证据','evidence'),('点击|按钮|菜单','control'),
        ('筛选|过滤|剔除|排除|去重|淘汰','condition'),
        ('取消订阅|关闭订阅|追回|退款|传到|转移到|交给|发送到|移到|同步到|导入|保存到|退回|转到','pipeline'),
        ('自动|触发|一旦|完成后|提醒|通知','feedback'),
        ('分工|分别负责','division'),('路线图|接下来计划','roadmap'),
        ('因为|所以|导致','causality'),('分为|包括|包含|分成|、','hierarchy'),('剪掉|剪切|拼接','deliverable'),
        ('首先|第一步|依次','operation'),('上限|最多|不得超过','condition'),
        ('支持|规格','specification'),('进度|已完成','progress'),
        ('趋势|曲线|分布','distribution'),('耗时|分钟|小时|秒|点钟','time'),
        (r'\d+%','scalar'),('推荐|建议','recommendation'),('更新到|发布了|新版','version'),('开放范围|开放给','access'),
        ('对比|相比|区别','comparison'),('试用了|花了','background'),('优点|缺点|取舍','tradeoff'),
        ('例如|就像|好比','analogy'),('适用于|定位是','positioning'),('简称|术语','term'),
        ('测试方法|样本','method'),('今天聊|有没有想过','opening'),('名叫|名字叫','identity'),
        ('并不是|误区','correction'),('回顾|总结一下','recap'),('下载地址|链接','resource'),
        ('总结|总之','conclusion')]:
        if re.search(pattern,text):return tid
    return 'opinion'

def options(text,h,root,tid):
    items=h.get('items',[])
    if not items and not re.search(NEG,text):
        steps=re.findall(r'超清画质|补分辨率|AI补帧|导入素材|识别字幕|去除背景|导出视频|移除背景|生成字幕|导入原片|导出透明视频',text)
        steps=list(dict.fromkeys(steps))
        if 2<=len(steps)<=4 and len(set(steps))==len(steps):
            yield '分类拼图',dict(items=steps)
    if any(not isinstance(s,str) or not s or s not in text for s in items):raise ValueError('未在字幕中找到指定对象')
    if tid=='uncertainty':
        pct=re.search(r'无法(\d{1,3}%)',text)
        if pct and ('？' in text or '?' in text):yield '比例反问',dict(percent=pct[1])
    if tid in ('uncertainty','opinion') or re.search(NEG,text):return
    if h.get('image') and (root/h['image']).is_file() and (root/h['image']).suffix.lower() in ('.png','.jpg','.jpeg','.webp','.mov','.mp4'):

        if 'roi' in h:yield 'FX34',dict(text=h.get('title','局部细节'),image=h['image'],roi=h['roi'])
        yield 'FX25',dict(text=h.get('title','参考资料'),image=h['image'])
    if tid in ('evidence','control','generated_result','code','distribution','quotation'):return
    match=PAIR.search(text)
    if match and tid in ('comparison','delta'):
        a,unit,b=match.groups()
        if a!=b and max(float(a),float(b))>0:
            yield '同量对照',dict(items=[f'{float(v):g}'+unit for v in (a,b)],unit=unit,values=[float(a),float(b)])
    if tid=='troubleshooting' and classify(text)=='troubleshooting' and re.search('验收|检查结果|验书的时候',text) and re.search('有误|不对|错误',text) and re.search('仍然|还是|却',text) and re.search('PASS|通过',text,re.I):
        yield '验收矛盾',dict(title='验收单',result='有误',decision='PASS' if 'PASS' in text.upper() else '通过')
    if tid=='time':
        interval=re.search(r'(卡了|用了|花了|耗时|等了)(两周|一周|[1-9]天|1[0-4]天)',text)
        if interval:
            word=interval[2]
            yield '时间累积',dict(prefix=interval[1],time=word,days=(14 if word=='两周' else 7) if '周' in word else int(word[:-1]))
    if tid=='scalar':
        res=re.search(r'(Token|额度|积分|余额|电量)(?:已|快)?(?:耗尽|用完|不够用)',text,re.I)
        if res:yield '额度耗尽',dict(resource=res[1],recovery='恢复' if '恢复' in text else '')
    if tid=='pipeline' and '一句话调用' in text and '规则' in text:
        yield '规则合并',dict(parts=['规则']*3,summary='一句话调用')
    if tid=='deliverable' and '剪' in text and '视频' in text and '剪得很好' in text:
        yield '多轨剪辑',dict(heading='剪辑过程',tracks=['画面','字幕','动效'],outcome='剪得很好')
    if tid=='division':
        tools=re.findall(r'(\d+\.\d+)在([a-zA-Z]+)',text)
        if len(tools)==2 and '分析' in text and '调整' in text and text.index(tools[0][1])<text.index('分析')<text.index(tools[1][1])<text.index('调整') and all(len(x)<=9 and len(y)<=5 for y,x in tools):
            yield '工具分工',dict(tools=[[x,y,label] for (y,x),label in zip(tools,['分析','调整'])])
    if tid=='pipeline' and '订阅' in text and re.search('追回|退款|退回',text) and re.search('取消|关闭',text):yield '订阅退款',{}
    if all(re.search(k,text) for k in ['人际|关系','健身|健康','财务|理财','导购|购物']):yield '生活分类',{}
    m=re.search(r'(\d{1,2})点.*?(\d+)小时',text)
    if m and re.search('地点|地方|行程|路线',text) and re.search('剔除|来不及|筛选',text):
        yield '行程筛选',dict(hour=int(m[1]),hours=int(m[2]))
    if '待办' in text and '提醒' in text:yield '持续提醒',{}
    if tid=='condition' and re.search('筛选|过滤|剔除|排除|去重|淘汰',text):
        m=re.search(r'(?:从|对|把|将)([\w]{1,10}?)(?:中|里)?(?:筛选|过滤|剔除|排除|去重|淘汰).*?(?:只保留|保留|留下|得到|选出)(\w{1,10})',text)
        if m or len(items)==2:yield '对象筛选',dict(items=items or list(m.groups()))
    if tid in ('pipeline','division','positioning','deliverable'):
        m=re.search(r'(?:从|把|将)(\w{1,10}?)(?:传到|转移到|交给|发送到|移到|同步到|导入|保存到|退回|转到)(\w{1,10})',text)
        if m or len(items)==2:yield '资源转移',dict(items=items or list(m.groups()))
    if tid in ('causality','feedback','progress','operation'):
        m=re.search(r'(?:当|一旦)?(\w{1,10}?)(?:后|时)?[，,]?(?:就)?自动(\w{1,10})',text)
        if m or len(items)==2:yield '事件触发',dict(items=items or list(m.groups()))
    if tid in ('hierarchy','recap','positioning','operation','prerequisite','roadmap','version'):
        m=re.search(r'(?:包括|包含|分为|分成|依次是|依次)[：:]?([^。；！？]+)',text)
        parts=items or (re.split('[、和及，,]',m[1]) if m else [])
        if 2<=len(parts)<=4 and all(0<len(v)<=10 for v in parts):
            if tid not in ('operation','prerequisite','roadmap'):yield '分类拼图',dict(items=parts)
            if len(parts)<=3:yield 'FX16',dict(text='步骤' if tid=='operation' else '要点',items=parts)
    if tid=='deliverable' and re.search('剪掉|剪切|拼接',text):yield 'FX24',dict(text='片段剪接示意')
    m=re.search(r'(?<![.\d])(\d{1,3})%',text)
    if m and tid in ('scalar','progress') and int(m[1])<=100 and re.search('占比|进度|完成率|已完成',text):
        yield 'FX22',dict(text='占比' if '占比' in text else '进度',value=int(m[1]))
    if tid in ('recommendation','condition','division') and len(items)==2 and h.get('selected') in (0,1):
        yield 'FX14',dict(text='选项对照',items=items,selected=h['selected'])
    if tid=='configuration' and h.get('focus') and h['focus'] in text and len(h['focus'])<=18:
        yield 'FX15',dict(text=h['focus'])
    if h.get('focus') and h['focus'] in text and len(h['focus'])<=10:
        yield 'FX03',dict(text=h['focus'])

def receipt(rows):
    scenes=[]
    for r in rows:
        form,typ,module,mechanism=MAP[r['kind']]
        tid=r['type'];key=r['id']
        info=dict(type=tid,function=r['function'],reason=r['reason'],presentation=form)
        if form not in TYPES[tid]['candidates']:info['alternative_reason']=r['reason']
        scene=dict(id=key,start=r['start'],end=r['end'],primary='person' if typ=='presenter' else 'diagram',
            editorial={'message':r['evidence']},presenter={'mode':'full' if typ=='presenter' else 'none'},objects=[],events=[])
        if typ=='presenter':scene['editorial']['presenter_information']=info
        else:
            obj=dict(id='visual',type=typ,information=info,attention='primary',role=r['function'],
                     params=dict(mechanism=module,renderer=r['kind'],labels=r['labels']))
            if form=='clock':obj['semantic']=dict(kind='time')
            if tid=='progress':
                scene['objects'].append(dict(id='subject',type='text',role='进度所属',attention='secondary',information=dict(type='identity',function='指明进度所属',reason='进度需有对象',presentation='label'),params={'text':r['evidence']}))
                obj['semantic']=dict(related_to=['subject'])
            scene['objects'].append(obj)
        scenes.append(scene)
    return validate_information(dict(editorial={'ai_information':{'version':1}},_compositions=scenes))

def compile_plan(captions,hints=None,root=Path('.')):
    rows=[];chosen=[];hints=hints or []
    by_start={h['range'][0]:h for h in hints}
    last=0
    for h in sorted(hints,key=lambda h:h['range'][0]):
        a,b=h['range']
        if not last<a<=b<=len(captions):raise ValueError('语义范围重叠或越界')
        last=b
    i=1;light=0;total=0
    while i<=len(captions):
        h=by_start.get(i,{})
        j=h.get('range',[i,i])[1]
        # Join only cues that jointly express a relation. Preserve explicit ranges.
        if not h:
            first=''.join(captions[i-1]['text'].split())
            for end_index in range(i+1,min(i+4,len(captions))+1):
                if end_index in by_start or captions[end_index-1]['start']-captions[end_index-2]['end']>.65:break
                if captions[end_index-1]['end']-captions[i-1]['start']>12:break
                merged=''.join(''.join(c['text'].split()) for c in captions[i-1:end_index])
                if (re.search('首先|先导入|超清画质|补分辨率',first) and
                    re.search('最后|补帧|导出视频',merged) and re.search('导入|画质|分辨率',merged)):
                    j=end_index;break
                if ((re.search(r'(?:从|原来|之前|过去)\d+'+UNIT,first) and not PAIR.search(first) and PAIR.search(merged) and PAIR.search(merged).start()<len(first))
                    or (re.search('验收|验书的时候',first) and re.search('PASS|通过',merged,re.I))
                    or ('无法' in first and re.search(r'无法[0-9]+%.*[?？]',merged))
                    or ('规则' in first and '一句话调用' in merged)
                    or (re.search(r'\d+\.\d+',first) and '分析' in merged and '调整' in merged)
                    or ('剪' in first and '视频' in first and '剪得很好' in merged)
                    or ('待办' in first and '提醒' not in first and '提醒' in merged)
                    or ('订阅' in first and not re.search('退款|追回|退回',first) and re.search('退款|追回|退回',merged))
                    or (re.search(r'\d+点',first) and re.search(r'\d+小时',merged) and re.search('剔除|来不及|筛选',merged))
                    or (re.search('人际|关系',first) and all(re.search(a,merged) for a in ('健身|健康','财务|理财','导购|购物')))
                    or (re.search('完成后|一旦|触发',first) and end_index==i+1 and '自动' not in first and '自动' in merged)):
                    j=end_index;break
        group=captions[i-1:j]
        start=group[0]['start'];end=group[-1]['end'];span=end-start
        text=''.join(''.join(c['text'].split()) for c in group)
        tid=h.get('type') or classify(text)
        if tid not in TYPES:raise ValueError('未知信息类型 '+tid)
        task=h.get('task',RULE['type_tasks'][tid])
        if task not in RULE['TASKS']:raise ValueError('未知任务 '+str(task))
        possible=RULE['TASKS'][task]
        candidates=[];rejected=[]
        if tid=='progress' and not re.search(r'进度|完成率|已完成',text):rejected.append('进度缺少度量')
        if tid in ('evidence','control','generated_result','code','distribution','quotation') and not (h.get('image') and (root/h['image']).is_file()):
            rejected.append('需要真实素材或缺少已支持图形，禁止伪造证据')
        if h.get('image') and not (root/h['image']).is_file():rejected.append('指定素材不存在')

        for k,p in options(text,h,root,tid):
            from action import check_action,KINDS
            try:
                if span<1.2 or span>12:raise ValueError('时长不适合')
                if k in objects.KINDS:objects.validate(k,p,text)
                elif k in KINDS:check_action(k,p,text)
                elif k in routes:pass
                else:fx.validate(fx.number(k),p)
                f=family(k)
                if chosen and family(chosen[-1]['kind'])==f and start-chosen[-1]['end']<4:raise ValueError('相邻形式重复')

                if len(chosen)>=2 and all(family(x['kind'])==f for x in chosen[-2:]):raise ValueError('同类重复')
                score=(10 if f not in ('文字','卡片') else 0)+(3 if MAP[k][0] in TYPES[tid]['candidates'] else 0)+(2 if MAP[k][3] in possible else 0)
                candidates.append((score,k,p))
            except ValueError as e:rejected.append(k+' '+str(e))
        k,p='人物',{}
        if candidates:
            _,k,p=max(candidates,key=lambda x:x[0])
            chosen.append(dict(kind=k,labels=p,start=start,end=end))
            total+=span
            if family(k) in ('文字','卡片'):light+=span
        reason=('根据原句中的对象及变化选用'+k+'，表达'+TYPES[tid]['label']) if k!='人物' else '缺少可靠图解或重复，保留原声和字幕'
        rows.append(dict(id=f's{i}',start=start,end=end,type=tid,task=task,kind=k,labels=p,evidence=text,
                         function=h.get('function',TYPES[tid]['label']),reason=reason,legacy=possible,
                         selected_mechanism=MAP[k][3],legacy_binding=RULE['DEFINITIONS'].get(MAP[k][3]),
                         judgement=TYPES[tid]['judgement'],rejected=rejected,candidates=[v[1] for v in candidates]))
        i=j+1
    # Budget against the entire film, so the opening is not penalized.
    while light>1e-6 and total>1e-6 and light/total>.55:
        costs=[(r['end']-r['start'],idx) for idx,r in enumerate(rows) if family(r['kind']) in ('文字','卡片')]
        length,idx=max(costs)
        r=rows[idx]
        r['rejected'].append(r['kind']+' 全片文字预算不足')
        r.update(kind='人物',labels={},reason='减少重复文字，保留讲述',selected_mechanism='stable',legacy_binding=RULE['DEFINITIONS']['stable'])
        light-=length;total-=length
        if light<1e-6:break
    chosen=[]
    for row in rows:
        if row['kind']=='人物':continue
        if len(chosen)>=2 and all(family(c['kind'])==family(row['kind']) for c in chosen[-2:]):
            row.update(kind='人物',labels={},reason='防止连续三段重复',selected_mechanism='stable',legacy_binding=RULE['DEFINITIONS']['stable'])
        else:chosen.append({key:row[key] for key in ('kind','start','end','labels')})
    return dict(scenes=chosen,decisions=rows,ai_information=receipt(rows),review_dimensions=RULE['DECISIONS'])
if __name__=='__main__':
    job=Path(sys.argv[1]).resolve()
    cfg=read(job)
    write(Path(sys.argv[2]),compile_plan(read(job.parent/cfg['plan'])['captions'],cfg.get('hints'),job.parent))
