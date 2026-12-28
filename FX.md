# 26 项可移植特效

使用 Python 3.9+、Pillow 10+、支持 ProRes 与 libass 的 FFmpeg、ffprobe 和本地中文字体。沿用旧编号，以绘制代码重新实现。原网页模板、人物、截图、第三方脚本、字体和声音未随包分发。目标为 720×1280、30fps。每个视觉效果是一条独立 MOV，修改内部元素需改参数重渲染。

## 一次调用

在任务目录写入 fx.json，提供本地字体路径。独立调用的相对路径从配置文件所在目录计算。

```json
{"kind":"FX22","duration":2.5,"font":"font.otf","style":"blue-tech-v1","labels":{"text":"完成进度","value":72}}
```

运行 `python3 scripts/fx.py fx.json progress.mov`。完整剪辑走 [双库流程](DUAL_LIBRARY.md)，在 job.json 的 scenes 中写入以下对象。时间取自原速字幕，数字必须有原话依据。三套主题为 black-yellow-paper、white-minimal-v1、blue-tech-v1。样例中的值必须换成实际内容。

```json
{"kind":"FX22","start":1.2,"end":3.7,"labels":{"text":"完成进度","value":72}}
```

可按 FX 编号或 effects.json 的完整 name 调用。[参数实例](library/fx-examples.json) 列出全部字段，示意素材由下面的测试生成。带素材的参数在 job.json 中相对任务目录定位。输入图片支持 PNG、JPG、WebP，视频需先校正方向，默认从起点读取。image_offset、presenter_offset、cutout_offset 可指定源起点秒数。FX13、FX26 在整片流程用 presenter 为 @main 自动跟随主轨。视频须覆盖分镜，人物透明素材需包含全透明和不透明区域。

| 编号 | 表达用途 | 除 text 外的字段 |
|---|---|---|
| FX03 | 重点文字 | — |
| FX05 | 章节纸张擦入 | detail |
| FX06 | 胶片选段、收拢 | — |
| FX07 | 流程接力 | items、result |
| FX13 | 资料与人物小窗 | image、presenter |
| FX14 | 二选一 | items 两项、selected 从零开始 |
| FX15 | 输入提示词 | — |
| FX16 | 逐项确认 | items、button |
| FX17 | 等待与完成 | result |
| FX19 | 轻提示音 | 不用 text，单独放入 sounds |
| FX20 | 对象文字接力 | items |
| FX21 | 思考气泡 | — |
| FX22 | 百分比进度 | value |
| FX23 | 仪表盘 | value |
| FX24 | 波形剪接示意 | 示意波形，不能当成真实测量 |
| FX25 | 图钉截图 | image |
| FX26 | 左右交接 | image、presenter |
| FX27 | 人物描边出框 | cutout，需预先抠像 |
| FX28 | 人物身后字 | cutout，优先短词 |
| FX29 | 表情贴片 | — |
| FX30 | 双语字幕 | detail 为副行 |
| FX31 | 气泡揭开下一画面 | image 为目标画面，text 仅描述转场 |
| FX32 | 工具职责 | items、selected、detail |
| FX33 | 卡通角色 | detail |
| FX34 | 局部放大归位 | image、roi 为归一化左、上、宽、高 |
| FX35 | 来源卡逐张切换 | items 为来源、detail 为共同结论 |

items 默认 2–3 项。FX19 是程序生成的 180ms 提示音。独立渲染配置为 `{"kind":"FX19"}`，输出使用 .wav。整片 job.json 顶层添加 `"sounds":[{"kind":"FX19","start":2.2}]`，将生成独立音轨和混音预览。涉及截图、人物或比例的素材缺失时，先补素材或改变表达，不伪造数据。

## 复测

运行 `python3 tests/fx_portable.py 字体.otf 新目录`，生成演示素材、25 个 MOV、1 个 WAV、gallery.jpg、passed.json。检查解码帧数、透明区域、动态差异、音频和三套主题的抽帧。另运行 `python3 -m unittest discover -s tests`。这些检查不替代口播语义、人物遮挡和剪映实机审阅。
