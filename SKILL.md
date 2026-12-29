---
name: awang-cut
description: 使用 awang-cut 将口播原片、可选录屏和一句剪辑要求制作为可修改预览，按需导出实验性 Mac 剪映草稿。
---

### [首次授权更新、动作选效与剪映导入](UPDATES.md)

首次运行说明自动更新可选，用户明确同意后才执行 enable。新项目优先用 scripts/update.py run。先按 SEMANTIC.md 识别信息作用与变化关系。避免换编号重复展示文字。交付必须直接给出实际生成的导入脚本和说明链接，说明主轨原片余量、草稿所在位置和实机验证状态。未生成时说明原因。

### 入口选择

先按下面第 1、2 步理解并粗剪。9:16 单机位口播默认按 SEMANTIC.md 自动生成不含 scenes 的 job.json，先预检并补足缺失证据。需要锁定已认可分镜时才保留旧 scenes。随后，执行 python3 scripts/update.py run job.json 新目录。按 FX.md 和 library/fx-examples.json 选择基础特效，复杂语义优先使用七种组合。FX19 单独放入 sounds。缺少素材时标明原因，禁止用假截图代替。保留无特效段。此入口直接输出原速预览、加速成片和独立草稿，跳过 story.py 和重复 finish.py。按 SEMANTIC.md 完成逐对象播放审阅，检查 report.json 和抽帧后再按用户要求处理复制。失败先修原始切点、字幕或分镜，禁止降级为通用卡片来绕过检查。用户只要原速预览、横屏、多源录屏或需要独立原创效果时使用下方原分层流程。

### 收到原片后的执行顺序

1. 从用户要求提取观众、核心问题、比例、要保留的原话、风格和是否导出草稿。记录缺失的原片或录屏，不猜产品画面。复用同一原片的已核对转写，缺少时运行 transcribe.py。
2. 通读全文。用 retakes.py 提示重复段，比较前后文、否定、数字、语气和独有观点。不同说法先核听，再由执行模型写审阅表。只有已完成粗剪的输入才跳过此步。用 rough.py 得到主片与同时间轴字幕。
3. 由执行模型根据本片内容写分镜 JSON，避免要求用户填写。先列出观众最想知道的结果，再把材料、操作、对比和限制分别对应字幕。跳过单纯过渡句，留出无特效时段。分镜内容不等于原话时，核实依据，尤其区分个人经历、计划与已发布功能。
4. 运行 python3 scripts/story.py 分镜.json 新分层目录。先查看 story.lock.json 和 project.json；按下节运行预览并抽看关键帧。每轮局改生成新版本，最多两轮，仍不合格则标出问题。默认完成下列交付步骤，用户另有要求时以当次要求为准。不要将草稿结构通过说成实机通过。

### 默认交付
从原速分层清单和同版原速预览执行一次 python3 scripts/finish.py 原速清单.json 原速预览.mp4 字体.otf 新草稿名。全片 1.2 倍，音量 +7.5 dB，预览加限幅，保留原始切口和独立字幕、动效。核验时长、同步和峰值。禁止对加速版重复处理。
默认用 scripts/copy_draft.py 将验证后的草稿复制到已确认的剪映草稿根目录下的新目录，禁止覆盖。无写入权限时提供本地导入入口。分别报告结构、实际写入和实机打开结果。

分镜格式示例（字幕编号以实际 SRT 为准）：

```json
{"source":"rough.mp4","subs":"rough.srt","font":"font.otf","font_name":"Source Han Sans SC Heavy","brief":"先展示关键信息，保留原声","accent":"74EAD0","scenes":[{"id":"title","range":[1,3],"question":"试用花了多少钱？","motion":"drop","form":"badge","accent":"FFCC64","items":[{"cue":1,"label":"这次试用","text":"免费","evidence":"免费"}]}]}
```

range 指首末字幕编号，items 按 cue 逐项出现，第一项从首句开始。每组 1 至 3 项，文字用 evidence 指回原句。motion 支持 rise、slide、drop。单个短强调可用 badge，默认并排卡片。每组独立成轨。若现成形式无法表达内容，另做动画并按下文挂入 MOV，不能凭空添加未确认的录屏。

### 全片视觉设计

先为每段选择人物讲述、人物旁的关键词或整屏图解。开场让观众看清讲述者，解释过程、时间变化或多个对象时让信息成为主体，再回到人物讲判断、转折和感受。连续分镜如果只替换文字和颜色，先重做视觉方案。避免整条视频都是顶部卡片，保留无包装的呼吸段。

