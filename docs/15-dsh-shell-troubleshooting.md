# DSH shell 故障交接单（EXECUTOR_UNAVAILABLE）

> **2026-12-08 18:26 已解决（保留作故障档案）**：新会话改用
> `C:\Users\BULI\Documents\deepseek-harness\default-workspace` 作为启动 workspace（不再与
> `DSH_HOME=C:\Users\BULI\.dsh` 重合），`ops_bash` 立即恢复正常，`pwd` 与 `git` 均可执行。
> 未重装 DSH、未重建便携树、未改任何配置——印证了 §2 的推断：**启动时 workspace 与 DSH_HOME 重合**才是根因。
> 后续会话启动 DSH 时，workspace 一律选项目目录或中立的空目录，不要选 `.dsh` 本身。

> 写于 2026-12-08 18:25（Asia/Shanghai）。
> 用途：本会话的 shell 工具彻底不可用，无法 `git commit/push`。开新会话时把本文件连同
> §7 的 prompt 一起交给新助手，先修 shell，再完成仓库发布。
> 本文件本身也是未提交改动之一，新会话提交时一并带上即可。

## 1. 现象

本会话里所有 `ops_bash` 调用（前台、后台、不同 workdir、绝对路径）都立即失败，命令**完全没有执行**：

```
EXECUTOR_UNAVAILABLE: Niubash payload is unusable: the prepared payload must be outside the
session workspace; move DSH_HOME outside the workspace. Restore the complete pinned v1.5.0
portable tree (dsh-ops provision-shells --bash); this is not a user authorization denial.
Do not bypass confinement or fall back to another shell.
```

- 报错明确说「不是用户授权拒绝」，也不是沙箱策略拒绝；是 **ops/Niubash 执行器准备 payload 时自检失败**。
- 文件读写工具（读、写、编辑、glob、grep）全部正常，只有命令执行不可用。
- 用户在**其他对话也遇到同样问题**（“老毛病”），所以大概率是本机 DSH 安装/配置层面的问题，不是本仓库特有。

## 2. 环境快照

| 项 | 值 |
|---|---|
| 操作系统 | Windows（MSYS Bash 由 DSH 提供，但本次不可用） |
| DSH | DeepSeek Harness，便携版 pinned **v1.5.0**（`resources/app.asar/dsh`） |
| DSH_HOME | `C:\Users\BULI\.dsh` |
| Web GUI | `http://127.0.0.1:56388`（会变） |
| 会话启动时工作目录 | `C:\Users\BULI\.dsh`（**就是 DSH_HOME 本身**） |
| 中途切换后的工作目录 | `D:\dev\roco-pokedex` |
| 项目 | `D:\dev\roco-pokedex`，git 仓库，`main`，HEAD `2b81c1f`，41 个提交，**没有任何 remote** |

关键线索：会话启动时 workspace 恰好是 DSH_HOME（`C:\Users\BULI\.dsh`）。
「payload 必须在 workspace 之外」的检查在启动时就把二者判成同一个目录；之后再 `cd` 到 `D:\dev\roco-pokedex`，
执行器仍按启动时的缓存判定，所以一直失败。这与「换 workdir 无效」的现象吻合。

## 3. 已尝试（全部同样失败）

| 尝试 | 结果 |
|---|---|
| 默认 cwd 执行 `git remote -v` | EXECUTOR_UNAVAILABLE |
| `working_directory` 切到 `D:\dev\roco-pokedex` 后执行 | 同上 |
| `workdir: C:/Users/BULI/AppData/Local/Temp` | 工具仍按 session workspace 解析，同上 |
| `workdir: ..`（仓库父目录） | 同上 |
| `run_in_background: true` 起后台任务 | 后台任务立刻 failed，同上 |
| `ops_discover_tools` 找替代执行能力 | 没有可用的替代 shell/git 工具 |
| 只读文件、写文件、`ops_glob`/`ops_grep` | **正常** |

没有尝试也不会尝试：切换 shell（PowerShell/cmd）、直接调用 Zotero/数据库、绕过沙箱。

## 4. 影响

- 不能 `git add/commit/push`，所以「发布到 GitHub 给组员」这件事**尚未完成**。
- 不能跑 `pytest`、`npm run build`、`import_all.py`、`check_portraits.py`，本次新增的脚本**未经验证**。
- 代码/文档本身都已写入磁盘，没有丢失风险。

## 5. 新会话第一步：让 workspace 不等于 DSH_HOME

按可能性从高到低：

1. **启动 DSH 时直接把工作目录设为项目目录**（不要用默认的 `C:\Users\BULI\.dsh`）：
   - 在 `D:\dev\roco-pokedex` 下启动 DSH，或在 DSH 启动器里把 workspace 指到项目目录；
   - 新会话第一条消息里先跑 `pwd` + `git -C D:/dev/roco-pokedex status --short` 验证。
2. 恢复 pinned 便携树：在普通 PowerShell/cmd 里执行
   ```powershell
   dsh-ops provision-shells --bash
   ```
   若 `dsh-ops` 不在 PATH，先在 DSH 安装目录（`C:\Users\BULI\AppData\Local\Programs\DeepSeek Harness\resources\app.asar` 同级）找 `dsh-ops.exe`。
3. 仍失败则重装/升级 DSH 到同版本或更新版本（保留 `C:\Users\BULI\.dsh` 下的配置与数据，不要删库）。
4. 检查杀毒软件是否锁住了 `%TEMP%` 或 DSH 的 payload 目录；把 DSH 安装目录与 `%TEMP%` 加入白名单后重启 DSH。

