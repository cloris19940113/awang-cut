# V3 一致剪辑

在仓库根目录运行。需要 Python 3.9+、Pillow、FFmpeg、ffprobe，本地识别另需 faster-whisper、NumPy 和已下载的中文识别模型。自动更新依然需要主动开启。两端使用同一引擎、源文件、识别模型、字体、主题和工具版本。首次测试请使用短样本。

准备 job.json，路径相对该文件。

```json
{"source":"input.mp4","model":"models/small","font":"font.otf","style":"blue-tech-v1"}
```

```sh
python3 -B scripts/update.py run job.json take01
```

每次选择新输出名。程序先解码为单声道 16 kHz 音频，在 CPU 上离线识别，再根据词时间、重启和重复生成原速主轨。核听 rough-plan.json 的 cut_review 和切口。保留疑难句，语速异常、空动效或不可靠时间戳等需复核。空动效会生成同名 .review.json 并停止。禁止把未审片标成通过。原片需正向 9:16、恒帧率 SDR。HDR、旋转或疑似变帧率应先制作完整工作副本，保留原片。草稿引用工作副本时只可拉取副本范围。

若识别和渲染使用独立环境，先用识别环境运行以下命令，再在 job.json 将 model 换成 "raw":"raw.json"，保留 source，在渲染环境运行上面的 run。已核对时间轴可以用 plan 替代 source，同时提供 raw，此时粗剪已外部确定。

```sh
python3 -B scripts/transcribe.py input.mp4 models/small raw.json
```

## 模型边界

基础动效只读字幕。可选 hints 仅补充原文中的对象，例如 {"range":[2,2],"items":["文件","团队"]}，放在 hints 数组内，编号从 1 开始。只能在预先选定的完整空段中加入转移、触发、筛选或分类动画。先按字幕确定位置，再读取建议。未命中、否定、不足 1.2 秒、超限时保持基础版本。不会截断动画凑额度。

原速及 1.2 倍时间轴分别按 30 fps 计数。固定基础动效占 B 帧，所有预留位置合计 S 帧，要求 86S ≤ 14B。两端基础计划相同且时段不重叠时，模型导致的动效轨差异不超过 S/(B+S)。分母取两端动效覆盖的并集。这是类别和时间的上界，不承诺像素、审美、转写或全流程误差。没有空间就不增强。

查看 execution.json 的版本、文件摘要和运行模式，decisions.json 的 budget.base、slots、used 及 review 目录。按 SEMANTIC.md 完成审片。若需要旧版自由提示、录屏证据或手工布局，显式传 manual_hints=true 或提供已核对的 plan 和 scenes。这类任务不适用上述上界。传入旧版自动任务前请核实模式，旧安装的自动更新只替换引擎，入口说明和本地脚本需要单独更新。

## 回归

运行 python3 -B -m unittest discover -s tests。比较两端输出时分别生成转写，记录粗剪保留区间对称差占并集的比例，再比较动效并集中类别或参数不同的帧。无动效不得计为零误差通过。逐条核听重录、否定及数字，播放关键动画检查复述、可读性和遮挡。导出结构校验和剪映实际打开、编辑、保存需分别记录。
