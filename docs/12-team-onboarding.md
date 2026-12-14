# 组员上手指南（Onboarding）

> 读者：第一次拿到本仓库的组员（美术 / 前端 / 数据 / 文档）。
> 仓库地址：<https://github.com/HULI-Delirium/roco-pokedex>（**private**，需要维护者把你加成协作者才能 clone）。
> 项目规则以 [`AGENTS.md`](../AGENTS.md) 为准；本文件只讲「怎么把项目跑起来、怎么改、怎么交」。

## 0. 先看这张表：你该动哪里

| 你的角色 | 主要目录 | 需要装什么 | 需要数据库吗 |
|---|---|---|---|
| 美术 / 头像 | `frontend/public/portraits/` | 浏览器 + 任意图片工具 | 不需要（见 [13-art-guide.md](13-art-guide.md)） |
| 前端 / UI | `frontend/src/` | Node 20+ | 需要（接口要真实数据） |
| 数据 / 后端 | `backend/`、`db/`、`tools/` | Python 3.12、MySQL 8.0+ | 需要 |
| 文档 / 答辩 | `docs/` | 无 | 不需要 |

不熟悉项目时先读：`README.md` → `docs/00-facts.md` → `docs/02-data-dictionary.md`。

## 1. 克隆仓库

```powershell
git clone https://github.com/HULI-Delirium/roco-pokedex.git roco-pokedex
cd roco-pokedex
```

仓库里**已经包含**：代码、`db/schema.sql`、全部文档、621 张头像（`frontend/public/portraits/`，约 7.4 MB）、
人工补丁 `data/overrides/`、蛋样本 `data/egg_research/`。

仓库里**不包含**：上游原始数据 `data/upstream/`（约 1800 个 JSON，体积大且不是本仓库产物）、
`.env`、`node_modules/`、`frontend/dist/`。原因见 `.gitignore`。

## 2. 环境

| 软件 | 版本 | 说明 |
|---|---|---|
| Windows | 10 / 11 | 项目主要在 Windows 下开发 |
| Python | 3.12.x | 命令统一写 `py -3.12` |
| Node.js | 20 LTS 及以上 | 自带 npm |
| MySQL | 8.0 及以上（开发机 8.4.9） | 需要 `utf8mb4` |
| Git | 任意较新版本 | Windows 安装时勾选 Git Credential Manager |

> 不引入 Docker / CI（见 `AGENTS.md` §8）。

Python 依赖：

```powershell
py -3.12 -m pip install -r backend/requirements.txt
```

前端依赖：

```powershell
npm.cmd --prefix frontend ci
```

## 3. 数据：仓库为什么不带 `data/upstream/`

导入脚本读的是上游快照 `aoe-top/rocom.aoe.top` 的 commit `4f685ac`（2026-05-25），
目录结构是 `public/data/`（BinData 745 个 JSON + pets 1065 个 JSON + tables 12 个）
和 `public/assets/webp/friends/`（头像源图）。

### 方式 A：自己拉上游（推荐，能连 GitHub 时）

```powershell
git clone --filter=blob:none --no-checkout https://github.com/aoe-top/rocom.aoe.top data/upstream
git -C data/upstream sparse-checkout init --cone
git -C data/upstream sparse-checkout set public/data public/assets/webp/friends
git -C data/upstream checkout 4f685ac
```

校验（应输出 745 / 1065 / 12）：

```powershell
py -3.12 -X utf8 tools/probe_p3.py
```

### 方式 B：用维护者给的数据包

找维护者要 `data-upstream-4f685ac.zip`，解压后保证路径是：

```
data/upstream/public/data/...
data/upstream/public/assets/webp/friends/...
```

同样跑一遍 `tools/probe_p3.py` 对账。

> 维护者打包命令（在仓库根目录执行，生成约几十 MB 的 zip）：
>
> ```powershell
> Compress-Archive -Path data/upstream/public -DestinationPath data-upstream-4f685ac.zip
> ```
>
> 把它放网盘/群文件即可；**不要提交进 git**。

### 方式 C：只做美术

不需要数据。直接看 [13-art-guide.md](13-art-guide.md)，用 `preview.html` 预览头像墙。

## 4. 建库、建表、导入

