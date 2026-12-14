# 录屏操作与脚本

## 进入目标关卡

- 在当前 MuMu 实例上运行 `python <技能目录>/scripts/maze_record.py frame <截图路径>`。有多台可用设备时传 `--serial` 指定已核对的 MuMu 实例。开发版本的应用包名为 `com.arrow.madness.games.arrows.escape.puzzle.game`。脚本默认使用 PATH 上的 ADB 或 Windows 本地 Android SDK，支持 `--adb`。
- 查看截图左上角的 `Lv.`。关卡不符时，快速连点画面左上角叹号。已验证版本可执行 `adb -s <serial> shell 'for i in 1 2 3 4 5; do input tap 42 32; done'`。收到 Console 时打开左上角菜单，选择 Options，再选「关卡」。用「获取当前关卡」刷新显示编号和资源信息，再用编号左右键选目标，按「切换关卡」。按钮宽度可能因内容变化，操作前以当前截图定位。关闭 Debug 面板，重新截图核对左上角编号、棋盘和心数。若 Debug 入口未启用，通过游戏设置页连点版本号打开开发开关，按项目提供的方式启用。
- 截图使用 1080 × 1920 的实际输入坐标。若预览缩小到 540 × 960，记录前把点击坐标乘以 2。主动点击以箭头头部为目标。观察整条路径和移除后产生的连锁反应。对于故意点错的箭头，记下它的挡路箭头并留出启动时间。若改变棋盘的操作还有疑问，排演确认后用 Debug 重新进入目标关卡。

## 实录与对齐

在任务专用临时目录写 `plan.json`。每项包含实际像素坐标和录屏启动后的秒数，时间从第一项开始递增。`lead` 是可选的到位提前量，单位为秒。此例仅展示格式。

```json
{
  "level": 4,
  "clicks": [
    {"x": 460, "y": 684, "at": 3.0},
    {"x": 370, "y": 552, "at": 4.32, "lead": 0.15}
  ]
}
```

```powershell
$runner = '<技能目录>/scripts/maze_record.py'
python $runner capture plan.json take.mp4 events.json
python $runner align take.mp4 events.json contacts.json
python $runner render take.mp4 contacts.json final.mp4 --review review.png
```

- `capture` 执行计划并写实际 ADB 命令的时间。默认给最后一次点击留约 4 秒结尾，镜头需要更长时可加 `--tail SECONDS`。脚本从录屏启动时开始计时。`--scrcpy` 可指定现有可执行文件，脚本也会用本地安装或缓存。Windows x64 缺少 scrcpy 时脚本会从官方发布下载固定版本并核对 SHA-256。需要可用的 Python 和 `numpy`、`Pillow`、`imageio-ffmpeg`（例如 `python -m pip install numpy Pillow imageio-ffmpeg`）。
- `align` 按局部画面变化找游戏首次反应帧，并输出预览图 `contacts.png`，每个点击有触发前和触发时的两帧。检查预览并对照原片，特别留意相邻箭头运动、白色箭头自动消除和碰撞扣心。低置信度项的 `frame` 为 `null`，可根据原片填写正确的 60 fps 帧号。确认白色箭头只有首次实际点错时有点击事件。对于点空处等刻意不触发画面变化的动作，以真实 ADB 时间结合本次录制的已确认帧校准，再检查画面。
- `render` 使用确认后的触发帧，按相邻点击的距离和间隔分配移动和到位停顿。默认使用随附的透明手图。需要替换时传 `--hand <PNG>` 与 `--tip X Y`，指尖坐标以原图左上角为原点。默认从实录的 1 秒处开始，保留结算动作直至最后一次点击后 3.1 秒。可传 `--start SECONDS`、`--end SECONDS` 适配镜头要求。默认保留录到的原声，原声偏小且测得有效信号时统一补偿增益。成片和 `--review` 单独指定路径。复核输出中的 `Well Done!`、用户指定的动作、心数和原声后，再清理本次临时文件。

## 第 4 关案例

仅当开场是三颗心、青蓝色箭头的同一棋盘，且用户要求开局间隔点错两次、留最后一颗心通关时，可复用 `level4-one-heart.json`。前两次故意点错分别在第 1 和第 3 下，中间消掉顶端横箭头。两支变白的箭头随后自动消除。整局 14 次实际点击。案例时间包含略加快的前段和已确认的后段节奏，实际触发以本次录屏逐帧检查为准。
