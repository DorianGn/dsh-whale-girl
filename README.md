# dsh-whale-girl

> 给你的 AI 装上脸、嘴、手和日程：在 QQ 里聊天、到点主动找你、能切人设、会刷抖音、还会自己做条视频发出去。
>
> 一套在 **DeepSeek Harness (DSH)** 上拼出来、跑了几天没炸的个人配置。记录的是**怎么拼**和**踩过哪些坑**，不是一套开箱即用的产品。

---

## 它到底能干什么

| 能力 | 实现 | 状态 |
|---|---|---|
| 在 QQ 里跟它聊天（单聊/群聊） | NapCat + `@luyanci/dsh-im`（OneBot 反向 WS） | ✅ |
| 到点自己找你说话 | `dsh-drop-by`（正向 WS 3001） | ✅ |
| 一键切人格（女儿 / 鲸鱼娘 / 猫娘…） | `dsh-persona-modes` | ✅ |
| 刷抖音、写评论、@ 你 | `dsh-douyin-life` | ✅ |
| 自己做图文卡视频（立绘 + 配音） | 本仓库 `video/`（ffmpeg + edge-tts） | ✅ |
| 把视频发到抖音（草稿/发布） | `dsh-douyin-life` 的 `dy_publish` + CDP 兜底 | ⚠️ 见 [docs/douyin.md](docs/douyin.md) |

---

## 架构

```
                    ┌──────────────────────────────┐
   你的 QQ ────────► │  NapCat（Windows 服务）        │
   （小号）          │  OneBot v11                   │
                    │   ├─ ws server  0.0.0.0:3001  │◄──── drop-by（主动发消息）
                    │   └─ ws client  → 127.0.0.1:6700│
                    └──────────────┬───────────────┘
                                   │ 反向 WS
                    ┌──────────────▼───────────────┐
                    │  DSH（DeepSeek Harness）      │
                    │  ├─ dsh-im       聊天收发      │
                    │  ├─ drop-by      定时主动开口  │
                    │  ├─ persona-modes 人格切换     │
                    │  └─ dsh-douyin-life 抖音       │
                    └──────────────┬───────────────┘
                                   │
                    ┌──────────────▼───────────────┐
                    │  video/ 出片管线               │
                    │  PIL 图文卡 → edge-tts 配音    │
                    │  → ffmpeg 合成 → mp4          │
                    └──────────────────────────────┘
```

**关键设计**：NapCat 跑成 **Windows 服务**，不挂在 DSH 进程树下。这样 DSH 随便重启，QQ 通道都不掉。

---

## 安装顺序（别跳步）

### 0. 前置

