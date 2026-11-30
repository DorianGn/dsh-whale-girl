# QQ 通道：NapCat + dsh-im

目标：在 QQ 里和 DSH 的同一个 agent 对话，**而且 NapCat 不随 DSH 重启而死**。

## 为什么拆成两个端口

```
NapCat ── ws server 3001 ──► 被 drop-by 主动连接（往外发消息）
NapCat ── ws client ──────► ws://127.0.0.1:6700/onebot/v11/ws （dsh-im 听，收发聊天）
```

- **3001 正向**：dsh-im 不参与，drop-by 自己连上去调 `send_private_msg`
- **6700 反向**：NapCat 主动连 DSH，dsh-im 才能收到 QQ 消息

两个可以同时开，互不干扰。

## NapCat 配置

文件：`napcat/config/onebot11_<你的QQ>.json`

```json
{
  "network": {
    "websocketServers": [
      { "name": "dsh-drop-by", "enable": true, "host": "0.0.0.0", "port": 3001,
        "messagePostFormat": "array", "token": "", "heartInterval": 30000, "enableForcePushEvent": true }
    ],
    "websocketClients": [
      { "name": "dsh-im", "enable": true, "url": "ws://127.0.0.1:6700/onebot/v11/ws",
        "messagePostFormat": "array", "reconnectInterval": 5000, "token": "", "heartInterval": 30000 }
    ]
  }
}
```

> 没有 `onebot11_<uin>.json` 时它会去读 `onebot11.json` 当兜底，**但兜底只影响读取，不会启动服务**——必须存在账号级文件。

## dsh-im 侧

设置 → IM 机器人 → 添加 **QQ / OneBot**：

| 字段 | 值 |
|---|---|
| QQ 号 | 你的小号 |
| 端口 | 6700 |
| 令牌 | 留空（两边都空 = 不校验） |

保存后 6700 开始监听，NapCat 5 秒内自动连上。

## 服务化（关键）

不要用 DSH 的工具去启动 NapCat——沙箱会拦 `spawn`，而且 NapCat 会随 DSH 一起被杀。

用 [`scripts/install-service.bat`](../scripts/install-service.bat)：

- 装成 `SERVICE_AUTO_START`
- `TEMP/TMP` 指到工作区（绕开坏掉的 `%TEMP%` ACL）
- 日志轮转
- 卸载用 `uninstall-service.bat`，配置与数据都保留

## 验证

```powershell
# 1. 三个端口都在听
6099 / 3001 / 6700

# 2. OneBot 身份
# 任何 ws 客户端连 ws://127.0.0.1:3001 发 {"action":"get_login_info","echo":"x"}
# 期望 self_id == 你的小号

# 3. 反向连接
netstat -ano | Select-String ":6700" | Select-String "ESTABLISHED"
```

## 已知行为

- 每个单聊/群聊各自一个 DSH 会话，互不串上下文
- 重启 DSH 不影响 NapCat 与登录态（服务独立）
- 重启电脑/长时间离线后登录态失效，**必须重新扫码**