### 诊断命令（在普通 PowerShell 里跑，不依赖 DSH shell）

```powershell
$env:DSH_HOME
where.exe dsh
where.exe dsh-ops
dsh --version
Get-ChildItem "C:\Users\BULI\.dsh" -Force | Select-Object Name,Mode
Get-ChildItem "C:\Users\BULI\AppData\Local\Programs\DeepSeek Harness\resources" | Select-Object Name
```

重点确认：`DSH_HOME` 是否被设成了某个 workspace；便携树是否完整（不应只有 app.asar 而缺 `dsh-ops`/runtime）。

## 6. 修好 shell 之后要做的项目收尾

```powershell
cd D:\dev\roco-pokedex
git status --short          # 确认改动清单
git log --oneline -3        # 应为 2b81c1f
git remote -v               # 应为空
```

预期未提交内容（以 `git status` 为准）：

- 新增：`docs/12-team-onboarding.md`、`docs/13-art-guide.md`、`docs/14-github-publish.md`、
  `docs/15-dsh-shell-troubleshooting.md`、`.gitattributes`、`publish_github.bat`、
  `tools/publish_github.ps1`、`tools/check_portraits.py`、`frontend/public/portraits/preview.html`
- 修改：`README.md`、`docs/HANDOFF.md`、`docs/lan-qr.png`

然后二选一：

A. 用户自己推送：建空仓库 → 双击 `publish_github.bat` → 粘贴地址 → 登录。
B. 新会话代推：确认 shell 可用后执行

```powershell
git add -A
git commit -m "chore: team handoff docs, art preview and publish script"
git branch -M main
git remote add origin <仓库地址>
git push -u origin main
```

提交前建议至少跑：

```powershell
py -3.12 -X utf8 tools/check_portraits.py     # 头像清单/规格自检
py -3.12 -m pytest backend/tests -q           # 基线 40 passed
```

## 7. 给新会话的 prompt（直接复制）

```text
接手一个被 DSH shell 故障卡住的项目，先修环境，再完成 git 发布。

【故障】上一个会话所有 ops_bash 都报：
EXECUTOR_UNAVAILABLE: Niubash payload is unusable: the prepared payload must be outside the session workspace;
move DSH_HOME outside the workspace. Restore the complete pinned v1.5.0 portable tree
(dsh-ops provision-shells --bash)
文件读写正常，只有命令执行不可用；前台/后台/换 workdir 都试过，无效。

【环境】Windows；DSH 便携版 v1.5.0；DSH_HOME=C:\Users\BULI\.dsh；
上个会话启动时 workspace 恰好是 C:\Users\BULI\.dsh（DSH_HOME 本身），中途才 cd 到 D:\dev\roco-pokedex。
我怀疑是启动时 workspace 与 DSH_HOME 重合导致 payload 自检失败。

【第一步】先验证 shell：pwd 和 git -C D:/dev/roco-pokedex status --short。
如果仍报同样错误，按 docs/15-dsh-shell-troubleshooting.md §5 诊断：
1) 用 D:\dev\roco-pokedex 作为启动 workspace 重开会话，不要用 C:\Users\BULI\.dsh；
2) 在普通 PowerShell 里跑 dsh-ops provision-shells --bash 恢复 pinned 便携树；
3) 检查 DSH_HOME/便携树完整性、杀毒软件是否锁 payload 目录。
不要删 C:\Users\BULI\.dsh，不要重装 MySQL，不要动 data/upstream，不要 git push --force。

【修好后】在 D:\dev\roco-pokedex：
- git status 确认未提交改动（docs/12、13、14、15、.gitattributes、publish_github.bat、
  tools/publish_github.ps1、tools/check_portraits.py、portraits/preview.html、README、HANDOFF、lan-qr.png）；
- 跑 py -3.12 -X utf8 tools/check_portraits.py 和 py -3.12 -m pytest backend/tests -q（基线 40 passed）；
- 提交：git add -A && git commit -m "chore: team handoff docs, art preview and publish script"；
- 仓库没有 remote。我没有 GitHub 账号信息；先问我要仓库地址，或让我双击 publish_github.bat 自己推。
  如果我要你代推，我会给 https://github.com/<账号>/<仓库>.git。
- 推完把仓库地址填进 docs/12-team-onboarding.md 顶部的占位符。

【注意】仓库不含 data/upstream（上游数据约 1800 个 JSON），组员按 docs/12 §3 自行获取；
头像素材版权归腾讯，仓库建议 private。
```

## 8. 不要做

- 不要为了「让命令跑起来」而切换 PowerShell/cmd 绕过 DSH 沙箱；问题在 DSH 执行器，不在命令。
- 不要删除 `C:\Users\BULI\.dsh`（含会话与配置），也不要清空项目 `.git`。
- 不要 `git push --force`、不要改写已有 41 个提交。
- 不要把 `.env`、`data/upstream/`、`node_modules/`、`dist/` 提交进去。

## 9. 相关文件

- 组员上手：[`docs/12-team-onboarding.md`](12-team-onboarding.md)
- 美术指南：[`docs/13-art-guide.md`](13-art-guide.md)
- GitHub 发布与网络排查：[`docs/14-github-publish.md`](14-github-publish.md)
- 一键推送脚本：[`publish_github.bat`](../publish_github.bat) / [`tools/publish_github.ps1`](../tools/publish_github.ps1)
- 头像自检：[`tools/check_portraits.py`](../tools/check_portraits.py)
