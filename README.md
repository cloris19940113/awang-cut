[V3 默认入口、14% 动效预算与回归](CONSISTENCY.md) · 新原片优先用 source 自动粗剪。下文的自由 hints 仅适用于显式 manual_hints 模式。

# awang-cut

[新版自动选效与审阅](SEMANTIC.md) · 默认省略 scenes，只需粗剪清单、原始转写和字体。已有分镜可继续显式传入。

### [首次授权更新、动作选效与剪映导入](UPDATES.md)

首次运行说明自动更新可选，用户明确同意后才执行 enable。新项目优先用 scripts/update.py run。先按 UPDATES.md 识别时间推进、地点筛选、待办提醒、订阅退款与四类生活图标。避免换编号重复展示文字。交付必须直接给出实际生成的导入脚本和说明链接，说明主轨原片余量、草稿所在位置和实机验证状态。未生成时说明原因。


**[26 项特效与调用示例](FX.md)** · [单机位竖屏使用说明](DUAL_LIBRARY.md) · 此入口额外依赖 Pillow，原分层入口保持兼容。

在本地剪辑口播视频，生成预览，按需导出实验性 Mac 剪映草稿。

## 安装和更新

在 GitHub 仓库页面点击 Code，复制 HTTPS 地址。在终端输入 `git clone`，空一格粘贴地址并回车。进入 `awang-cut` 目录运行下面的检查。以后在该目录执行 `git pull --ff-only` 获取新版。请把个人素材和输出放在仓库外。

支持 SKILL.md 的助手可以加载整个目录。在 Codex 中可将仓库克隆到 `~/.agents/skills/awang-cut`，重新打开会话后调用 `$awang-cut`。也可以直接在仓库中请助手阅读 SKILL.md，按以下要求试剪。

> 用 awang-cut 剪这条口播。先比较重录，保留完整表达。根据语气设计花字，穿插整屏图解。先给我样片，暂不写入剪映。

默认交付使用 1.2 倍速、音量 +7.5 dB，可在需求中指定其他设置。预览有限幅，剪映草稿保留可调增益，导出前请检查音量。动画可整段移动或删除，内部图形未拆分。剪映写入取决于本机权限和版本，尚未完成跨版本实测。

代码采用 [Apache 2.0](LICENSE)，可免费使用、修改和商用。模型服务可能单独收费。字体、模型和剪映另行准备，详见 [来源说明](THIRD_PARTY_NOTICES.md)。使用联网助手前请确认其素材处理方式。

## 运行检查

准备 Python 3.9 或更新版、ffmpeg 和 ffprobe。把三个程序放入 PATH。转写另需安装 faster-whisper 并准备本地模型目录。已有分层项目可跳过转写。

- macOS 在终端运行 `./check.command`。
- Windows 在命令提示符运行 `check.cmd`。该入口尚未实机验证。
- 其他终端运行 `python3 -B scripts/doctor.py` 和 `python3 -B tests/portable.py`。

检查会在临时目录生成合成素材并重复渲染三次，比较解码画面。它不会安装软件或修改用户草稿。缺失项列在 missing 中。Windows 若只有 python 命令，以下示例把 python3 换成 python。

## 从已有粗剪开始

在项目文件所在目录准备 30fps 视频和同时间轴的 SRT。保存为 项目.json，按真实视频时长填写 duration（秒）。

```json
{"source":"口播.mp4","duration":20,"layers":{"subs":"字幕.srt"},"locked":["subs"]}
```

在本工程目录执行 `python3 -B scripts/run_project.py 项目.json 输出目录`。输出目录首次必须不存在。使用其他路径时给含空格的参数加双引号。

需要 Mac 草稿时，在项目中补充 font 指向本地 OTF 字体并追加 --draft。软件不会自动写入剪映。草稿含原始素材及本地路径，请勿公开分享。

原片转写、分段审阅、动画制作、局部修改和验收见 SKILL.md。当前仍需剪辑决策和视觉检查，不能把自检通过当作成片质量达标。
