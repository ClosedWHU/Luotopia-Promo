#!/usr/bin/env python3
"""Render the deterministic Luotopia promo prototype."""

from __future__ import annotations

import argparse
from bisect import bisect_right
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
WORK = ROOT / "build"
FINAL = ROOT / "final"
CAPTURES = ROOT / "captures"
ARTWORK = ROOT / "artwork"
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
FPS = 30
BEAT = 60 / 111
FIRST_BEAT = 0.24
WIDTH = 1920
HEIGHT = 1080
HOMEBREW_FFMPEG = Path("/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg")
FFMPEG = os.environ.get(
    "FFMPEG", str(HOMEBREW_FFMPEG) if HOMEBREW_FFMPEG.is_file() else "ffmpeg"
)


SCENES = [
    {
        "name": "intro",
        "title": "珞家一日",
        "subtitle": "",
        "color": "080e1b",
        "intro": True,
    },
    {
        "name": "schedule",
        "downbeat": 4,
        "playbackRate": 1.2,
        "title": "武大学生的一天，\n从今天的安排开始",
        "subtitle": "课程表 · 日程 · 待办",
        "color": "0b1e35",
    },
    {
        "name": "campus",
        "downbeat": 13,
        "playbackRate": 1.25,
        "title": "课程、校车、校园服务，\n都在这里",
        "subtitle": "一个校园生活入口",
        "color": "102b2c",
    },
    {
        "name": "empty-classroom",
        "downbeat": 18,
        "playbackRate": 1.33,
        "title": "找一间现在能用的教室",
        "subtitle": "按节次筛选，查看可用座位",
        "color": "271d35",
    },
    {
        "name": "ai",
        "downbeat": 24,
        "playbackRate": 1.5,
        "title": "问一句，课表和地点一起查",
        "subtitle": "AI 助手调用课表、日程和校园地图",
        "color": "20233d",
    },
    {
        "name": "forum",
        "downbeat": 40,
        "title": "分享珞珈风景，\n聊聊校园日常",
        "subtitle": "珞家论坛 · 校园生活",
        "color": "2a222b",
    },
    {
        "name": "tongchuang",
        "downbeat": 48,
        "title": "打开同窗，约个自习",
        "subtitle": "学习互助 · 找到大家都空闲的时间",
        "color": "132932",
    },
    {
        "name": "dining",
        "downbeat": 54,
        "playbackRate": 1.25,
        "title": "今天吃什么？\n抽一道校园好味",
        "subtitle": "校内餐饮 · 随机选菜",
        "color": "32251c",
    },
    {
        "name": "end-card",
        "downbeat": 62,
        "title": "珞家",
        "englishName": "Luotopia",
        "subtitle": "整合校园服务，构建开放生态",
        "description": "——武汉大学一站式数字校园平台",
        "credit": "© 2026 Made with ❤ by ClosedWHU Team",
        "color": "07111f",
        "endCard": True,
    },
]

# Incoming scene, overlap in seconds, sweep surface, feather width, edge light.
TRANSITIONS = {
    "schedule": (0.6, "1-X/W+0.14*(Y/H-0.5)", 0.16, 18),
    "campus": (0.5, "1-X/W+0.10*abs(Y/H-0.5)", 0.11, 0),
    "empty-classroom": (0.6, "X/W+0.06*(Y/H-0.5)", 0.095, 0),
    "ai": (0.6, "1-Y/H+0.12*(X/W-0.5)", 0.14, 7),
    "forum": (0.7, "X/W+0.09*(0.5-Y/H)", 0.13, 6),
    "tongchuang": (0.6, "1-X/W+0.07*(Y/H-0.5)", 0.12, 6),
    "dining": (0.6, "1-Y/H+0.09*(X/W-0.5)", 0.13, 6),
    "end-card": (0.6, "hypot(1.27*(X/W-0.5),Y/H-0.5)/0.83", 0.16, 9),
}

