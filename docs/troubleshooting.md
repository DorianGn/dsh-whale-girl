# 排障手册

按症状查。每条都附了**真实报错原文**和**确认过的原因**。

---

## 1. NapCat 起不来

### `Error: spawn EPERM`

```
Error: spawn EPERM
  at ChildProcess.spawn (node:internal/child_process:420:11)
```

**原因**：DSH 的沙箱禁止子进程开命名管道，NapCat 需要 `fork` 出 QQ 进程。
**处理**：不要在 DSH 的工具里启动 NapCat。用 `scripts/install-service.bat` 装成 Windows 服务，或用 `scripts/run-napcat.bat` 手动起。

### `EPERM: operation not permitted, mkdir 'C:\Users\<you>\AppData\Local\Temp\napcat-plugin-uploads'`

**原因**：这台机器的 `%TEMP%` 目录 ACL 里**没有普通用户的 Modify 权限**（只剩 `Administrators` 和某些沙箱用户组）。
**处理**：启动脚本里把临时目录改指到别处：

```bat
set "TEMP=D:\...\tools\napcat\tmp"
set "TMP=D:\...\tools\napcat\tmp"
set "TMPDIR=D:\...\tools\napcat\tmp"
```

`scripts/run-napcat.bat` 和 `install-service.bat` 都已经这么做了。

### 启动窗口一闪而过

命令行窗口属于「跑完就关」的情况时，**永远看不到错误**。
**处理**：用 `scripts/run-napcat.bat`（结尾有 `pause`），并且 `chcp 65001` 避免中文乱码。

### `mkdir 'C:\Windows\system32\config\systemprofile\...'` 失败

服务用 `LocalSystem` 跑时的正常现象——数据目录会落到 systemprofile 下。不是错误，但意味着**要重新扫码**（见第 4 节）。

---

## 2. 下载 / 网络

### `schannel: AcquireCredentialsHandle failed: SEC_E_NO_CREDENTIALS`

`git clone` / `curl` / `Invoke-WebRequest` 走 Windows schannel，在受限环境里拿不到凭据。
**处理**（任选）：

- 用 Node 自带的 TLS 栈下载：
  ```js
  const res = await fetch(url);
  // 写进文件即可
  ```
- git 改用 SSH：`git@github.com:owner/repo.git`
- 有代理的话给进程设 `HTTP_PROXY/HTTPS_PROXY`（Node ≥24 需 `NODE_USE_ENV_PROXY=1`）

### 插件市场 / 商店列表拉不到

```
Failed to fetch plugin store list: All plugin sources failed
```

NapCat 的插件索引在 `raw.githubusercontent.com`，国内常被重置；它自带的 Node 22 又**不认代理环境变量**（`NODE_USE_ENV_PROXY` 是 Node 24+ 才有）。
**处理**：开 TUN/全局代理，或直接无视——不影响 OneBot 收发。

---

## 3. 端口与连接

| 端口 | 谁在听 | 用途 |
|---|---|---|
| 6099 | NapCat | 后台 WebUI |
| 3001 | NapCat | 正向 WS，drop-by 往外发消息 |
| 6700 | DSH(`dsh-im`) | 反向 WS，聊天收发 |

**自检命令**：

```powershell
foreach ($p in 6099,3001,6700) {
  $r = Test-NetConnection 127.0.0.1 -Port $p -WarningAction SilentlyContinue
  "$p : $($r.TcpTestSucceeded)"
}
```

**6700 没有 ESTABLISHED** = NapCat 没连上 dsh-im：

```powershell
netstat -ano | Select-String ":6700" | Select-String "ESTABLISHED"
```

常见原因：NapCat 没登录、`onebot11_<uin>.json` 里 `websocketClients` 没启用、或 dsh-im 那边机器人没建。

---

## 4. QQ 掉线

### 症状：QQ 里发消息没人回，3001/6700 不通

看日志 `logs/out.log`：

```
账号状态变更为离线
正在快速登录  2404xxxxxx
[NapCat] [WebUi] 自动快速登录失败: 登录态已失效，请重新登录。
```

**原因**（按概率）：

1. **电脑重启 / 长时间离线** → 登录态过期
2. **同一个小号在手机或别的电脑登录了** → 被顶下线
3. 浏览器自动化/异常行为触发风控

**处理**：重新扫码。`-q <uin>` 只在登录态还有效时管用。

### 密码自动登录为什么不行

配了 `ACCOUNT` + `NAPCAT_QUICK_PASSWORD` 也基本登不上——腾讯对自动化环境会要短信验证码，服务里没法交互。
**结论**：别存密码，扫码才是唯一稳定方式。跑完记得把环境变量删掉：

```powershell
C:\tools\nssm\nssm.exe set NapCatQQ AppEnvironmentExtra "TEMP=..." "TMP=..." "TMPDIR=..."
```

---

## 5. 插件装卸

### `bundle-in-use`

```
{"code":"bundle-in-use"}
```

**原因**：`cordis.patch.yml` 里还有指向它的 `- id: <entry>` 残留，或者运行中的宿主仍持有 fiber。
**处理**：

1. 删掉 patch 里的残留条目
2. 重启 DSH
3. 再 `remove_bundle`

### 两个插件抢同一批工具名

`shua-douyin` 与 `dsh-douyin-life` **都注册 `dy_login` / `dy_status` / `dy_run` / `dy_config`**，先注册的赢，后者的工具**根本不出现**，报「没有 dy_selfcheck 这个工具」。

**结论**：**只能二选一**。要投稿就留 `dsh-douyin-life`。

---

## 6. 人设

### 切换后语气没变 / 两个语气混在一起

profile 的 `cordis.patch.yml` 里如果同时有 `system-prompt.personaPrefix` 和 `persona-modes`，就会打架。
**处理**：删掉旧的 `personaPrefix`，只留 `persona-modes`。

### 聊天消息中间固定空一行

模型的排版习惯，不是 bug。
**处理**：给 IM 机器人工作区放 `AGENTS.md`：

```markdown
- 一条消息说完，中间不要空行，不要分段。
- 通常 1~2 句就够，最多 3 行。
```

---

## 7. 抖音

见 [douyin.md](douyin.md)。

---

## 8. git 推送

### `sh.exe: fatal error - couldn't create signal pipe, Win32 error 5`

```
0 [main] sh (20628) D:\develop\Git\usr\bin\sh.exe: *** fatal error - couldn't create signal pipe, Win32 error 5
fatal: Could not read from remote repository.
```

**原因**：受限环境禁止子进程创建命名管道，`git` 调 `ssh.exe` 时被拦。
**处理**：换到不受限的终端执行 `git push`（或对该条命令单独放开权限）。`git status` / `commit` 不受影响，只有涉及 ssh 的推送/拉取会中招。

### HTTPS 走不通

`https://github.com/...` 报 `schannel: AcquireCredentialsHandle failed` 时，改用 SSH：

```bash
git remote set-url origin git@github.com:<owner>/<repo>.git
ssh -T git@github.com      # 先确认身份
```
