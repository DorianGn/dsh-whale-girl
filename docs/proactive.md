# 主动消息：dsh-drop-by

让它**到点自己开口**，而不是只有你发消息它才回。

## 原理

```
定时器 → 过闸门 → 挑会话 → agent.followup(一条 source.kind="drop-by" 的消息)
        → DSH 真开一轮 → 它用自己的话开口 →（可选）推到 QQ
```

关键点：必须是 `agent.followup()`，插件自己拼文字塞进会话是**假开口**——模型看不见。
`source.kind` 也不能写 `user`，否则网页端会把这条当成你排队发的消息。

## 闸门（任一不过就只记账、不发、不花 token）

| 闸门 | 配置项 |
|---|---|
| 总开关 | `on` |
| 演练模式 | `dryRun`（默认开，只记账） |
| 安静时段 | `quietFrom` / `quietTo` |
| 每日上限 | `dailyCap`（0 = 今天不发） |
| 冷却（你刚说过话就不插嘴） | `cooldownMinutes` |
| 启动缓冲 | `warmupMinutes` |
| 间隔 | `mode=random` + `minMinutes/maxMinutes` |

## 典型配置

```json
{
  "on": true,
  "dryRun": false,
  "mode": "random",
  "minMinutes": 20,
  "maxMinutes": 45,
  "dailyCap": 8,
  "cooldownMinutes": 15,
  "quietFrom": 1,
  "quietTo": 8,
  "qqOn": true,
  "qqWsUrl": "ws://127.0.0.1:3001",
  "qqTarget": "你的主号",
  "qqMode": "reply"
}
```

完整样例见 [`examples/drop-by-config.example.json`](../examples/drop-by-config.example.json)。

## 成本

**每次开口 = 一个完整回合**（人格 + 历史 + 工具全带上），几百到几千 token。
一天 8 次还好；调到 1~15 分钟一次就是烧钱机器。

## 排障

- 页面显示「今天 0 次」→ 没触发。检查是否 `dryRun` 还是 true、目标会话是否还活着
- 改配置文件后**要重启 DSH** 才生效（插件内存里是旧值）
- 手动「立刻试一次」能发 ≠ 定时器工作，两者是两条路