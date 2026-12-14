import argparse
from collections import deque
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time
from urllib.request import urlopen
import zipfile

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

WIDTH, HEIGHT, FPS = 1080, 1920, 60
SKILL = Path(__file__).resolve().parents[1]
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SCRCPY_VERSION = '5.1'
SCRCPY_SHA256 = 'c605b06a5875f54dcceecc499dcee0eca0e3102ecfacf738660c12dbcbdc78d4'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def adb_for(args):
    sdk = Path(os.environ.get('LOCALAPPDATA', '')) / 'Android/Sdk/platform-tools/adb.exe'
    adb = args.adb or shutil.which('adb') or (str(sdk) if sdk.is_file() else None)
    if not adb:
        raise ValueError('找不到 ADB，请传入 --adb。')
    result = sp.check_output([adb, 'devices'], text=True)
    devices = re.findall(r'^([^\s]+)\s+device\s*$', result, re.M)
    if args.serial:
        if args.serial not in devices:
            raise ValueError(f'设备 {args.serial} 未连接。')
        return [adb, '-s', args.serial]
    if len(devices) != 1:
        raise ValueError('请连接 MuMu，并在存在多台设备时用 --serial 指定目标。')
    return [adb, '-s', devices[0]]


def make_frame(args):
    png = sp.check_output([*adb_for(args), 'exec-out', 'screencap', '-p'])
    if not png.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('ADB 没有返回有效的 PNG 截图。')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(png)


def find_scrcpy(explicit):
    if explicit or (installed := shutil.which('scrcpy')):
        return str(Path(explicit).resolve()) if explicit else installed
    if sys.platform != 'win32' or os.environ.get('PROCESSOR_ARCHITECTURE', '').upper() != 'AMD64':
        raise ValueError('请安装 scrcpy，或用 --scrcpy 指定路径。')
    name = f'scrcpy-win64-v{SCRCPY_VERSION}'
    cache = Path(os.environ['LOCALAPPDATA']) / 'MazeMadnessRecording' / 'tools'
    bundled = cache / name / 'scrcpy.exe'
    if bundled.is_file():
        return str(bundled)
    cache.mkdir(parents=True, exist_ok=True)
    url = f'https://github.com/Genymobile/scrcpy/releases/download/v{SCRCPY_VERSION}/{name}.zip'
    with urlopen(url, timeout=30) as download:
        payload = download.read()
    if hashlib.sha256(payload).hexdigest() != SCRCPY_SHA256:
        raise ValueError('scrcpy 下载文件的 SHA-256 校验失败。')
    with tempfile.TemporaryDirectory(dir=cache) as staging:
        archive = Path(staging) / f'{name}.zip'
        archive.write_bytes(payload)
        with zipfile.ZipFile(archive) as package:
            package.extractall(staging)
        try:
            (Path(staging) / name).rename(cache / name)
        except FileExistsError:
            if not bundled.is_file():
                raise
    return str(bundled)


def validate_clicks(clicks, time_key):
    if not isinstance(clicks, list) or not clicks:
        raise ValueError('点击计划不能为空。')
    prior = -1
    for click in clicks:
        x, y, when = click['x'], click['y'], click[time_key]
        if type(x) is not int or type(y) is not int or not (0 <= x < WIDTH and 0 <= y < HEIGHT):
            raise ValueError(f'点击坐标超出 {WIDTH} × {HEIGHT} 区域。')
        if not math.isfinite(when) or when < 0 or when <= prior:
            raise ValueError('点击时间必须有效并严格递增。')
        if 'lead' in click and (not math.isfinite(click['lead']) or click['lead'] <= 0):
            raise ValueError('提前到位时间必须为正数。')
        prior = when


