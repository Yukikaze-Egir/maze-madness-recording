# Maze Madness 自动录屏

给出关卡号和想拍的操作，让 Codex 在 MuMu 中实际游玩 Maze Madness，并导出带同步手指动画和游戏原声的竖屏视频。

这是一个可安装到本机 Codex 的 Skill，适合制作指定关卡的玩法演示、故意误点、剩余心数通关等片段。

## 能做什么

- **核对与跳转关卡** — 开录前读取截图，核对左上角 `Lv.` 编号。关卡不符时连续点击右下角 Debug `!`，切换后再次检查棋盘和心数。
- **随机误点与指定操作** — 默认从一颗心至本关满心之间随机抽取通关剩余心数，据此安排误点次数和位置。支持用户指定全程正确、间隔误点或留一颗心通关。
- **正确处理白色箭头** — 箭头受阻后变白并进入激活状态，挡路箭头移开后会自行消除，后续无需重复点击。
- **同步手指动画** — 手指先移动到目标并短暂停留，再在游戏响应帧按下和抬起，使用弧线移动与变速节奏。
- **加速操作节奏** — 前段默认约每 0.625 秒、中段约每 0.45 秒、后段约每 0.31–0.40 秒点击一次，结合移动距离加入变速和短暂停顿，为必要的消除动画留出时间。
- **遮挡底部 UI** — 成片默认遮挡左下灯泡、右下 `#` 和 Debug `!`，顶部关卡号和心数完整显示。遮罩先于手指合成。
- **保留游戏原声** — 通过 scrcpy 同步采集游戏画面和 Android 输出音频，对音量偏小的原声进行增益补偿。

默认输出为 **1080 × 1920、60 fps、H.264 视频与 AAC 音频的 MP4**。默认使用随附手图，可见高度约 **175 px**，支持替换图片与指定指尖坐标。

每关独立抽取剩余心数，满心结果对应零次误点。实际录制会检查扣心及箭头激活状态，保证至少一颗心通关。用户当次指定的操作、节奏和显示要求优先于默认值。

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

脚本会优先使用 PATH 中的 ADB 或 Windows 本地 Android SDK。已有 scrcpy 时优先复用。Windows x64 缺少 scrcpy 时，会从官方发布下载固定版本并验证 SHA-256。首次下载需要网络连接。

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

也可使用分发 ZIP，直接将其中的 `maze-madness-recording` 文件夹放进同一技能目录。使用 GitHub 的 **Code → Download ZIP** 时，解压后将目录改名为 `maze-madness-recording`。最终结构应为 `skills/maze-madness-recording/SKILL.md`。

如果该目录已经安装过此 Skill，请先检查已有内容，再决定更新方式。完成安装后，打开新的 Codex 会话使用。

### 3. 给出录制要求

```text
用 $maze-madness-recording 按顺序录制 545、494、495、582、580。
按默认节奏和随机误点流程执行，复用默认手指。
完成的视频输出到 D:\MazeRecordings。
```

也可以换成其他关卡和操作。

```text
用 $maze-madness-recording 录第 4 关。
开局点错一次，消掉一支箭头后再点错一次，留最后一颗心通关。
完成后保留结算画面和游戏原声。
```

Codex 会查看当前画面、核对目标关卡、规划操作、实录并检查结果。其他关卡的点击顺序需要按实际棋盘确定。

## 录制流程

1. 截图核对左上角关卡号，必要时连续点击右下角 `!` 进入 Debug 跳关。
2. 确认起始心数和棋盘，按默认规则抽取剩余心数，或应用用户指定的动作。
3. 规划加速点击和误点，记录白色激活状态，依据实际退出动画更新后续操作。
4. 用 scrcpy 录制画面与原声，通过 ADB 同点按下 60 ms，并记录实际输入时间。
5. 从实录中定位真实响应帧，校准媒体时间轴偏移，检查手指到位与按下预览。
6. 遮挡底部 UI，合成手指曲线移动、到位停顿、按下和抬起动画。
7. 核对扣心、自动消除、末步衔接、真实通关结算、音轨和全片解码，确认本次后台任务退出。

未出现 Debug 入口时，可在设置中连续点击版本号，输入开发密码 `2580` 开启。重启后入口位置可能复位，需截图核对并拖回右下角。详细位置和切关操作见[录屏操作与脚本](references/recording.md)。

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

录制启动日志与媒体时间轴可能存在偏移。检查实际画面后，可用 `--offset` 调整响应搜索窗口，单位为秒。以下偏移数值仅为示例，每段原片需单独核对。

```powershell
python scripts/maze_record.py align take.mp4 events.json contacts.json --offset -0.35
```

边界命中或未确认响应会标为 `null`，需要逐帧确认后才可合成。底部遮挡默认开启，用户要求显示底部 UI 时可关闭。

```powershell
python scripts/maze_record.py render take.mp4 contacts.json final.mp4 --no-mask-bottom-ui
```

节奏和随机误点在 Codex 规划点击时安排，`capture` 执行给定计划。自动检测响应后仍需检查实际画面，尤其是邻近箭头运动、白色箭头自动消除和末步衔接。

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

2026 年 12 月 14 日完成以下五关实录，均保留顶部 UI、遮挡底部控件、同步手指动画与游戏原声，并通过完整解码与关键画面检查。

| 关卡 | 成片时长 | 通关剩余心数 |
| --- | --- | --- |
| 545 | 31.2 秒 | 2 |
| 494 | 49.2 秒 | 1 |
| 495 | 50.0 秒 | 2 |
| 582 | 39.1 秒 | 2 |
| 580 | 67.5 秒 | 3 |

这组结果用于说明已验证的行为。后续录制按每关初始心数重新抽取误点目标，并核对真实结果。

历史第 4 关案例在 Maze Madness **2.4.0 DEBUG（26111977）** 上完成，开局间隔误点两次、剩一颗心通关，共 14 次实际输入，两支白色箭头自动消除。案例 JSON 保留当时的固定动作和节奏。

第 4 关示例仅适用于起始棋盘一致、三颗心且操作目标一致的情况。新的默认录制按当前加速节奏规划。不同关卡或版本需要重新查看棋盘，核对右下角入口、底部遮挡边界和背景采样位置。
