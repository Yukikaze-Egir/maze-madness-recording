# 安装 Maze Madness 录屏 Skill

## 环境

- 本流程已在 Windows x64、MuMu Android 12 和 Maze Madness 开发版上验证。接收方需要自行准备 MuMu、支持 Debug 跳关的游戏版本，以及可连接 MuMu 的 Android SDK Platform Tools（ADB）。游戏显示分辨率使用 1080 × 1920。
- 安装 Python 3.10 或更高版本。PowerShell 中用 `python -m pip install numpy Pillow imageio-ffmpeg` 安装脚本依赖。
- 如果系统已有 scrcpy，脚本会复用。Windows x64 上缺少 scrcpy 时，脚本首次录制会从官方发布下载指定版本并校验 SHA-256。也可以在录制命令中用 `--scrcpy` 指定已有程序的路径。

## 安装与使用

1. 将 ZIP 中的整个 `maze-madness-recording` 文件夹放入 `$CODEX_HOME/skills`。Windows 未设置 `CODEX_HOME` 时，使用 `%USERPROFILE%\.codex\skills`。确认目录结构为 `skills/maze-madness-recording/SKILL.md`。
2. 打开新的本机 Codex 会话，用下面这句话调用 Skill。

   > 用 $maze-madness-recording 录第 545 关，按默认节奏和随机误点流程，完成的视频输出到 D:\MazeRecordings。

3. 由 Codex 按 Skill 核对左上角的关卡号，规划并执行点击，导出带手指动画和游戏原声的 MP4。可在请求里指定其他关卡、操作和结尾。命令行用法见 [录屏操作与脚本](references/recording.md)。

## 默认行为与更新

- Debug 入口位于右下角 `!`。跳关前后都核对左上角关卡号，未开启 Debug 时从设置版本号入口输入 `2580`。
- 默认逐关随机选择一颗心至满心的通关剩余心数，按实际棋盘安排误点。白色激活箭头等待自动消除。
- 默认点击间隔由前段约 0.625 秒加快到中段约 0.45 秒、后段约 0.31–0.40 秒，保留必要的动画等待。
- 默认使用约 175 px 手图，先移动到位，再按实际响应帧执行点击动画。
- 默认遮挡底部灯泡、`#` 和 Debug `!`，保留顶部 UI 与游戏原声，输出 1080 × 1920、60 fps MP4。

通过 Git 安装且工作区干净时，可在 Skill 目录执行 `git pull --ff-only` 更新。通过分发 ZIP 安装时，先备份自己的修改，再用包内文件更新同名 Skill 目录。打开新的 Codex 会话加载更新。