# Local clip time, scale, and the vertical point held in place during the push.
# Return to the full handset for page changes and scene transitions. The forum
# reveal holds its close-up through the photo tap, then pulls back with the gallery.
PHONE_FOCUS = {
    "schedule": (
        (0.68, 1.0, 90), (1.20, 1.30, 90), (1.78, 1.30, 90), (2.25, 1.0, 90),
    ),
    "empty-classroom": (
        (0.64, 1.0, 270), (1.07, 1.28, 270), (1.50, 1.28, 270),
        (2.26, 1.34, 720), (2.79, 1.34, 720), (3.18, 1.0, 720),
    ),
    "ai": (
        (0.69, 1.0, 845), (1.04, 1.48, 845), (1.31, 1.48, 845), (1.55, 1.0, 845),
        (1.92, 1.0, 180), (2.36, 1.53, 180), (7.90, 1.53, 255), (8.54, 1.0, 255),
    ),
    "forum": (
        # The tap begins at frame 93. Wait for the gallery at frame 101.
        (1.69, 1.0, 420), (2.05, 1.34, 420), (3.37, 1.34, 420), (3.87, 1.0, 420),
    ),
    "tongchuang": (
        (1.30, 1.0, 310), (1.74, 1.46, 310), (2.58, 1.46, 310), (3.08, 1.0, 310),
    ),
    "dining": (
        (0.85, 1.0, 825), (1.34, 1.45, 825), (3.83, 1.45, 825), (4.39, 1.0, 825),
    ),
}


def focus_curve(points, value_index):
    value = points[0][value_index]
    terms = [str(value)]
    for previous, current in zip(points, points[1:]):
        difference = current[value_index] - previous[value_index]
        if difference:
            start, end = previous[0], current[0]
            step = f"clip((t-{start})/{end - start:.4f},0,1)"
            terms.append(f"({difference:.5f})*(1-cos(PI*{step}))/2")
    return "+".join(terms)


def transition_expression(surface: str, feather: float, light: int) -> str:
    # FFmpeg reports P in reverse. Ease the edge in and out, with enough
    # travel beyond the picture to reveal every corner even on a diagonal.
    travel = "(1.48*(1-P)*(1-P)*(1+2*P)-0.24)"
    distance = f"({travel}-({surface}))"
    mix = f"lerp(A,B,clip(0.5+{distance}/{feather},0,1))"
    if not light:
        return mix
    gleam = f"if(eq(PLANE,0),{light}*max(0,1-abs({distance})/0.065),0)"
    return f"clip({mix}+{gleam},0,255)"


def ffmpeg(*args: str) -> None:
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def capture_flutter(frames: Path) -> None:
    env = {
        **os.environ,
        "LT_SHOT_FONT": os.environ.get("LT_SHOT_FONT", FONT),
        "LT_SHOT_LOCALE": "zh-Hans",
        "LT_SHOT_THEME": "light",
        "LT_SHOT_VIEWPORT": "phone",
        "LT_SHOT_SCREEN": ",".join(scene["name"] for scene in SCENES[1:-1]),
        "LT_PROMO_OUT": str(frames),
        "LT_PROMO_FORUM_PHOTO": str(ROOT / "assets" / "whu-cherry-castle.jpg"),
    }
    subprocess.run(
        [
            "flutter", "test", "--no-pub", "--reporter", "expanded",
            "test/screenshots/app_screenshots_test.dart",
        ],
        cwd=Path(os.environ.get("LT_PROMO_APP", ROOT.parent.parent / "app")).resolve(),
        env=env,
        check=True,
    )


def link_frames(keyframes: dict[int, Path], sequence: Path, count: int, rate: float) -> None:
    captured = sorted(keyframes)
    if not captured or captured[0] != 0:
        raise ValueError("The capture is missing frame 0")
    for frame in range(count):
        captured_at = round(frame * rate)
        keyframe = captured[bisect_right(captured, captured_at) - 1]
        (sequence / f"{frame}.png").symlink_to(keyframes[keyframe])


