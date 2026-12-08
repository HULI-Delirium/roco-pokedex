# 把仓库发布到 GitHub（直连环境）

> 适用：本机没有代理工具、需要让组员直接 `git clone` 的情况。
> 目标不是把网页部署到公网（GitHub Pages 只能放静态页，跑不了 FastAPI），
> 而是把**代码 + 头像素材 + 文档**放到一个组员能拉取的远程仓库。

## 0. 当前状态

- 本地仓库：`D:\dev\roco-pokedex`，`main` 分支，已有 41 个提交，HEAD `2b81c1f`。
- **没有配置任何 remote**（`.git/config` 里只有 core 段），所以还从未推送过。
- 仓库体积主要来自 `frontend/public/portraits/`（621 张 webp，约 7.4 MB）；`data/upstream`、`node_modules`、`dist` 都不入库。
- 头像素材版权归腾讯，**建议先建 private 仓库**，课程结束后再决定是否公开。

## 1. 最短路径（推荐）

1. 打开 <https://github.com/new>，新建空仓库：
   - 名字建议 `roco-pokedex`
   - **不要**勾选 “Add a README file / .gitignore / license”（本地已有内容，勾了会冲突）
   - 可见性选 **Private**
2. 复制仓库地址，例如 `https://github.com/<你的账号>/roco-pokedex.git`。
3. 双击根目录的 **`publish_github.bat`**，按提示粘贴地址。
   脚本会：暂存全部改动 → 提交 → 分支改名 `main` → 配 `origin` → `git push -u origin main`。
   第一次推送会弹出 Git Credential Manager 登录窗口，按提示在浏览器里授权即可。
4. 成功后把仓库地址填进 `docs/12-team-onboarding.md` 顶部，组员就能：

```powershell
git clone https://github.com/<你的账号>/roco-pokedex.git
```

### 等价的手动命令

```powershell
cd D:\dev\roco-pokedex
git add -A
git commit -m "chore: team handoff snapshot (art assets + docs)"
git branch -M main
git remote add origin https://github.com/<你的账号>/roco-pokedex.git
git push -u origin main
```

## 2. 认证：不要用账号密码

GitHub 早已关闭 HTTPS 密码推送，二选一：

| 方式 | 做法 | 备注 |
|---|---|---|
| Git Credential Manager（推荐） | 装 Git for Windows 时默认自带，push 时弹窗登录 | 令牌由 GCM 保管，不落到命令行/聊天里 |
| Personal Access Token | GitHub → Settings → Developer settings → Tokens (classic)，勾 `repo` | 只在弹窗的密码框里粘贴；**不要**写进脚本、文档或聊天 |

> 任何情况下都不要把密码/PAT 发到群里或提交进仓库。

## 3. 纯直连 GitHub 的网络排查

先确认到底是「DNS 不通」「443 不通」还是「TLS 被重置」：

```powershell
Resolve-DnsName github.com
Test-NetConnection github.com -Port 443
curl.exe -I https://github.com
```

按结果处理：

| 现象 | 可尝试 |
|---|---|
| DNS 解析失败 | 换 DNS（如 223.5.5.5 / 119.29.29.29）后 `ipconfig /flushdns`；仍失败说明网络策略限制 |
| 443 不通 / 超时 | 换网络（手机热点）重试；校园网/公司网常封 22 与 443 |
| 能打开网页但 `git push` 卡住 | `git config --global http.version HTTP/1.1`；`git config --global http.postBuffer 524288000`；再重试 |
| `RPC failed; curl 56` / 大包中断 | 先 `git push -u origin main` 重试几次；仍失败改用 SSH |
| SSH 22 端口被封 | 用 443 端口 SSH：在 `~/.ssh/config` 加 `Host github.com` / `HostName ssh.github.com` / `Port 443` / `User git` |

多次重试仍不通时，不要死磕：

1. **Gitee 中转**（国内通常可直连）：在 <https://gitee.com> 新建空仓库，然后
   ```powershell
   git remote add gitee https://gitee.com/<账号>/roco-pokedex.git
   git push -u gitee main
   ```
   组员从 Gitee clone；等能连 GitHub 时再 `git push origin main` 同步过去。
2. 让能连 GitHub 的同学/维护者代推一次（把仓库打包给他，或用 `git bundle`）。
3. 临时用手机热点推一次；仓库只有十几 MB，流量很小。

> 不建议使用来路不明的“加速器/镜像站”推送代码，凭据可能被截获。

## 4. 组员拉取

```powershell
git clone https://github.com/<账号>/roco-pokedex.git
# 网络慢时先浅克隆，之后按需补历史
git clone --depth 1 https://github.com/<账号>/roco-pokedex.git
```

拉下来后按 `docs/12-team-onboarding.md` 装环境；**数据不在仓库里**，需要按那份文档 §3 获取 `data/upstream`。

## 5. 常见报错

| 报错 | 原因 / 处理 |
|---|---|
| `remote origin already exists` | `git remote remove origin` 后重新 add（脚本已处理） |
| `src refspec main does not match any` | 还没有提交；先 `git add -A && git commit` |
| `Support for password authentication was removed` | 用了账号密码；改用 GCM 或 PAT |
| `failed to push some refs ... non-fast-forward` | 远程仓库不是空的（建库时勾了 README）；`git pull --rebase origin main` 后再推 |
| `RPC failed; HTTP 413` | 单文件超 100 MB；本项目正常不会触发，检查是否误提交了 `data/upstream` 或压缩包 |
| `Could not resolve host: github.com` | DNS/网络问题，见 §3 |
| 推送成功但组员 clone 很慢 | 仓库含 7.4 MB 头像属正常；可先用 `--depth 1` |

## 6. 之后怎么同步

- 日常：`git pull --rebase` → 改 → 提交 → `git push`。
- 美术只改头像时，提交前跑 `py -3.12 -X utf8 tools/check_portraits.py`。
- 维护者合并 PR 前，至少跑一遍 `pytest backend/tests -q` 和 `tools/import_all.py && tools/dbcheck.py`（涉及数据时）。

---

如果 `publish_github.bat` 在你的机器上因为执行策略/杀毒软件被拦，直接在 PowerShell 里执行 §1 的手动命令即可。