人物花字先判断口吻，再选一个动作。互动提问可模拟输入，思考可留停顿，强调只放大重读词，对比可拉开字距，总结宜平稳落定。普通叙述只留字幕。不要把粗描边加下划线当作默认样式。抽查入场、停留和退场，确保字在背景上清晰，避开眼睛和字幕，删线不能改变原意。

按意义选择动作。品牌名用有辨识度的形态；时间用可读时刻和推进过程；分类按讲述顺序拼出图标；省钱案例可用收据勾选；情绪重音用短暂放大或划线；结论回到人物。没有量化依据时不要编造图表数据。story.py 的卡片只能承担部分段落。按内容创作其他动态图解，结合原片抽帧决定位置。

分层项目中把全画幅不透明 ProRes 动画的图层键写进 fullscreen 数组，其他 MOV 仍须有透明背景。每组效果独立可删。字幕在所有画面之上。修改已认可的版本时保留主轨映射和字幕，核对新旧音频、字幕时间、抽帧与实际图层。整屏转场前后要检查是否回到人物。

### 分层项目统一入口

已完成粗剪和分层设计后运行 python3 scripts/run_project.py 项目.json 新输出目录。需要草稿时追加 --draft，复用上次动画可指定 --previous 上次导出子目录（含 render-index.json）。默认只出预览。输入文件和脚本不变时，用同一路径重试，自动校验预览指纹、时长和音频。修改素材、项目、脚本后使用新输出目录。一次只运行一个任务到同一目录。
读取 run.json 的 status 和 attempts。blocked 需查看失败环节，preview_pass 只代表预览技术检查，technical_pass 代表预览和草稿结构技术检查。两者均需另核视觉效果和剪映实机结果。

从本目录运行，需要 FFmpeg 和 Python。仅转写需要 faster-whisper 与本地模型。
运行 python scripts/transcribe.py 原片 模型目录 新转写.json，核对原音再决定切点。
复制 example.json 为项目版本，source 相对项目文件，start 和 duration 为源片秒数，特效时间相对输出。当前仅支持示例中的两个色块。
运行 python scripts/cut.py render 项目.json 新输出.mp4，再运行 python scripts/cut.py check 项目.json 新输出.mp4。
局部删除时另存项目版本，移除对应 effects 条目并另存输出，保留前版。检查只抽查色块，不代表审美、语义或剪映验收通过。缺失能力明确报告。

对已有粗剪执行分层包装时使用 python scripts/layers.py 项目.json 新输出.mp4。项目示例 {"source":"speaker.mp4","duration":21.975,"font":"font.otf","layers":{"subs":"sub.srt","title":"intro.ass","steps":"cards.ass"}}。字体、字幕和素材路径相对项目文件，中文示例使用 Source Han Sans SC Heavy。删除图层后另存 JSON 并重新渲染。仅 WorkBuddy 测试素材适用 python tests/check_layers.py 完整版.mp4 去标题版.mp4。仍需抽帧核对字形。

实验性 Mac 草稿导出仅支持 30fps 预剪素材。运行 python scripts/export.py 项目.json 不存在的新目录。沿用分层项目，font 指定本地 OTF，split 数组列出需要按每条 Dialogue 分轨的 ASS 图层名。输出 draft 子目录，不自动安装。仅 WorkBuddy 22 秒用例运行 python tests/check_draft.py 草稿目录。结构通过不能代替实际剪映删除、保存和重开测试。草稿包含完整源素材及本地路径，勿公开。

### 独立动画标题

对 720×1520 的口播，用 python3 scripts/motion.py hf.mp4 title.mov 720 1520 40 90 将无声 30fps 的标题放在 (40,90)。动画矩形内保留原背景，矩形外透明。替换项目 layers.title 为 title.mov，可设置 starts 为 {"title":0}（秒）。多个 MOV 按项目顺序叠在字幕和 ASS 上方。确保动画不遮字幕、时长不越界。
用 python3 scripts/edit_layers.py 项目.json 去掉开头标题 新项目.json 删除整层，原件保留。也支持“删除步骤卡片”。用 layers.py 分别渲染两版，核对动画时段、其他卡片与音频，再用 export.py 输出新草稿。打开剪映后另测删除、保存和重开。

### 局部修改和回退

