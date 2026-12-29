# 双库剪辑 · 本地候选版

[新版自动选效与审阅](SEMANTIC.md) · 默认省略 scenes，只需粗剪清单、原始转写和字体。已有分镜可继续显式传入。

支持 9:16 单机位原片，输出 720×1280、30fps。需要 Python 3.9+、Pillow 10+、FFmpeg 和 ffprobe。使用支持 libass、libx264、ProRes 和 AAC 的版本。准备本地中文字体，推荐思源黑体 Heavy。请勿把用户原片、个人路径或字体打包上传。

## 使用方法

1. 按 SKILL.md 完成转写、重录比较和粗剪，保留未经改写的原始转写。先运行 `python3 scripts/preflight63.py rough/plan.json transcript.json`。按原片时间核听疑似重录，调整真实切口。将口播按短语和词级时间戳切成非重叠字幕，保留数字和否定词。如果有意重复，请核听并走人工复核流程，不能篡改转写来绕过检查。
2. 执行模型在任务目录创建 job.json。各文件相对 job.json 定位，原片相对 plan.json 定位。分镜起止使用粗剪后原速秒数。以下示例只用于字幕确实在相应时段表达验收矛盾的情况。

```json
{
  "plan":"rough/plan.json",
  "raw":"transcript.json",
  "font":"font.otf",
  "style":"blue-tech-v1",
  "scenes":[
    {"kind":"验收矛盾","start":10.3,"end":15.74,
     "labels":{"title":"系统验收单","result":"有误","decision":"PASS"}}
  ]
}
```

3. 阅读 library/example-scenes.json 了解七类参数。根据实际口播重写所有字段与时间，禁止照搬案例。时间累积支持 1 至 14 日，比例反问使用字幕中出现的整数百分比，工具分工包含两组名称、版本、职责，资源耗尽若没有恢复语义，recovery 传空字符串。可指定 latin 字体文件。不填 style 沿用原样片配色。可选 black-yellow-paper、blue-tech-v1、white-minimal-v1。部分组件只改变配色，验收单额外应用容器和阴影。routes.json 保留七种组合。另可直接调用 [26 项基础特效](FX.md)，由 scripts/fx.py 实现。历史目录的风格批准状态与本次技术验证分开记录。
4. 运行 `python3 scripts/update.py run job.json 新目录`。目录必须不存在。已有副轨的清单只有在明确重建全部动画时才设 rebuild_overlays 为 true，原目录保持不变。不要将相同副轨再次叠加。字幕超过 4 秒或 22 个非空白字符、整段保留连续重复短语、百分比失配、连续三次相同表现形式、没有字幕依据或预览缺层等情况会阻断。检查是启发式的，不能判定所有语音与画面错误。
5. 检查原速 master.mp4、独立 MOV、visibility.json、delivery.mp4、delivery 草稿和 report.json。只有报告生成才表示流程技术完成。核对标题位置、人脸、语气、字幕、音量和图解，再按 SKILL.md 复制到新的剪映草稿目录。单个 MOV 的内部图形需改 labels 重渲染。复制前不要移动草稿目录。提速、增益只能执行一次。

## 回归

- python3 -m unittest discover -s tests -p 'test_*.py'
- python3 tests/portable.py 运行原分层引擎的独立合成测试。
- python3 tests/style_matrix.py job.json matrix.png 在本机字体下检查七种动画和三套主题。
- python3 tests/compare63.py 原样片目录 对照.png 需要原始 art.py 和原字体，只供维护者校验。
- 跨模型测试使用同一原片和提示词，分别保存模型生成的原速清单和分镜。独立运行 produce.py，比较字幕问题、重复片段、效果选择、实际可见性和人工复核结果。复用同一分镜只验证渲染一致性。
