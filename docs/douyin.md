# 抖音：刷、评论、投稿

用插件 [`dsh-douyin-life`](https://github.com/kdcadmin/dsh_douyin_tools)（没发 npm，只能 `link:` 本地目录）。

## 安装

1. 下载仓库解压到本地
2. `dsh plugin --profile desktop add link:<解压目录>`
3. 建 Python 环境（插件要求 `mcp<2`，因为用的是 v1 的 FastMCP API）：

```powershell
$home = "$env:USERPROFILE\.dsh\douyin-duty"
python -m venv "$home\.venv"
& "$home\.venv\Scripts\python.exe" -m pip install -r <解压目录>\vendor\douyin-mcp\requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

4. 插件设置里把 `pythonPath` 指到 `$home\.venv\Scripts\python.exe`
5. `dy_selfcheck` 跑到 `ok: true`

> `ffmpeg` 要能被 `shutil.which("ffmpeg")` 找到：加进 PATH，或放到
> `%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_*\bin\ffmpeg.exe`（插件会去这里找）。

## 登录

两条路：

1. **浏览器登录（推荐）**：插件会拉起带调试端口的 Chrome，你在窗口里扫码/收验证码，成功后自动切回无头
2. **二维码**：`dy_login_start` → `dy_login_poll`

**实测**：二维码抓取在抖音改版后经常失败（`没抓到二维码：登录弹层结构可能变了`）。
此时手动拉起 Chrome：

```powershell
chrome.exe --remote-debugging-port=9222 --user-data-dir="%USERPROFILE%\.dsh\douyin-duty\browser" https://www.douyin.com
```

然后配置 `cdpUrl = http://127.0.0.1:9222`，`dy_whoami` 能返回 `loggedIn: true` 就成。

> 沙箱下 Chrome 会因为写不了 profile 目录**秒退**，启动要提权。

## 闸门（默认全关）

| 字段 | 作用 |
|---|---|
| `autoLike` | 自动点赞 |
| `autoComment` / `mentionName` | 评论并 @ 你 |
| `autoCommentPlain` | 普通评论（不 @） |
| `autoPublish` / `publishPerDay` | 允许投稿 / 每天几次 |
| `publishDraft` | `true` = 只存草稿（**建议保持**） |

## 投稿：`dy_publish` 的真实状况

**能用，但不稳**。实测报错：

| 报错 | 原因 | 真相 |
|---|---|---|
| `填标题失败 Timeout` | 页面未就绪 | 重试即可 |
| `AI 内容声明未确认，未投稿` | 声明检测逻辑失效 | **误报**，声明其实已经设好 |
| `填话题失败 Timeout` | 简介框被弹层遮住 | 话题加不上，不影响草稿 |
| 按钮找不到「存草稿」 | 抖音叫「**暂存离开**」 | 插件未适配 |

**兜底方案**：直接用 CDP 操作页面。

```js
// 列按钮 → 找「暂存离开」→ 点
const b = [...document.querySelectorAll('button')].find(x => x.innerText.includes('暂存离开'));
b.click();
```

发布也一样：找 `innerText === '发布'` 的按钮点掉，然后看 URL 跳到 `content/manage` 且列表里出现「审核中」即成功。

## 风险

- 自动化操作抖音**违反平台条款**，风控会查
- 评论是**公开**行为，`@` 别人会推送给对方
- 投稿请默认存草稿、人工过一眼再发；一天 1 条以内相对安全
- 搬运/批量搬运别人内容风险最高

## 已知限制

- 搜索依赖页面 DOM，抖音改版就失效（`页面上没找到搜索结果`）
- 图文作品的评论**只读不回**
- 评论里的 `@` 依赖联想候选，候选没弹出来就退化成纯文本