用 layers 中的键作为唯一图层编号。给项目增加 "locked":["subs"] 可阻止 edit_layers.py 删除字幕。用 python3 scripts/edit_layers.py 原项目.json '删除图层 #design' 新项目.json 精确删除一层。修改文字时将对应 ASS 另存，并在新项目里仅替换该图层路径。旧项目和素材保留用于回退。
运行 python3 scripts/export.py 新项目.json 新输出目录 上次输出目录 可复用未变化的 ASS 动画。首次导出省略最后一个参数。每次导出到新目录，检查 render-index.json 的 reused 和 labels，并运行 python3 scripts/audit_draft.py 新输出目录/draft。复用限当前电脑与相同字体环境。预览 MP4 仍整片渲染。
用 python3 scripts/copy_draft.py 原草稿目录 全新副本目录 生成独立编号的测试副本。不会注册到剪映项目列表。用 python3 tests/check_copy.py 原草稿目录 全新副本目录 核对副本。

### 单原片逐句审阅

使用带有 duration 和 segments（id、start、end、text）的转写，按 id 关联审阅表，禁止根据数组位置推断句号。审阅表包含 sources（id、source）和 decisions（source_id、segment、category、group、reason），每句只能选保留、重复表达或失败重录。计划 clips 含 source、in、out，单位为原片秒。
运行 python3 scripts/review_cuts.py 转写.json 审阅.json 计划.json 新报告.json。返回 1 时先修复时间线或输入，返回 2 时复查 needs_semantic_check 中的原句及上下文，优先核对 priority 标出的差异。compare_id 只提供相似文本线索。返回 0 也需核听切点和语气，不代表原片音画已验收。

### 从已审阅决策生成粗剪

transcribe.py 输出含原片 SHA-256、时长和带词级时间的 segments。旧版列表不能直接传入。用 python3 scripts/rough.py 转写.json 审阅.json 新目录 生成 plan.json、rough.mp4、rough.srt。审阅表 sources[0].source 使用原片绝对路径。保留相邻句之间不超过 0.42 秒的自然停顿，其余切点两侧各留最多 0.1 秒，不能进入被删句。文字不同的删句需先核对语义，在对应决策填写 semantic_checked 为 true 和 evidence 说明依据，未核实时禁止填写。不得按相似度直接删除。程序检查原片指纹、逐句映射、音视频总时长，仍须核听各处衔接。若输出失败，保留现场并使用新目录重试。

### 可选术语校对

有同一素材、同一时间轴的已核对 SRT 时，在逐句审阅前运行 python3 scripts/correct_terms.py 原转写.json 校对表.json 参考.srt 新转写.json。校对表含 source_sha256 和 changes 数组，单项如 {"id":3,"from":"Cloud","to":"Claude"}。仅针对已确认的句子编号，禁止全局替换。按词时间查找对应字幕，缺少唯一依据时停止。新转写保留原词和词时间，替换词组沿用起止时间。没有可靠字幕时跳过这一步并列出待确认术语。

没有校对字幕时运行 python3 scripts/term_scan.py 转写.json 待听.json --terms 词表.json。词表示例 {"WorkBuddy":[],"剪映":["剪印"]}，中文须提供易错写法。省略 --terms 只列英文候选。用 python3 scripts/review_audio.py 原片 待听.json 新目录 输出按序号排列的短音频和 index.json。先核听，候选不得直接当作替换依据。

### 渲染前固定视觉验收点

对适合按色块检查的图层，在项目 JSON 中预先写 visual_checks 数组。每项包括唯一 id、box [左,上,宽,高]（像素）、rgb [红,绿,蓝]、tolerance（单通道误差）、samples 列表，每个采样点为 [秒,最少像素,最多像素]。至少覆盖出现前、中间和退出后，片头可从首帧开始。进度条可加 growth [起始样本下标,结束样本下标,最少新增像素]，下标从零开始。根据当前设计确定阈值，不复用其他主题的像素范围。
run_project.py 在导出前逐点核对，失败记录为 visual。只有 run.json 含 visual_samples 时才能报告这些指定采样点已验证。颜色覆盖检查不能确认字形、文案、审美或镜头语义，未覆盖项须另审。

白底上只有一张深色实心卡片时，motion.py 可追加 --dark-panel。它按行找深色卡片左右边界，保留内部白字，外侧透明。浅色或多张并排卡片不适用。入场、停留、退场时分别检查卡片外的空白区域，避开移动文字。测试时用未处理的白底版本对照，确认能拦截。

### 可选录屏

