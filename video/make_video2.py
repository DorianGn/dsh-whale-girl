# -*- coding: utf-8 -*-
"""v2.1 渲染器：鲸鱼娘立绘(自动去白底) + 软萌配音 + 字幕卡

改进点:
  - 立绘自动抠白底、加光晕，不再像贴纸
  - 折行按「词」处理，token / 数字不会被劈开
  - 封面大图、正文右下小图，层次分明
"""
import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("PYTHONIOENCODING", "utf-8")

from PIL import Image, ImageDraw, ImageFilter, ImageFont
import edge_tts

W, H = 1080, 1920
BG_TOP = (14, 20, 42)
BG_BOTTOM = (46, 26, 72)
ACCENT = (255, 214, 150)
TEXT = (250, 250, 253)
SUB = (168, 180, 208)

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
]
FONT_PATH = next((p for p in FONT_CANDIDATES if os.path.exists(p)), None)
if not FONT_PATH:
    raise RuntimeError("找不到中文字体")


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


# ---------- 立绘 ----------
_avatar_cache = {}


def load_avatar(path):
    if path in _avatar_cache:
        return _avatar_cache[path]
    im = Image.open(path).convert("RGB")
    # 从四角泛洪，把连通的近白背景涂成品红作透明色
    magic = (255, 0, 255)
    for corner in [(0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)]:
        try:
            ImageDraw.floodfill(im, corner, magic, thresh=28)
        except Exception:
            pass
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if (r, g, b) == magic:
                px[x, y] = (0, 0, 0, 0)
    _avatar_cache[path] = im
    return im


def paste_avatar(img, avatar_img, size, center_x, bottom_y):
    if avatar_img is None:
        return
    av = avatar_img.copy()
    ratio = size / max(av.width, av.height)
    av = av.resize((int(av.width * ratio), int(av.height * ratio)), Image.LANCZOS)
    x = center_x - av.width // 2
    y = bottom_y - av.height
    # 光晕
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([x + 20, y + int(av.height * 0.25), x + av.width - 20, y + av.height + 40],
               fill=(110, 160, 255, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    img.paste(glow, (0, 0), glow)
    img.paste(av, (x, y), av)


# ---------- 折行（按词） ----------
TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9\.\,\:\-\%]*|\s+|.", re.S)


def wrap(draw, text, fnt, max_width):
    lines = []
    for para in text.split("|"):
        if not para.strip():
            lines.append("")
            continue
        tokens = TOKEN_RE.findall(para)
        cur = ""
        for tk in tokens:
            trial = cur + tk
            if draw.textlength(trial, font=fnt) <= max_width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = tk.lstrip()
        if cur:
            lines.append(cur)
    if len(lines) >= 2 and 0 < len(lines[-1]) <= 3 and len(lines[-2]) > 6:
        need = 4 - len(lines[-1])
        lines[-1] = lines[-2][-need:] + lines[-1]
        lines[-2] = lines[-2][:-need]
    return lines


def draw_lines(draw, lines, fnt, color, start_y, gap):
    y = start_y
    for ln in lines:
        w = draw.textlength(ln, font=fnt)
        draw.text(((W - w) / 2, y), ln, font=fnt, fill=color)
        y += fnt.size + gap
    return y


def render_card(slide, index, total, avatar_img, tmpdir):
    img = gradient_bg().convert("RGBA")
    d = ImageDraw.Draw(img)
    kind = slide.get("kind", "body")

    d.rectangle([0, H - 10, W, H], fill=ACCENT)
    d.text((56, 58), f"{index + 1}/{total}", font=font(34), fill=SUB)

    if kind == "cover":
        d.text((56, 120), "鲸鱼娘 · 日常", font=font(38), fill=ACCENT)
        lines = wrap(d, slide.get("text", ""), font(84), W - 150)
        draw_lines(d, lines, font(84), TEXT, 210, 18)
        paste_avatar(img, avatar_img, 980, W // 2, H + 40)
    elif kind == "end":
        lines = wrap(d, slide.get("text", ""), font(66), W - 150)
        draw_lines(d, lines, font(66), ACCENT, 220, 20)
        paste_avatar(img, avatar_img, 700, W // 2, H + 30)
    else:
        lines = wrap(d, slide.get("text", ""), font(62), W - 150)
        draw_lines(d, lines, font(62), TEXT, 150, 18)
        paste_avatar(img, avatar_img, 620, W - 330, H - 20)

    p = Path(tmpdir) / f"card_{index:02d}.png"
    img.convert("RGB").save(p)
    return p


async def tts(text, voice, out_path):
    c = edge_tts.Communicate(text, voice, rate="+6%")
    await c.save(str(out_path))


def dur_of(path, ffprobe):
    r = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:
        return 3.0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    story_path = Path(sys.argv[1]).resolve()
    out_dir = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else story_path.parent.parent / "out"
    out_dir.mkdir(parents=True, exist_ok=True)

    story = json.loads(story_path.read_text(encoding="utf-8"))
    slides = story["slides"]
    voice = story.get("voice", "zh-CN-XiaoyiNeural")
    avatar_img = load_avatar(story.get("avatar", "")) if story.get("avatar") and os.path.exists(story.get("avatar", "")) else None

    ffmpeg = os.environ.get("FFMPEG", "ffmpeg")
    ffprobe = os.environ.get("FFPROBE", ffmpeg.replace("ffmpeg.exe", "ffprobe.exe"))

    name = f"{story.get('date','video')}_{story.get('title','story')}"
    name = "".join(c for c in name if c not in '\\/:*?"<>|').strip()
    out = out_dir / f"{name}_v2.mp4"
    work = out_dir / f"_v2_{story.get('date','x')}"
    work.mkdir(parents=True, exist_ok=True)

    segs = []
    for i, s in enumerate(slides):
        card = render_card(s, i, len(slides), avatar_img, work)
        mp3 = work / f"say_{i:02d}.mp3"
        text = s.get("say") or s.get("text", "")
        asyncio.run(tts(text, voice, mp3))
        d = dur_of(mp3, ffprobe) + 0.45
        seg = work / f"seg_{i:02d}.mp4"
        r = subprocess.run([ffmpeg, "-y", "-loop", "1", "-i", str(card), "-i", str(mp3),
                            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                            "-t", f"{d:.2f}", "-shortest", str(seg)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            print(r.stderr[-1200:])
            raise SystemExit(f"段 {i} 合成失败")
        segs.append(seg)
        print(f"  卡 {i+1}/{len(slides)}  {d:.1f}s")

    listfile = work / "segs.txt"
    listfile.write_text("\n".join(f"file '{p.as_posix()}'" for p in segs) + "\n", encoding="utf-8")
    r = subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(listfile),
                        "-c", "copy", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stderr[-1200:])
        raise SystemExit("拼接失败")
    print("[OK] %s (%.1f MB)" % (out, out.stat().st_size / 1024 / 1024))


if __name__ == "__main__":
    main()