def capture(args):
    plan = read_json(args.plan)
    clicks = plan['clicks']
    validate_clicks(clicks, 'at')
    if not math.isfinite(args.tail) or args.tail <= 0:
        raise ValueError('--tail 必须为正数。')
    adb = adb_for(args)
    size = sp.check_output([*adb, 'shell', 'wm', 'size'], text=True).strip().splitlines()[-1]
    if size.rsplit(':', 1)[-1].strip() != f'{WIDTH}x{HEIGHT}':
        raise ValueError(f'MuMu 当前分辨率为 {size}。请将游戏画面设为 1080 × 1920 后录制。')
    scrcpy = find_scrcpy(args.scrcpy)
    args.video.parent.mkdir(parents=True, exist_ok=True)
    if args.video.exists() or args.events.exists():
        raise ValueError('请给本次实录指定尚未存在的原片和事件文件。')
    env = dict(os.environ, ADB=adb[0])
    deadline = math.ceil(clicks[-1]['at'] + args.tail)
    record = [scrcpy, *adb[1:], '--no-control', '--no-playback', '--no-window', '--require-audio',
              '--audio-source=output', '--audio-codec=aac', '--audio-bit-rate=192K',
              '--video-bit-rate=16M', f'--max-fps={FPS}', f'--time-limit={deadline}',
              f'--record={args.video.resolve()}']
    events = []
    with sp.Popen(record, env=env, stdout=sp.PIPE, stderr=sp.STDOUT, text=True,
                  encoding='utf-8', errors='replace') as recorder:
        try:
            for line in recorder.stdout:
                print(line.rstrip(), flush=True)
                if 'Recording started' in line:
                    break
            else:
                raise ValueError('scrcpy 没有开始录制。')
            start = time.perf_counter()
            for i, click in enumerate(clicks, 1):
                time.sleep(max(0, start + click['at'] - time.perf_counter()))
                if recorder.poll() is not None:
                    raise ValueError('录制在点击计划完成前结束。')
                x, y = click['x'], click['y']
                command_start = time.perf_counter() - start
                sp.run([*adb, 'shell', 'input', 'swipe', str(x), str(y),
                        str(x), str(y), '60'], check=True, timeout=8)
                command_end = time.perf_counter() - start
                events.append(dict(click, command_start=command_start, command_end=command_end))
                print(f'点击 {i:02d} ({x}, {y}) {command_end:.3f}s', flush=True)
            log, _ = recorder.communicate(timeout=args.tail + 8)
            if log:
                print(log.rstrip())
            if recorder.returncode:
                raise ValueError('scrcpy 录制失败，请检查日志。')
        finally:
            if recorder.poll() is None:
                recorder.kill()
    write_json(args.events, {'level': plan['level'], 'clicks': events})


def raw_reader(video, filters):
    return sp.Popen([FFMPEG, '-v', 'error', '-i', str(video), '-vf', filters,
                     '-an', '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'],
                    stdout=sp.PIPE)


def read_frames(process, width, height):
    frame_size = width * height * 3
    while data := process.stdout.read(frame_size):
        if len(data) != frame_size:
            raise ValueError('视频帧长度异常。')
        yield np.frombuffer(data, np.uint8).reshape(height,width,3)
    if process.wait():
        raise ValueError('原始视频解码失败。')


def contact_sheet(pairs, output):
    width, height = 190, 94
    columns = min(4, len(pairs))
    sheet = Image.new('RGB', (columns*width,math.ceil(len(pairs)/columns)*height), '#191d26')
    draw = ImageDraw.Draw(sheet)
    for i, (label, before, after) in enumerate(pairs):
        x, y = (i % columns)*width, (i // columns)*height
        draw.text((x+6,y+4), label, fill='white')
        for clear, shift in [(before,6),(after,99)]:
            if clear is not None:
                sheet.paste(Image.fromarray(clear).resize((85,70)),(x+shift,y+20))
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)


