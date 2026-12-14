# Maze Madness 自动录屏

给出关卡号和想拍的操作，让 Codex 在 MuMu 中实际游玩 Maze Madness，并导出带同步手指动画和游戏原声的竖屏视频。

这是一个可安装到本机 Codex 的 Skill，适合制作指定关卡的玩法演示、故意误点、剩余心数通关等片段。

## 能做什么

- **核对与跳转关卡** — 开录前读取截图，核对左上角 `Lv.` 编号。关卡不符时通过 Debug 面板跳转，再次检查棋盘和心数。
- **按要求操作** — 根据实际棋盘规划点击顺序，支持开局间隔误点、留一颗心通关等要求。
- **正确处理白色箭头** — 箭头受阻后变白并进入激活状态，挡路箭头移开后会自行消除，后续无需重复点击。
- **同步手指动画** — 手指先移动到目标并短暂停留，再在游戏响应帧按下和抬起，使用弧线移动与变速节奏。
- **逐步加快操作** — 前段默认约每 0.9–1.5 秒点击一次，后段约每 0.50–0.67 秒点击一次，并为必要的消除动画留出时间。
- **保留游戏原声** — 通过 scrcpy 同步采集游戏画面和 Android 输出音频，对音量偏小的原声进行增益补偿。

默认输出为 **1080 × 1920、60 fps、H.264 视频与 AAC 音频的 MP4**。默认使用随附手图，可见高度约 **175 px**，支持替换图片与指定指尖坐标。

## 快速开始

### 1. 准备环境

当前已验证的环境为 **Windows x64 + MuMu Android 12**。

| 组件 | 要求 |
| --- | --- |
| Codex | 支持本机 Skill、运行命令和查看截图 |
| MuMu | 已安装 Maze Madness 开发版本，能够使用 Debug 跳关 |
| 游戏显示区 | 1080 × 1920 |
| ADB | 来自 Android SDK Platform Tools，可连接目标 MuMu 实例 |
| Python | 3.10 或以上 |
| Python 依赖 | `numpy`、`Pillow`、`imageio-ffmpeg` |
| scrcpy | 支持同时录制视频与 Android 输出音频 |

安装 Python 依赖。

```powershell
python -m pip install numpy Pillow imageio-ffmpeg
```

脚本会优先使用 PATH 中的 ADB 或 Windows 本地 Android SDK。已有 scrcpy 时优先复用；Windows x64 缺少 scrcpy 时，会从官方发布下载固定版本并验证 SHA-256。首次下载需要网络连接。

### 2. 安装 Skill

在 PowerShell 中执行以下命令，将仓库放入 Codex 的技能目录。

```powershell
$skillRoot = if ($env:CODEX_HOME) {
    Join-Path $env:CODEX_HOME 'skills'
} else {
    Join-Path $env:USERPROFILE '.codex/skills'
}

New-Item -ItemType Directory -Path $skillRoot -Force | Out-Null
git clone https://github.com/Yukikaze-Egir/maze-madness-recording.git (Join-Path $skillRoot 'maze-madness-recording')
```

也可在 GitHub 选择 **Code → Download ZIP**，解压后将目录命名为 `maze-madness-recording`，放进同一技能目录。最终结构应为 `skills/maze-madness-recording/SKILL.md`。

如果该目录已经安装过此 Skill，请先检查已有内容，再决定更新方式。完成安装后，打开新的 Codex 会话使用。

### 3. 给出录制要求

```text
用 $maze-madness-recording 录第 4 关。
开局点错一次，消掉一支箭头后再点错一次，留最后一颗心通关。
手指先到位再点击，前期有观察停顿，后期连续点击，保留游戏原声。
```

也可以换成其他关卡和操作。

```text
用 $maze-madness-recording 录第 12 关，全程正确通关。
前段稍慢，后段加快，完成后保留结算画面和游戏原声。
```

Codex 会查看当前画面、核对目标关卡、规划操作、实录并检查结果。其他关卡的点击顺序需要按实际棋盘确定。

## 录制流程

1. 截图核对左上角关卡号，必要时通过 Debug 切换关卡。
2. 确认起始心数、棋盘与用户希望展示的动作。
3. 规划实际点击，标记受阻后会自动消除的白色箭头。
4. 用 scrcpy 录制画面与原声，同时通过 ADB 执行点击并记录时间。
5. 从实录中定位每次点击的画面响应帧，并检查局部预览。
6. 合成手指移动、到位停顿、按下和抬起动画。
7. 核对扣心、自动消除、结尾状态、音轨和视频解码结果。

## 脚本入口

通常由 Codex 根据 Skill 操作。需要手动运行时，可使用下面四个命令。

```powershell
python scripts/maze_record.py frame current.png
python scripts/maze_record.py capture plan.json take.mp4 events.json
python scripts/maze_record.py align take.mp4 events.json contacts.json
python scripts/maze_record.py render take.mp4 contacts.json final.mp4 --review review.png
```

多台设备同时连接时，将 `--serial <设备编号>` 放在子命令之前。`--adb` 同样是全局参数。

```powershell
python scripts/maze_record.py --serial emulator-5554 frame current.png
```

点击计划格式、替换手图、指尖坐标、剪辑范围和音频处理方式见 [录屏操作与脚本](references/recording.md)。

## 文件说明

| 文件 | 用途 |
| --- | --- |
| [SKILL.md](SKILL.md) | Codex 使用的任务流程与约束 |
| [INSTALL.md](INSTALL.md) | 安装和环境说明 |
| [scripts/maze_record.py](scripts/maze_record.py) | 截图、录制、对齐与合成脚本 |
| [references/recording.md](references/recording.md) | Debug 操作与详细命令用法 |
| [references/level4-one-heart.json](references/level4-one-heart.json) | 第 4 关两次误点、剩一颗心通关的示例计划 |
| [assets/hand.png](assets/hand.png) | 默认透明手部素材 |
| [agents/openai.yaml](agents/openai.yaml) | Skill 显示名称与默认提示语 |

## 已验证范围

已在 Maze Madness **2.4.0 DEBUG（26111977）** 的第 4 关完成端到端实测。

- 核对关卡并通过 Debug 切换。
- 开局间隔误点两次，剩一颗心通关。
- 全局 14 次实际点击，两支白色箭头自动消除。
- 手指先到位再点击，前段观察、后段加快。
- 同步录制游戏原声，输出 1080 × 1920、60 fps MP4。
- 检查最终音视频可完整解码。

第 4 关示例仅适用于起始棋盘一致、三颗心且操作目标一致的情况。不同关卡或版本需要重新查看棋盘并规划，自动定位出的响应帧也需要结合预览复核。
