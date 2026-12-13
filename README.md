# 洛克王国：世界 · 精灵数据平台

《数据库系统原理》课程设计。把上游图鉴数据（`pets/*.json` + BinData 配置表）导入自建 MySQL，网页支持以下查询。

1. **图鉴筛选**（精灵级，已实装 605 只；名字 / 编号 / 属性多选）
2. **属性分层筛选**（五层优先级：双全中 → 纯属性 → 混属性，组间按点选顺序）
3. **蛋反解**（明牌蛋：蛋重 + 尺寸 → 体型百分比 t → 成体体重/身高 + 奖牌；随机蛋：双区间候选，不给概率）
4. **技能学习面反查**（本身可学 / 技能石可学，多技能包含、排除及至少命中 K 项）
5. **精灵档案**（六维能力、属性分析、家族进化树和路径）
6. **研究室**（三只精灵对比、七项排行、单属性星盘）

属性星盘使用 2026-05-25 的课设快照。正式服倍率与进攻推荐仍待核验。日常查询不显示答辩示例。点击导航栏「演示」后，排行可一键切换水系合并榜，星盘下方会出现双属性示例。

评分重心在**数据库层**：ER、范式、视图、索引、CHECK、生成列、事务、EXISTS 半连接。
前端够清晰即可，不为了好看牺牲数据库侧的工作量。

## 组员从这里开始

| 你想做的事 | 先读 | 直接动 |
|---|---|---|
| 头像 / 插画 / UI 视觉 | [docs/13-art-guide.md](docs/13-art-guide.md) | `frontend/public/portraits/`、`frontend/src/style.css` |
| 第一次把项目跑起来 | [docs/12-team-onboarding.md](docs/12-team-onboarding.md) | `start_web.bat` |
| 把仓库推到 GitHub | [docs/14-github-publish.md](docs/14-github-publish.md) | `publish_github.bat` |
| 改数据 / 后端 / SQL | `AGENTS.md` + `docs/02-data-dictionary.md` | `backend/`、`db/`、`tools/` |

> 仓库**不含**上游原始数据 `data/upstream/`（体积大、非本项目产物），组员需要按 onboarding 文档 §3 自行拉取或找维护者要数据包。
> 只做美术的同学不需要数据库：用 `frontend/public/portraits/preview.html` 就能预览全部头像。

## 当前状态

| 阶段 | 内容 | 状态 |
|---|---|---|
| 0 | 环境（MySQL 8.4.9 / Python 3.12.10 / Node 24.22.1） | ✅ 完成，见 `docs/00-facts.md` |
| 2 | M0 数据勘察 → `01-data-inventory.md` + `02-data-dictionary.md` | ✅ 2026-10-26（P3），2026-10-27 按 v1.3 修订 Q-F |
| 3 | M1 设计 → `db/schema.sql`（v1.4）、`03-ER.md` | ✅ 2026-10-27（8 表 / 4 视图 / 13 CHECK，空库两跑零报错） |
| 3b | `04-normalization.md` | ✅ 2026-10-30 |
| 4–5 | M2 导入管线 + 后端骨架 | ✅ P6 导入（8 表）；✅ P7 后端骨架 + `docs/05-api.md` |
| 6–7 | M3 四个核心查询 + M4 前端 | ✅ P8/P9/P10 + P11 四页（`npm run build` 通过） |
| 8 | M5 验收与答辩材料 | ✅ 2026-10-30（`06-test-plan.md`、`08-defense.md`） |
| 9 | 发布 | ✅ 生产模式 + `start_web.bat` 局域网演示（见 `docs/10-deploy.md`；公网需自备服务器/域名） |
| 10 | 组员协作 | ✅ 2026-12：`docs/12-team-onboarding.md`、`docs/13-art-guide.md`、`docs/14-github-publish.md`、`publish_github.bat` |

数据已落地：`data/upstream/public/data`（BinData 745 json / pets 1065 / tables 12）；`data/selected/` 快照 9 个文件 + `docs/selected-sha256.csv`。

## 从零跑起来