> 下方流程只用于全新空库。已有数据库执行[增量升级](09-data-maintenance.md#7-已有库升级与规则版本维护)，避免建表脚本的 DROP 和全量导入的删除操作。

1）复制环境变量模板，填数据库密码（**不要提交 `.env`**）：

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

按模板填写 `ROCO_DB_*`，特别是 `ROCO_DB_URL` 和 `ROCO_DB_TEST_URL`。分别指向本机 roco 和 roco_test，不可复用同一个库。

2）建库和账号（用 root 执行一次）：

```sql
CREATE DATABASE roco      DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE DATABASE roco_test DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'roco'@'localhost' IDENTIFIED BY '<你的密码>';
GRANT ALL PRIVILEGES ON roco.*      TO 'roco'@'localhost';
GRANT ALL PRIVILEGES ON roco_test.* TO 'roco'@'localhost';
FLUSH PRIVILEGES;
```

3）在全新开发库和测试库建表并写入属性种子，仅开发库导入业务及课设属性数据。

```powershell
mysql -u roco -p roco -e "source db/schema.sql"
mysql -u roco -p roco -e "source db/seed/type_order.sql"
mysql -u roco -p roco_test -e "source db/schema.sql"
mysql -u roco -p roco_test -e "source db/seed/type_order.sql"
py -3.12 -X utf8 tools/import_all.py
py -3.12 -X utf8 tools/import_type_rules.py --db roco
py -3.12 -X utf8 tools/dbcheck.py
```

`dbcheck.py` 全绿时应看到（2026-11-08 基线）：

| 表 / 指标 | 数值 |
|---|---|
| sprite 总行 / 产品可见 | 1057 / 605 |
| family | 508 |
| move | 530 |
| evolution | 463 |
| sprite_move | 19991 |
| sprite_egg_range | 219（合格 180 / 可疑 39） |
| egg_case | 3 |

## 5. 跑起来

### 一键（推荐，Windows）

双击根目录的 `start_web.bat`。它会检查 Python 依赖、数据库、前端构建，然后起服务并打印：

- 本机地址 `http://127.0.0.1:8000`
- 局域网地址 `http://<你的IP>:8000`（同 Wi-Fi 的手机/电脑可直接打开）
- 终端里的二维码（`docs/lan-qr.png` 也会刷新）

常用参数：`-Port 8001`、`-Restart`、`-NoBrowser`、`-SkipBuild`。

### 开发模式（改前端时用）

```powershell
# 终端 1：后端
py -3.12 -m uvicorn app.main:app --app-dir backend --port 8000 --reload

# 终端 2：前端（Vite 已把 /api 代理到 8000）
npm.cmd --prefix frontend run dev
```

打开 `http://127.0.0.1:5173`。接口文档：`http://127.0.0.1:8000/docs`。

### 生产模式

```powershell
npm.cmd --prefix frontend run build
py -3.12 -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

`backend/app/main.py` 会直接托管 `frontend/dist`，所以网页和 API 同端口，不需要 CORS。

## 6. 测试

```powershell
# 后端单元/接口测试（研究室版本 52 passed）
py -3.12 -m pytest backend/tests -q

# 生产模式 UI 冒烟（需先起 8000，且装了 Playwright + Edge）
py -3.12 tools/ui_test.py
```

还没按 §3 补 `data/upstream` 时，依赖课设快照的 3 个分析用例会自动跳过，结果 `49 passed, 3 skipped`；补齐上游数据后恢复 `52 passed`。

改了 SQL 或导入逻辑，可在已升级的开发库只读复查。浏览器用例、隔离事务与旧版 UI 断言差异见[测试方案](06-test-plan.md)。

```powershell
py -3.12 -X utf8 tools/dbcheck.py --db roco
py -3.12 -X utf8 tools/check_orm.py --db roco
py -3.12 -X utf8 tools/verify_analysis.py
```

## 7. 分支、提交、PR

- `main` 只放能跑通的版本；每人从 `main` 开分支：
  - 美术：`art/<内容>`，如 `art/portrait-polish`
  - 前端：`feat/<内容>` 或 `fix/<内容>`
  - 数据/后端：`db/<内容>`、`data/<内容>`
- 提交信息沿用现有风格：`<模块> <动作>`，例如 `art 重绘 10 张首领头像`、`fix 蛋候选排序空区间`。
- 一个 PR 只做一件事；PR 描述里写：改了什么、怎么验证的、影响哪些页面。
- **不要提交**：`.env`、`data/upstream/`、`node_modules/`、`frontend/dist/`、`__pycache__/`、`*.pyc`。
- 新增二进制素材只收 `.webp`（头像）。大文件先问维护者。

## 8. 常见问题

| 现象 | 处理 |
|---|---|
| `无法加载文件 ... .ps1，因为在此系统上禁止运行脚本` | `powershell -ExecutionPolicy Bypass -File tools\serve_lan.ps1` |
| `start_web.bat` 一闪而过 | 在 PowerShell 里手动跑 `powershell -ExecutionPolicy Bypass -File tools\serve_lan.ps1` 看报错 |
| 8000 端口被占用 | `start_web.bat -Port 8001`，或 `-Restart` 杀掉本项目的旧进程 |
| 页面能开但列表空/报 500 | 数据库没导入或 `.env` 密码不对；先跑 `tools/dbcheck.py` |
| 中文在终端乱码 | 先 `chcp 65001`，并统一用 `py -3.12 -X utf8` |
| 头像 404 | 文件名必须等于 `sprite.name` 的英文 slug，见 13 号文档；缺图时前端会自动回退成「首字 + 属性色块」 |
| 改了头像但页面没变 | 生产模式需要重新 `npm run build`；开发模式强刷 `Ctrl+F5` |
| `pytest` 报连不上 MySQL | 测试库 `roco_test` 没建，或 `.env` 指向了错误的库 |

## 9. 名词表

| 词 | 含义 |
|---|---|
| sprite | 精灵（一个形态一行，1057 行；产品只暴露已实装 605 行） |
| form | 形态名，如「枯水期的样子」；显示名 = 基础名（form） |
| slug | 英文名，同时是头像文件名，如 `amiyate.webp` |
| 明牌蛋 | 知道父母的蛋，孵化无随机数：蛋的体型百分比 = 出生精灵的体型百分比 |
| 随机蛋 | 无父母信息，只保证重量/尺寸落在该物种区间内；只能给候选，不能给概率 |
| t | 体型百分比（0–1），决定成体体重/身高与奖牌（大块头 t≥0.98，小不点 t≤0.02） |

---

维护者补一句：仓库公开前先确认头像素材的使用范围（版权归腾讯，见 `docs/13-art-guide.md` §9）。
