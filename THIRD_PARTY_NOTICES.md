# 代码来源与打包范围

scripts/draft_writer.py 改编自 awang-editing 提交 8a188b07b875c3ec4af9d0bd77ee37ce4ac15f64 的 src/awang_editing/core.py。保留 Apache-2.0 标识和修改说明，附原许可文本 LICENSE。变更包括拆出环境检查、移除安装器、复制用户指定字体及调整字幕样式。

本项目以 Apache-2.0 发布。发布包仅含清单指定的代码、文档和配置。

Python、FFmpeg、ffprobe、faster-whisper、模型权重、字体、HyperFrames、浏览器和剪映须由使用环境提供。包内不含上述程序、模型、字体、用户素材、草稿或第三方特效。HyperFrames 可在外部生成动画，工程只接收其渲染结果。

语义目录 ai-information-v1.json 沿用 awang-editing 的 Apache-2.0 版本。decision.json 提取并扩展了 mechanisms、forms、compositions 与 design_gate 的规则。information.py 保留原校验与审阅约束，修改了导入、目录及证据适配。