def align(args):
    data = read_json(args.events)
    clicks = data['clicks'] if isinstance(data, dict) else data
    validate_clicks(clicks, 'command_end')
    if not math.isfinite(args.offset):
        raise ValueError('--offset 必须为有限秒数。')
    pending = deque((round((item['command_end']+args.offset)*FPS), item) for item in clicks)
    if pending[0][0] < 22:
        raise ValueError('校准后首次点击过早，缺少足够的响应前画面。')
    active, results, pairs = [], [], []
    with raw_reader(args.video, f'fps={FPS},scale={WIDTH//2}:{HEIGHT//2}') as decoder:
        for index, frame in enumerate(read_frames(decoder, WIDTH//2, HEIGHT//2)):
            while pending and pending[0][0]-22 <= index:
                center, click = pending.popleft()
                active.append((center, click, []))
            for center, click, samples in active:
                x, y = click['x']//2, click['y']//2
                crop = frame[max(0,y-15):y+16,max(0,x-15):x+16]
                samples.append((index, crop.copy()))
            while active and active[0][0]+15 <= index:
                center, click, samples = active.pop(0)
                baseline = np.mean([image for _, image in samples[:5]], axis=0)
                hit = next((i for i,(j,image) in enumerate(samples)
                            if center-8 <= j <= center+14 and np.abs(image-baseline).mean() > 32), None)
                frame_index = samples[hit][0] if hit is not None else None
                if frame_index in (center-8, center+14):
                    frame_index = None
                results.append(dict(click, frame=frame_index))
                selected = hit if hit is not None else len(samples)//2
                label = f'{len(results):02d} / {frame_index if frame_index is not None else "CHECK"}'
                pairs.append((label, samples[max(0,selected-1)][1], samples[selected][1]))
    if pending or active:
        raise ValueError('录制在最后一处点击的检查区间结束前停止。')
    write_json(args.contacts, {'fps': FPS, 'alignment_offset': args.offset, 'clicks': results})
    contact_sheet(pairs, args.contacts.with_suffix('.png'))
    print(f'找到 {sum(item["frame"] is not None for item in results)}/{len(results)} 处画面响应。')


def ease(value):
    value = max(0.0, min(1.0, value))
    return value*value*(3-2*value)


@dataclass
class Motion:
    contact: int
    arrive: int
    start: int
    release: int
    target: np.ndarray
    source: np.ndarray
    arc: float
    height: int
    source_height: int


def plan_motion(clicks, first, hand_height):
    steps = []
    for index, click in enumerate(clicks):
        target = np.array([click['x'], click['y']], dtype=float)
        contact = click['frame']
        previous = steps[-1] if steps else None
        source = previous.target + [5,7] if previous else np.clip(target+[150,182], [0,0], [WIDTH-1,HEIGHT-1])
        delta = target-source
        distance = float(np.linalg.norm(delta))
        interval = contact-previous.contact if previous else contact-first
        release = min(9, max(3, round(interval*.16)))
        lead = click.get('lead', min(.23, max(.065, interval/FPS*.19)))
        arrive = contact-max(1,round(lead*FPS))
        travel = round(max(10,min(48,9+distance*.059)))
        earliest = previous.contact+previous.release if previous else first
        if arrive <= earliest:
            raise ValueError(f'第 {index+1} 次点击前没有足够时间完成移动和停顿。')
        start = max(earliest,arrive-travel)
        arc = min(44,distance*.11)*(-1 if index % 3==2 else 1)
        height = hand_height-(7 if target[0]>910 else 0)
        steps.append(Motion(contact,arrive,start,release,target,source,arc,height,
                            previous.height if previous else height))
    return steps


def apply_hand(canvas, sprite, alpha, x, y, opacity):
    height,width = canvas.shape[:2]
    sx,sy = max(0,-x),max(0,-y)
    x,y = max(0,x),max(0,y)
    w,h = min(width-x,sprite.shape[1]-sx),min(height-y,sprite.shape[0]-sy)
    if w <= 0 or h <= 0:
        return
    a = alpha[sy:sy+h,sx:sx+w]*opacity
    colors = sprite[sy:sy+h,sx:sx+w]
    roi = canvas[y:y+h,x:x+w]
    roi[:] = np.rint(roi*(1-a)+colors*opacity).astype(np.uint8)


def audio_peak(path):
    result = sp.run([FFMPEG,'-hide_banner','-i',str(path),'-map','0:a:0','-af','volumedetect',
                     '-vn','-f','null','-'], capture_output=True, text=True, check=True)
    match = re.search(r'max_volume:\s*(-?[\d.]+) dB',result.stderr)
    if not match:
        raise ValueError('原声音轨没有可测信号。')
    return float(match[1])


def render(args):
    contacts = read_json(args.contacts)
    if contacts['fps'] != FPS:
        raise ValueError('点击帧应按 60 fps 标记。')
    clicks = contacts['clicks']
    if any(type(click['frame']) is not int for click in clicks):
        raise ValueError('请先核对画面并补全未确认的点击帧。')
    validate_clicks(clicks, 'frame')
    first = round(args.start*FPS)
    last = round(args.end*FPS) if args.end is not None else clicks[-1]['frame']+round(3.1*FPS)
    if not 0 <= first < clicks[0]['frame'] <= clicks[-1]['frame'] < last:
        raise ValueError('剪辑范围必须包含全部点击，且从首次点击前开始。')
    motions = plan_motion(clicks,first,args.height)
    hand = Image.open(args.hand or SKILL/'assets/hand.png').convert('RGBA')
    box = hand.getchannel('A').point(lambda a: 255 if a>100 else 0).getbbox()
    if not box:
        raise ValueError('手图需要可见内容。')
    tip = args.tip or (288,78)
    if not (box[0] <= tip[0] < box[2] and box[1] <= tip[1] < box[3]):
        raise ValueError('指尖坐标应位于手图的可见区域。')
    hand = hand.crop(box)
    sprites = {}
    for height in range(args.height-23,args.height+4):
        ratio = height/hand.height
        image = np.asarray(hand.resize((max(1,round(hand.width*ratio)),height),Image.Resampling.LANCZOS))
        alpha = image[:,:,3:4].astype(np.float32)/255
        sprites[height] = (image[:,:,:3]*alpha,alpha,round((tip[0]-box[0])*ratio),round((tip[1]-box[1])*ratio))
    peak = audio_peak(args.video)
    if peak <= -85:
        raise ValueError('原声音轨接近静音，请核对模拟器游戏音效和采集设置。')
    gain = min(36,max(0,-10-peak))
    duration = (last-first)/FPS
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as staging:
        result = Path(staging)/'render.mp4'
        command = [FFMPEG,'-v','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{WIDTH}x{HEIGHT}',
                   '-framerate',str(FPS),'-i','-','-ss',str(first/FPS),'-i',str(args.video),
                   '-map','0:v:0','-map','1:a:0','-t',str(duration),'-af',f'volume={gain}dB',
                   '-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-c:a','aac',
                   '-b:a','192k','-movflags','+faststart',str(result)]
        filters = f'fps={FPS},trim=start_frame={first}:end_frame={last},setpts=PTS-STARTPTS,scale={WIDTH}:{HEIGHT}'
        pairs, arrival_crop = [], None
        index = -1
        count = 0
        with raw_reader(args.video,filters) as decoder, sp.Popen(command,stdin=sp.PIPE) as encoder:
            for n, original in enumerate(read_frames(decoder, WIDTH,HEIGHT),first):
                count += 1
                frame = original.copy()
                if args.mask_bottom_ui:
                    background = original[1850, 540]
                    frame[1570:1730, 0:170] = background
                    frame[1570:1835, 900:1080] = background
                if index+1<len(motions) and n>=motions[index+1].start:
                    index += 1
                if index>=0 and n<=motions[-1].contact+30:
                    move = motions[index]
                    age = n-move.contact
                    opacity = 1.0
                    h = move.height
                    pos = move.target.copy()
                    if n<move.arrive:
                        progress = (n-move.start)/(move.arrive-move.start)
                        step = ease(progress**(1.10 if index % 3==0 else .89))
                        delta = move.target-move.source
                        normal = np.array([-delta[1],delta[0]]) / max(1,np.linalg.norm(delta))
                        pos = move.source+step*delta+normal*move.arc*math.sin(math.pi*step)
                        h = round(move.source_height+step*(move.height-move.source_height)+3*math.sin(math.pi*progress))
                        if index==0:
                            opacity=ease(progress*4)
                    elif age<0:
                        h-=round(8*ease((age+4)/4))
                    else:
                        release=ease(age/move.release)
                        h-=round(14*(1-release))
                        pos+=np.array([5,7])*release
                    if index==len(motions)-1 and age>10:
                        retreat=ease((age-10)/20)
                        opacity=1-retreat
                        pos+=np.array([36,69])*retreat
                    sprite,alpha,ax,ay=sprites[h]
                    apply_hand(frame,sprite,alpha,round(pos[0])-ax,round(pos[1])-ay,opacity)
                    if args.review and n in (move.arrive,move.contact):
                        x,y=map(int,move.target)
                        crop=frame[max(0,y-35):y+110,max(0,x-38):x+135].copy()
                        if n==move.arrive:
                            arrival_crop=crop
                        else:
                            pairs.append((f'{index+1:02d} / {(n-first)/FPS:.2f}s',arrival_crop,crop))
                encoder.stdin.write(frame.tobytes())
            encoder.stdin.close()
            if encoder.wait() or count!=last-first:
                raise ValueError('成片渲染失败或原片长度不足，请检查剪辑范围。')
        sp.run([FFMPEG,'-v','error','-xerror','-i',str(result),'-map','0:v:0','-map','0:a:0',
                '-f','null','-'],check=True)
        print(f'成片 {duration:.2f} 秒，{len(motions)} 次点击，原声音轨峰值 {audio_peak(result):.1f} dBFS。')
        result.replace(args.output)
    if args.review:
        contact_sheet(pairs,args.review)


def main():
    parser = argparse.ArgumentParser(description='MuMu 中的 Maze Madness 实录和手指合成。')
    parser.add_argument('--adb')
    parser.add_argument('--serial')
    commands = parser.add_subparsers(dest='command',required=True)
    frame = commands.add_parser('frame')
    frame.add_argument('output',type=Path)
    frame.set_defaults(run=make_frame)
    take = commands.add_parser('capture')
    take.add_argument('plan',type=Path)
    take.add_argument('video',type=Path)
    take.add_argument('events',type=Path)
    take.add_argument('--scrcpy')
    take.add_argument('--tail',type=float,default=4)
    take.set_defaults(run=capture)
    match = commands.add_parser('align')
    match.add_argument('video',type=Path)
    match.add_argument('events',type=Path)
    match.add_argument('contacts',type=Path)
    match.add_argument('--offset',type=float,default=0,
                       help='视频响应时间相对 ADB command_end 的校准偏移秒数，可为负数。')
    match.set_defaults(run=align)
    compose = commands.add_parser('render')
    compose.add_argument('video',type=Path)
    compose.add_argument('contacts',type=Path)
    compose.add_argument('output',type=Path)
    compose.add_argument('--hand',type=Path)
    compose.add_argument('--tip',type=int,nargs=2)
    compose.add_argument('--height',type=int,choices=range(150,201),default=175,metavar='150-200')
    compose.add_argument('--start',type=float,default=1)
    compose.add_argument('--end',type=float)
    compose.add_argument('--review',type=Path)
    compose.add_argument('--mask-bottom-ui',action=argparse.BooleanOptionalAction,default=True,
                         help='默认遮挡底部灯泡、# 和 Debug !，保留顶部 UI。')
    compose.set_defaults(run=render)
    args = parser.parse_args()
    if args.command=='render' and args.hand and not args.tip:
        parser.error('替换手图时请用 --tip X Y 标明食指尖。')
    try:
        args.run(args)
    except (OSError,ValueError,KeyError,sp.SubprocessError) as error:
        parser.exit(1,f'{error}\n')


if __name__ == '__main__':
    main()


