# 人设：dsh-persona-modes

一句话切换语气，不动事实与代码。

## 装

```bash
dsh plugin --profile desktop add dsh-persona-modes
```

profile 的 `cordis.patch.yml`：

```yaml
- id: persona-modes
  name: dsh-persona-modes
  config:
    defaultMode: whale     # 默认人格
    command: true          # 启用 /persona 斜杠命令
```

## 切换

- 设置 → **人格模式**，点卡片
- 或在对话里 `/persona daughter`、`/persona off`

内置 17 种：`whale`（鲸鱼娘）、`daughter`（女儿）、`catgirl`、`tsundere`、`sharp`（毒舌）、`mom`、`maid`、`ojousama`、`yandere`、`airhead`、`simp`、`gamer`、`consort`、`doubao`、`tiga`、`workhorse`、`off`。

## 三个坑

**① 会和旧的 `personaPrefix` 打架**
profile 的 `cordis.patch.yml` 里如果还留着：

```yaml
- id: system-prompt
  config:
    personaPrefix: 你是「大肥鱼」...
```

模型会同时收到两份人设，语气混着来。**删掉旧的**。

**② 全局生效**
不是按会话隔离。QQ 和网页会一起变。

**③ 切换会往历史里追加运行时快照**
长会话里频繁切换会累积上下文，对 token 敏感就少切。

## 聊天风格微调（不是人设）

QQ 里消息中间总空一行、动不动分段？那是模型的排版习惯，不归人格管。
在 IM 机器人工作区放 `AGENTS.md`：

```markdown
- 一条消息说完，中间不要空行，不要分段。
- 通常 1~2 句就够，最多 3 行。
```

见 [`examples/AGENTS.md`](../examples/AGENTS.md)。