先核对录屏画面与口播对应，记录来源与可用时间，检查敏感信息和人物遮挡。没有对应素材时不得把示意图标成实录。
示例命令 python3 scripts/screen.py 录屏.mp4 demo.mov --canvas 720 1520 --box 40 250 640 360 --offset 12 --seconds 3。canvas 为主视频宽高，box 为左、上、宽、高。截取录屏第 12 到 15 秒，静音并按原比例居中，透明画布为 30fps。检查素材方向、色彩和像素比例，非方形像素需预先转正。
在项目 layers 增加 "screen":"demo.mov"，在 starts 增加 "screen":20 表示成片第 20 秒开始，不能超过主片结尾。导出时自动拆为独立副轨。用“删除图层 #screen”另存无录屏版本。

### 按已审阅的字幕匹配录屏

用 python3 scripts/match_screen.py 分层项目.json 选段.json 新目录，生成 project.json、独立 MOV 和 evidence.json。录屏路径相对选段文件，source_sha256 为录屏文件摘要。示例结构如下。

```json
{"source":"demo.mp4","source_sha256":"填写实际摘要","layer":"screen","subtitle_layer":"subs","cue_ids":[4],"quote":"导入剪映","terms":["导入","剪映"],"box":[40,250,640,360],"events":[{"in":2,"out":6,"description":"点击导入剪映","approved_quote":"导入剪映","approved":false,"privacy_checked":false}]}
```

必须看过画面、确认支持对应原句并检查隐私后，才可将两项状态改成 true。多句字幕按序连接，不加分隔符。脚本只核对标注、时间和原句，不自动理解视频，也不能替代隐私检查。

### 观众问题和节奏复核

分层项目可加 pacing。先写观众此刻最需要知道什么，再选对应字幕编号和特效时段。同一组连续出现的卡片共用 group。以下阈值仅为样例，按受众和语速调整。

```json
{"subs":"subs","limits":{"min_seconds":0.7,"units_per_second":9,"max_lead":0.8,"max_delay":0.5,"max_groups":1},"beats":[{"id":"title","layer":"title","group":"hook","start":0,"end":3,"cue":1,"question":"这次解决什么问题？"}]}
```

id 匹配导出编号，MOV 用图层键，ASS 用图层键加 -1、-2 等。视觉检查也写 layer，以便删除图层时同步移除检查项。单独运行 python3 scripts/pacing.py 项目.json 新报告.json 或查看统一入口 run.json 的 pacing.flags。英文和数字连续串各按一个阅读单位估算。阅读速度、提前量、多个信息组同时出现仅作提醒，须结合语义审阅。导出缺少指定轨道或偏离计划超过一帧则拦截。

### 口播与录屏分区

已确认两段素材对应时可运行 python3 scripts/layout.py 口播.mp4 录屏.mp4 同时间轴.srt 字体.otf 新目录 1280 720 --seconds 5。换成 720 1280 为竖屏，--offset 指定录屏起点，口播从头取。生成的 project.json 交给 run_project.py。横屏左右分区，竖屏上下分区。保留原始素材用于重新排版，口播位置已渲染在底片上。录屏与字幕各自独立。检查长句换行、遮挡和实际剪映显示。

对可用颜色验证删除效果的检查项，设置 layer 和 absence_max。后者是无特效底片中目标颜色允许的最大像素数，须低于出现时的最小值。删除图层时，原正向采样点会转为缺失检查，结果见 run.json 的 visual_samples 中 absent- 开头的项。底片与动画颜色无法区分时，不使用这一阈值，另做前后画面对照。

审阅表可显式设置 speed（0.5 至 2，默认 1）、volume（非负线性增益，默认 1）、gap_threshold（秒）和 breath_side（秒）。相邻录次的短间隙最多各占一半。变速时仅自动调整粗剪字幕，包装和录屏须按新时间轴重新设计。逐段按 30fps 对齐，增益提高后需另听是否削波。指定 preserve_pauses 清单时当前会停止并提示复核。

### 重录候选

逐句审阅前运行 python3 scripts/retakes.py 转写.json 候选.json。exact 按 90 秒窗口找同文录次，preferred 参考前后连续表达，context 依次记录相邻连续句数及其后续句数。遇到残句、同分或证据不足会留空。preserve 提醒保留可能用于强调的短句连读。similar 只提示近似句和关键信息差异，不决定删除。须对照原声、语气和上下文后再写逐句审阅表，禁止直接将候选当作剪辑决策。