def pack_captures(frames: Path) -> None:
    CAPTURES.mkdir(exist_ok=True)
    for scene in SCENES[1:-1]:
        name = scene["name"]
        keyframes = {int(path.stem): path for path in (frames / name).glob("*.png")}
        if not keyframes:
            raise ValueError(f"No recorded frames for {name}")
        with tempfile.TemporaryDirectory(dir=WORK) as directory:
            sequence = Path(directory)
            link_frames(keyframes, sequence, max(keyframes) + 1, 1.0)
            output = sequence / f"{name}.mkv"
            ffmpeg(
                "-framerate", str(FPS), "-i", str(sequence / "%d.png"),
                "-an", "-c:v", "libx264rgb", "-crf", "0", "-pix_fmt", "rgb24",
                "-preset", "fast", str(output),
            )
            output.replace(CAPTURES / output.name)


def unpack_captures(frames: Path) -> None:
    for scene in SCENES[1:-1]:
        name = scene["name"]
        destination = frames / name
        destination.mkdir()
        ffmpeg("-i", str(CAPTURES / f"{name}.mkv"), "-start_number", "0", str(destination / "%d.png"))


def refresh_artwork() -> None:
    ARTWORK.mkdir(exist_ok=True)
    scene_file = WORK / "scenes.json"
    scene_file.write_text(json.dumps(SCENES, ensure_ascii=False), encoding="utf-8")
    swift_binary = WORK / "render_stills"
    subprocess.run(["swiftc", str(ROOT / "render_stills.swift"), "-o", str(swift_binary)], check=True)
    subprocess.run([str(swift_binary), str(scene_file)], cwd=ROOT, check=True)
    stills = WORK / "stills"
    for filename in ["phone-chrome.png", *(f"{i:02d}-{scene['name']}.png" for i, scene in enumerate(SCENES) if i)]:
        shutil.copyfile(stills / filename, ARTWORK / filename)
    ffmpeg(
        "-framerate", str(FPS), "-i", str(stills / "intro-frames" / "%d.png"),
        "-vf", f"scale={WIDTH}:{HEIGHT},setsar=1,format=yuv420p",
        "-frames:v", str(round(SCENES[0]["duration"] * FPS)),
        "-c:v", "libx264", "-crf", "17", str(ARTWORK / "intro.mp4"),
    )


def render_scene(index: int, scene: dict, frames: Path) -> Path:
    if scene.get("intro"):
        return ARTWORK / "intro.mp4"

    image = ARTWORK / f"{index:02d}-{scene['name']}.png"
    output = WORK / f"scene-{index:02d}.mp4"
    frame_count = round(scene["duration"] * FPS)
    backdrop = f"scale={WIDTH}:{HEIGHT},setsar=1,format=yuv420p,loop=-1:1:0"
    encode = (
        "-map", "[v]", "-frames:v", str(frame_count),
        "-c:v", "libx264", "-crf", "17", str(output),
    )
    if scene.get("endCard"):
        ffmpeg(
            "-framerate", str(FPS), "-i", str(image),
            "-filter_complex", f"[0:v]{backdrop}[v]", *encode,
        )
        return output

    source = frames / scene["name"]
    keyframes = {int(path.stem): path for path in source.glob("*.png")}
    playback_rate = scene.get("playbackRate", 1.0)
    points = PHONE_FOCUS.get(scene["name"], ((0, 1.0, 0),))
    zoom = focus_curve(points, 1)
    anchor = focus_curve(points, 2)
    with tempfile.TemporaryDirectory(dir=WORK) as directory:
        sequence = Path(directory)
        link_frames(keyframes, sequence, frame_count, playback_rate)
        ffmpeg(
            "-framerate", str(FPS), "-i", str(image),
            "-framerate", str(FPS), "-i", str(sequence / "%d.png"),
            "-framerate", str(FPS), "-i", str(ARTWORK / "phone-chrome.png"),
            "-filter_complex",
            f"[0:v]{backdrop}[bg];"
            "[1:v]scale=832:1800:flags=lanczos,setsar=1,format=rgba,"
            "pad=872:1952:20:80:color=black@0[screen];"
            "[2:v]scale=872:1952:flags=lanczos,format=rgba[chrome];"
            "[screen][chrome]overlay=format=rgb,format=rgba[phone];"
            f"[phone]scale=w='2*round(218*({zoom}))':h='2*round(488*({zoom}))':"
            "eval=frame:flags=lanczos,setsar=1[focused];"
            "[bg][focused]overlay=x='1468-overlay_w/2+0.18*(overlay_w-436)':"
            f"y='52+(1-overlay_h/976)*({anchor})':shortest=1[v]",
            *encode,
        )
    return output


