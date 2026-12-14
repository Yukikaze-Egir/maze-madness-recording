# 安装 Maze Madness 录屏 Skill

## 环境

- 本流程已在 Windows x64、MuMu Android 12 和 Maze Madness 开发版上验证。接收方需要自行准备 MuMu、支持 Debug 跳关的游戏版本，以及可连接 MuMu 的 Android SDK Platform Tools（ADB）。游戏显示分辨率使用 1080 × 1920。
- 安装 Python 3.10 或更高版本。PowerShell 中用 `python -m pip install numpy Pillow imageio-ffmpeg` 安装脚本依赖。
- 如果系统已有 scrcpy，脚本会复用。Windows x64 上缺少 scrcpy 时，脚本首次录制会从官方发布下载指定版本并校验 SHA-256。也可以在录制命令中用 `--scrcpy` 指定已有程序的路径。

## 安装与使用

1. 将 ZIP 中的整个 `maze-madness-recording` 文件夹放入 `$CODEX_HOME/skills`。Windows 未设置 `CODEX_HOME` 时，使用 `%USERPROFILE%\.codex\skills`。确认目录结构为 `skills/maze-madness-recording/SKILL.md`。
2. 打开新的本机 Codex 会话，用下面这句话调用 Skill。

   > 用 $maze-madness-recording 录第 4 关，开局点错一次，消掉一支箭头后再点错一次，留一颗心通关。

3. 由 Codex 按 Skill 核对左上角的关卡号，规划并执行点击，导出带手指动画和游戏原声的 MP4。可在请求里指定其他关卡、操作和结尾。命令行用法见 [录屏操作与脚本](references/recording.md)。