**已有数据库请先看[增量升级说明](docs/09-data-maintenance.md#7-已有库升级与规则版本维护)。** 下方建表脚本含 DROP，完整导入会清空并重写业务表。只在全新空库使用。先按[组员指南 §3–4](docs/12-team-onboarding.md) 准备快照、本地库和账号，配置开发库和测试库的 URL。

```powershell
# 1. 环境与依赖
if (-not (Test-Path .env)) { Copy-Item .env.example .env }  # 填写本机配置
py -3.12 -m pip install -r backend/requirements.txt

# 2. 建表 + 种子（两条都可在 mysql 客户端里 source）
mysql -u roco -p roco -e "source db/schema.sql"
mysql -u roco -p roco -e "source db/seed/type_order.sql"

# 3. 导入数据（幂等，约 1.5 s）
py -3.12 -X utf8 tools/import_all.py
py -3.12 -X utf8 tools/import_type_rules.py --db roco
py -3.12 -X utf8 tools/dbcheck.py                 # 行数 + 断言 + 三蛋回归

# 4. 起后端（:8000）
py -3.12 -m uvicorn app.main:app --app-dir backend --port 8000

# 5. 起前端（:5173，已配 /api 代理到 :8000）
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

打开 `http://127.0.0.1:5173`：图鉴 / 蛋反解 / 技能 / 研究室。后端接口文档在 `http://127.0.0.1:8000/docs`。

## 发布成一个网页

Windows 下双击 **`start_web.bat`**（先检查依赖/数据库/构建，再起服务并打印局域网地址与二维码）。

等价的手动命令（同一端口同时提供网页与 API，无需 CORS）：

```bash
cd frontend && npm run build && cd ..
py -3.12 -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

打开 `http://127.0.0.1:8000`。公网部署、域名与 HTTPS 见 [docs/10-deploy.md](docs/10-deploy.md)。

## 目录约定

```
AGENTS.md              给 AI 的项目宪法，每轮开工先读
docs/00-facts.md       已核实事实（只写跑过命令的）
docs/源/                两份原始文档，只读，不修改
db/schema.sql          建表唯一真源（表/视图/生成列/触发器/CHECK）
db/seed/               属性固定顺序等基础数据
db/queries/            复杂查询独立成文件（分层排序、蛋预测）
db/verify.sql          可重复执行的自检 SQL
data/raw/              上游原始，只读，不进 git
data/work/             清洗中间产物
data/selected/         实际用到的文件快照 + sha256 + 抓取日期
tools/                 inspect_json.py 等一次性脚本
backend/app/           FastAPI 应用
frontend/src/          Vue 应用
frontend/public/portraits/  精灵头像（621 张 256px webp）+ manifest + preview.html 头像墙
docs/screens/          四页截图（P11 验收，1440×1100）
data/overrides/        人工补丁 CSV（来源可追溯，导入时重放）
publish_github.bat     一键推送到 GitHub（内部调用 tools/publish_github.ps1）
```

## 文档索引

| 文件 | 作用 | 产出阶段 |
|---|---|---|
| `docs/00-facts.md` | 已核实事实，防幻觉第一道墙 | 阶段 1 |
| `docs/01-data-inventory.md` | 数据盘点（脚本生成 + 人工结论） | M0 |
| `docs/02-data-dictionary.md` | 数据字典，DDL 与导入脚本的唯一依据 | M0 |
| `docs/03-ER.md` | ER 图与表说明 | M1 |
| `docs/04-normalization.md` | 范式分析与分解过程（答辩素材） | M1 |
| `docs/05-api.md` | 接口契约 | M2 |
| `docs/06-test-plan.md` | 验收用例（含三蛋回归与三方对账） | M5 |
| `docs/07-ui-spec.md` | 设计 token 与四页规格 | M4 |
| `docs/08-defense.md` | 答辩材料（知识点→行号 / 演示脚本 / 问答） | M5 |
| `docs/09-data-maintenance.md` | 人工补丁与版本同步手册 | 持续 |
| `docs/10-deploy.md` | 本机/局域网/公网部署与域名备忘 | 发布 |
| `docs/11-egg-validation.md` | 18 例随机蛋验证与蛋模型结论 | D-026 |
| `docs/12-team-onboarding.md` | 组员上手：环境、数据、运行、分支与 PR | 协作 |
| `docs/13-art-guide.md` | 头像/UI 美术规范与替换流程 | 协作 |
| `docs/14-github-publish.md` | 直连 GitHub 发布与网络排查 | 协作 |
| `docs/import-report.md` | 导入对账报告 | M2 |
| `docs/DECISIONS.md` | 决策记录（含放弃的备选与原因） | 持续 |

## 已知约定

- 表名单数（`sprite` 不是 `sprites`）；标识符英文 `snake_case`；注释中文。
- 任何新查询交付时附 `EXPLAIN` 的 `type` 与 `rows`。
- 业务规则下沉到 SQL，不在 Python 里循环实现。
- 密码只从 `.env` 读，不进命令行、不进 git。
- 详细规则见 `AGENTS.md`，冲突时以当轮明确指令为准，但必须在回复里指出冲突。
- 头像素材版权归腾讯，仅用于课程设计、不公开部署（D-019）；缺图时前端回退到"首字 + 属性色块"。
