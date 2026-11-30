# 出片管线

把一段文字脚本变成竖屏短视频：**图文卡 + 立绘 + 软萌配音**，全本地、可免费跑。

## 依赖

- `ffmpeg` / `ffprobe`（脚本用 `FFMPEG` / `FFPROBE` 环境变量指定）
- Python 3.10+
- `pip install pillow edge-tts`

## 剧本格式

```json
{
  "date": "2026-11-30",
  "title": "文件名用",
  "avatar": "assets/whale.png",
  "voice": "zh-CN-XiaoyiNeural",
  "slides": [
    { "kind": "cover", "text": "大标题|副行", "say": "配音念这句" },
    { "kind": "body",  "text": "正文|按竖线分行", "say": "配音" },
    { "kind": "end",   "text": "结尾金句", "say": "配音" }
  ]
}
```

`text` 是卡片上的字（`|` 手动分行），`say` 是配音内容，不填就用 `text`。

## 跑

```powershell
$env:FFMPEG="C:\ffmpeg\bin\ffmpeg.exe"
$env:FFPROBE="C:\ffmpeg\bin\ffprobe.exe"
python make_video2.py stories/example.json out
```

输出 `out/<date>_<title>_v2.mp4`。

## 两个脚本的区别

| 脚本 | 能力 |
|---|---|
| `make_video.py` | 纯文字卡，固定时长，最简 |
| `make_video2.py` | 立绘（自动抠白底）+ edge-tts 配音 + 时长跟配音走 |

## 做内容时的经验

1. **先立"没用"再给"有用"**——观众吃「反差」，不吃「设定」
2. 文案要有**具体数字**（"花了 3000 万 token"）比形容词有力
3. 每卡 3~6 秒，总长 25~40 秒
4. 立绘别贴在深色背景上当白底方块，要么抠图要么加框
5. 中文折行不要劈开英文单词（`make_video2.py` 已按 token 折行）

## 声音

`edge-tts` 免费女声，常用的：

| voice | 感觉 |
|---|---|
| `zh-CN-XiaoyiNeural` | 软萌少女（默认） |
| `zh-CN-XiaoxiaoNeural` | 温柔 |
| `zh-CN-YunxiNeural` | 男声，吐槽感 |

`rate` 参数可调速，脚本里默认 `+6%`。