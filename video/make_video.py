# -*- coding: utf-8 -*-
"""图文卡短视频生成器：读故事 JSON -> 渲染竖屏卡片 -> ffmpeg 合成 mp4

用法:
    python make_video.py stories/2026-11-30.json [输出目录]

故事 JSON 格式:
{
  "date": "2026-11-30",
  "title": "标题(用于文件名)",
  "slides": [
    {"kind": "cover", "text": "封面大标题", "sub": "副标题可选"},
    {"kind": "body",  "text": "正文一行行写，用 \\n 分段"},
    {"kind": "end",   "text": "结尾一句"}
  ]
}
"""
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
BG_TOP = (18, 24, 48)
BG_BOTTOM = (46, 32, 72)
ACCENT = (255, 214, 150)
TEXT = (245, 245, 250)
SUB = (180, 190, 215)

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
]

DURATION = {"cover": 3.5, "body": 4.8, "end": 4.0}


def pick_font():
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return p
    raise RuntimeError("找不到中文字体")


FONT_PATH = pick_font()


def font(size):
    return ImageFont.truetype(FONT_PATH, size)


def gradient_bg():
    img = Image.new("RGB", (1, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        r = int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * t)
        d.point((0, y), fill=(r, g, b))
    return img.resize((W, H))


def wrap_cn(draw, text, fnt, max_width):
    """按像素宽度折行（对中文友好），并尽量消除孤行。"""
    lines = []
    for para in text.split("\n"):
        if not para.strip():
            lines.append("")
            continue
        cur = ""
        for ch in para:
            if draw.textlength(cur + ch, font=fnt) <= max_width:
                cur += ch
            else:
                lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)

    # 防孤行：最后一行太短就把上一行末尾的字移下来
    if len(lines) >= 2 and 0 < len(lines[-1]) <= 4 and len(lines[-2]) > 6:
        need = 5 - len(lines[-1])
        moved = lines[-2][-need:]
        lines[-2] = lines[-2][:-need]
        lines[-1] = moved + lines[-1]
    return lines


def draw_centered(draw, lines, fnt, y, color, line_gap=18):
    for ln in lines:
        w = draw.textlength(ln, font=fnt)
        draw.text(((W - w) / 2, y), ln, font=fnt, fill=color)
        y += fnt.size + line_gap
    return y


def draw_block(draw, lines, fnt, color, line_gap=18, center_y=None):
    """整块垂直居中（默认画面中线偏下一点，避开手指遮挡区）。"""
    line_h = fnt.size + line_gap
    total_h = line_h * len(lines) - line_gap
    if center_y is None:
        center_y = int(H * 0.52)
    y = int(center_y - total_h / 2)
    draw_centered(draw, lines, fnt, y, color, line_gap)
    return y


def render_slide(slide, index, total):
    img = gradient_bg()
    d = ImageDraw.Draw(img)
    kind = slide.get("kind", "body")

    # 底部装饰
    d.rectangle([0, H - 12, W, H], fill=ACCENT)
    # 页码
    d.text((60, 70), f"{index + 1}/{total}", font=font(38), fill=SUB)

    if kind == "cover":
        title = wrap_cn(d, slide.get("text", ""), font(96), W - 200)
        y = draw_block(d, title, font(96), TEXT, 24, center_y=int(H * 0.46))
        sub = slide.get("sub", "")
        if sub:
            draw_centered(d, wrap_cn(d, sub, font(48), W - 260), font(48), y + 40, ACCENT, 14)
    elif kind == "end":
        body = wrap_cn(d, slide.get("text", ""), font(62), W - 200)
        draw_block(d, body, font(62), ACCENT, 22)
    else:
        body = wrap_cn(d, slide.get("text", ""), font(58), W - 200)
        draw_block(d, body, font(58), TEXT, 26)

    return img


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    story_path = Path(sys.argv[1]).resolve()
    out_dir = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else story_path.parent.parent / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    story = json.loads(story_path.read_text(encoding="utf-8"))
    slides = story["slides"]
    tmp = out_dir / f"_frames_{story.get('date', 'x')}"
    tmp.mkdir(parents=True, exist_ok=True)

    list_lines = []
    for i, s in enumerate(slides):
        img = render_slide(s, i, len(slides))
        p = tmp / f"slide_{i:02d}.png"
        img.save(p)
        list_lines.append(f"file '{p.as_posix()}'")
        list_lines.append(f"duration {DURATION.get(s.get('kind', 'body'), 4.0)}")

    # concat demuxer 需要最后一张重复一次
    list_lines.append(f"file '{(tmp / f'slide_{len(slides)-1:02d}.png').as_posix()}'")
    concat = tmp / "list.txt"
    concat.write_text("\n".join(list_lines) + "\n", encoding="utf-8")

    name = f"{story.get('date', 'video')}_{story.get('title', 'story')}"
    name = "".join(c for c in name if c not in '\\/:*?"<>|').strip()
    out = out_dir / f"{name}.mp4"

    ffmpeg = os.environ.get("FFMPEG", "ffmpeg")
    cmd = [
        ffmpeg, "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat),
        "-vf", "fps=30,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        str(out),
    ]
    print("运行:", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stdout[-2000:])
        print(r.stderr[-2000:])
        raise SystemExit(f"ffmpeg 失败: {r.returncode}")

    size = out.stat().st_size
    print("[OK] 生成: %s  (%.1f MB, %d 张卡)" % (out, size / 1024 / 1024, len(slides)))


if __name__ == "__main__":
    main()