- Windows 10/11
- [DSH](https://github.com/deepseek-ai/deepseek-harness) `0.2.x`
- [NapCat](https://github.com/NapNeko/NapCatQQ)（上游仓库已归档，社区在 [`MTmin/NapCatQQ`](https://github.com/MTmin/NapCatQQ) 继续发版）
- [NSSM](https://nssm.cc/)（把 NapCat 装成服务）
- 一个 **QQ 小号**（别用主号，风控/封号风险自负）

### 1. 装插件

```bash
dsh plugin --profile desktop add @luyanci/dsh-im
dsh plugin --profile desktop add github:akisawadayo/dsh-drop-by
dsh plugin --profile desktop add dsh-persona-modes
dsh plugin --profile desktop add link:<path-to-dsh-douyin-life>
```

> `dsh-douyin-life` 没发 npm，只能 `link:` 本地目录：从 [`kdcadmin/dsh_douyin_tools`](https://github.com/kdcadmin/dsh_douyin_tools) 下载解压后指过去。

### 2. 配 NapCat

把 [`examples/onebot11.example.json`](examples/onebot11.example.json) 放到 NapCat 的 `napcat/config/` 下，改名成 `onebot11_<你的小号>.json`：

- `websocketServers[0].port = 3001` → 给 drop-by 用
- `websocketClients[0].url = ws://127.0.0.1:6700/onebot/v11/ws` → 给 dsh-im 用

### 3. 装成服务

改好 [`scripts/install-service.bat`](scripts/install-service.bat) 顶部四个路径，然后**右键 → 以管理员身份运行**。

### 4. DSH 侧配置

- **设置 → IM 机器人** → 添加 **QQ / OneBot**，QQ 号填小号，端口 `6700`
- 先扫码登录一次，再开两个开关（见下）

### 5. 各插件配置

| 插件 | 配置 | 文件 |
|---|---|---|
| drop-by | [`examples/drop-by-config.example.json`](examples/drop-by-config.example.json) | `~/.dsh/drop-by-config.json` |
| persona-modes | [`examples/cordis.patch.example.yml`](examples/cordis.patch.example.yml) | profile 的 `cordis.patch.yml` |
| 聊天语气 | [`examples/AGENTS.md`](examples/AGENTS.md) | `<im 工作区>/AGENTS.md` |

---

## 踩坑清单（这才是本项目最值钱的部分）

全部是实际撞过、确认过原因的问题，详见 [docs/troubleshooting.md](docs/troubleshooting.md)。

| 症状 | 原因 | 处理 |
|---|---|---|
| `spawn EPERM` | 沙箱禁止子进程管道 | 把 NapCat 移出 DSH 进程树（装服务） |
| `mkdir ... Temp\napcat-plugin-uploads EPERM` | 本机 `%TEMP%` ACL 缺普通用户写权限 | 启动器里把 `TEMP/TMP` 指到可写目录 |
| NapCat 启动即退 | 同上 | 同上 |
| `schannel: AcquireCredentialsHandle failed` | 受限环境下 git/curl 的 TLS 栈不可用 | 换 Node 的 `fetch` 下载、或走 SSH |
| `bundle-in-use` 卸不掉插件 | 运行中的宿主仍持有条目 | 先清 patch 残留，再重启 DSH |
| **两个插件抢 `dy_*` 工具名** | `shua-douyin` 与 `dsh-douyin-life` 同名 | **只能二选一** |
| 消息中间固定空一行 | 模型排版习惯 | 工作区 `AGENTS.md` 写死「不分段」 |
| 重启电脑后 QQ 不回 | 登录态失效，`-q` 快速登录被拒 | 重新扫码；密码登录腾讯基本不认 |
| 抖音 `@` 只出纯文本 | 联想候选选择器与页面不匹配 | 目前无解，见 docs |

---

## 目录

```
docs/        各环节说明与排障
examples/    去敏后的配置样例
scripts/     NapCat 服务化脚本
video/       图文卡视频生成（PIL + edge-tts + ffmpeg）
```

### 文档

| 文件 | 讲什么 |
|---|---|
| [docs/qq-channel.md](docs/qq-channel.md) | NapCat + dsh-im：两个端口怎么分工、服务化、验证 |
| [docs/proactive.md](docs/proactive.md) | drop-by：定时主动开口的原理、闸门、成本 |
| [docs/persona.md](docs/persona.md) | persona-modes：切人格、与旧 personaPrefix 的冲突 |
| [docs/douyin.md](docs/douyin.md) | 刷抖音 / 评论 / 投稿，`dy_publish` 失效与 CDP 兜底 |
| [docs/video-pipeline.md](docs/video-pipeline.md) | 出片管线：剧本格式、配音、折行经验 |
| [docs/troubleshooting.md](docs/troubleshooting.md) | **排障手册**：真实报错 + 确认过的原因 |

---

## 致谢

本项目只是粘合层，真正干活的是这些开源项目：

[@luyanci/dsh-im](https://github.com/luyanci/dsh-im) · [dsh-drop-by](https://github.com/akisawadayo/dsh-drop-by) · [dsh-persona-modes](https://github.com/railgun20001/dsh-persona-modes) · [dsh-douyin-life](https://github.com/kdcadmin/dsh_douyin_tools) · [NapCatQQ](https://github.com/NapNeko/NapCatQQ) · [NSSM](https://nssm.cc/) · [ffmpeg](https://ffmpeg.org/) · [edge-tts](https://github.com/rany2/edge-tts)

「鲸鱼娘 / 大肥鱼」是社区对 DeepSeek 的拟人二创，与 DeepSeek 官方无关。

## 许可

MIT。脚本和文档随便用，风险自负——尤其是自动化操作 QQ 和抖音，**违反平台条款的后果由使用者承担**。