def srt_time(seconds: float) -> str:
    whole, milliseconds = divmod(round(seconds * 1000), 1000)
    minutes, seconds = divmod(whole, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"


def scene_timing() -> tuple[list[float], float]:
    # Snap each wipe independently so frame rounding never accumulates.
    starts = [0.0]
    for scene in SCENES[1:]:
        centre = FIRST_BEAT + scene['downbeat'] * BEAT
        starts.append(round((centre - TRANSITIONS[scene['name']][0] / 2) * FPS) / FPS)
    return starts, 37.8


def set_scene_durations():
    starts, duration = scene_timing()
    for previous, incoming, start, next_start in zip(SCENES, SCENES[1:], starts, starts[1:]):
        previous['duration'] = next_start - start + TRANSITIONS[incoming['name']][0]
    SCENES[-1]['duration'] = duration - starts[-1]


set_scene_durations()


def render_video(frames: Path) -> None:
    FINAL.mkdir(parents=True, exist_ok=True)
    inputs: list[str] = []
    starts, duration = scene_timing()
    for index, scene in enumerate(SCENES):
        print(f"Encoding {scene['name']}", flush=True)
        clip = render_scene(index, scene, frames)
        inputs.extend(["-i", str(clip)])

    filter_parts = []
    current = "0:v"
    for index, offset in enumerate(starts[1:], start=1):
        next_label = f"v{index:02d}"
        overlap, surface, feather, light = TRANSITIONS[SCENES[index]["name"]]
        expression = transition_expression(surface, feather, light)
        filter_parts.append(
            f"[{current}][{index}:v]xfade=transition=custom:expr='{expression}':"
            f"duration={overlap}:offset={offset}[{next_label}]"
        )
        current = next_label
    filter_parts.append(f"[{current}]format=yuv420p[v]")
    output = WORK / "luotopia-day-one.mp4"
    ffmpeg(
        *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[v]",
        "-an",
        "-frames:v", str(round(duration * FPS)),
        "-c:v", "libx264", "-crf", "18",
        "-movflags", "+faststart",
        str(output),
    )
    output.replace(FINAL / output.name)
    ffmpeg("-ss", "1.35", "-i", str(FINAL / output.name),
           "-frames:v", "1", str(FINAL / "luotopia-day-one-cover.png"))

    captions = []
    timeline = zip(SCENES, starts, starts[1:] + [duration])
    for index, (scene, begin, end) in enumerate(timeline, start=1):
        title = scene["title"].replace("\n", "")
        if scene.get("endCard"):
            title = f"{title} {scene['englishName']} · {scene['subtitle']}\n{scene['description']}"
        captions.append(f"{index}\n{srt_time(begin)} --> {srt_time(end)}\n{title}")
    (FINAL / "luotopia-day-one.srt").write_text(
        "\n\n".join(captions) + "\n", encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--frames", type=Path, help="reuse an existing LT_PROMO_OUT directory")
    source.add_argument("--record", action="store_true", help="record again from a local App workspace")
    source.add_argument("--pack-frames", type=Path, help="replace bundled captures from an LT_PROMO_OUT directory")
    source.add_argument("--refresh-artwork", action="store_true", help="rebuild bundled artwork on a macOS desktop")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if args.refresh_artwork:
        refresh_artwork()
    elif args.pack_frames:
        pack_captures(args.pack_frames.resolve())
    elif args.frames:
        frames = args.frames.resolve()
        os.chdir(ROOT)
        render_video(frames)
    else:
        os.chdir(ROOT)
        with tempfile.TemporaryDirectory(dir=WORK) as directory:
            frames = Path(directory)
            if args.record:
                capture_flutter(frames)
            else:
                unpack_captures(frames)
            render_video(frames)
