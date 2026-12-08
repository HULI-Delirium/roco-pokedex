# 交接单（prep-done → P3 已完成）

> 本文件是「准备阶段」的终点与「开发阶段」的起点。新会话先读它，再读 `AGENTS.md` 和 `docs/00-facts.md`。
> 生成时间：2026-10-25 · 上游 commit `4f685ac` · **2026-10-26 更新：P3 数据字典已交付，下一步 P4**

---

## 0. 现在处在哪（2026-10-27）

| 词包 | 状态 | 产出 |
|---|---|---|
| P0–P2 | ✅ | 骨架、数据落地、盘点、事实底座 |
| P3 数据字典 | ✅ 2026-10-26；**2026-10-27 已打 v1.3 补丁** | `docs/02-data-dictionary.md`（Q-F 改为 variants 归属；§2.7/2.8 换 `sprite_egg_range` + `egg_case`） |
| P4 ER 与 DDL | ✅ 2026-10-26；**2026-10-27 升 v1.3** | `db/schema.sql`（8 表 / 4 视图 / 13 CHECK / `stat_total` 生成列）、`db/verify.sql`、`docs/03-ER.md`；空库连跑两次零报错，三蛋 SQL 复算通过 |
| P5 范式分析 | ✅ 2026-10-30 | `docs/04-normalization.md`（3014 的 22 条 variants 做 0NF→3NF、逐表判定、五问、指出 2 处范式债） |
| P6 导入管线 | ✅ 2026-10-27 完成（B 口径） | `tools/import_all.py` + `tools/dbcheck.py` + `docs/import-report.md`；8 表入库（sprite 1065 / sprite_move 20083 / sprite_egg_range 219），断言与孤儿全 0，三蛋回归通过 |
| P7 后端骨架 | ✅ 2026-10-30 | `backend/`（FastAPI + SQLAlchemy 2 同步 + 统一错误体 + 分页封装）；`docs/05-api.md` 冻结 7 个路径；`pytest` 6 passed；`/health`、`/docs` 实测 200 |
| 头像素材 | ✅ 2026-10-30 | `frontend/public/portraits/` 621 张 256px webp + manifest（D-019） |
| P8 属性分层筛选 | ✅ 2026-10-30 | `db/queries/sprite_filter.sql`（单条 SQL）+ `/api/sprites`；pytest 4 条断言（火草 → A,B,C,D,E；单选火 → A,B,D）全绿；真实库选火+草 235 条（5/112/118） |
| P9 详情与技能反查 | ✅ 2026-10-30 | `/api/sprites/{id}`（3 次固定查询，5–8 ms）+ `/api/moves` + `/api/moves/{id}/learners`（EXISTS）；pytest 14 passed；偷袭 self 23 / stone 105 |
| P10 蛋反解 | ✅ 2026-10-30；**2026-11-08 增随机蛋候选（D-026）** | `db/queries/egg_solve.sql`（明牌蛋，`sprite_id` 可选）+ `db/queries/egg_candidates.sql`（随机蛋双区间+距中点）+ `POST /api/egg/candidates`；三蛋回归不变；pytest 39 passed |
| P11 前端 | ✅ 2026-10-30 | Vue3+Vite 四页（图鉴/详情/蛋反解/技能），`npm run build` 通过；dev 代理实测 `/api` 与 `/portraits` 均 200 |
| D-020 产品范围 | ✅ 2026-10-30 | 只暴露已实装 613 只；未实装详情 404，进化/反查/蛋反解同步过滤 |
| D-021 进化条件 | ✅ 2026-10-30 | 去掉 1114 条「消耗」条件；verify 新增 A9=0；详情页只剩等级/特殊要求 |
| D-022 人工覆盖层 | ✅ 2026-10-30 | `data/overrides/*.csv` + `tools/apply_overrides.py`；8 类补丁、来源必填、同事务回滚；测试 2 条 |
| D-023 批量正则 | ✅ 2026-10-30 | `evolution_rule.csv`：8 条「需激活第 N 条进化分支」→「突破 N 次」 |
| D-024 删占位 | ✅ 2026-10-30 | `sprite_delete.csv` 删 8 条 0 种族值占位；sprite 1057 / 可见 605 / evolution 463 |
| D-025 首领形态命名 | ✅ 2026-10-30 | 6 只钻石蜗补 `display_name`（西瓜/莲花/星彩 用户核对；火山琉璃/蓝锥矿/烧蓝黄金 待核实）；分支边归属待确认 |
| P12 验收与答辩 | ✅ 2026-10-30 | `docs/06-test-plan.md`（含三蛋回归 + 三方对账 + D-026 回测）、`docs/08-defense.md`、`tools/ui_test.py` 9/9 |
| D-026 随机蛋候选 | ✅ 2026-11-08 | 18 例随机蛋证伪单潜变量（t 相关性 0.05/0.012）；随机蛋改双区间候选、无概率；`docs/11-egg-validation.md` |
| D-027 面积排序 + 蛋池 | ✅ 2026-11-08 | 排序改区间面积优先（回测 top-1 10/18、top-3 13/18）；`sprite.random_egg_ok` 排除急急急鸭/等一等鸭/燃了鸭/起来鸭；pytest 40 passed |

**v1.3 推翻/改写的关键结论**：

1. 蛋模型从"分箱概率 + 样本"改为 **单潜变量 t 反解**（D-016）；样本采集取消（D-017）。
2. 蛋区间在 `pets.breeding.variants[]`，归属规则 = id 前缀 + 0.35/0.40 比值；**覆盖率只有 60.4%**；D-018 已拍板 **B**（219 条入库，39 条可疑；产品口径只用 ok 的 180 条）。
3. 生成列落点从 `weight_bin` 换到 `sprite.stat_total`；`HAVING` 落点从蛋分箱换到 `v_skill_breadth`；奖牌视图拆成成体 `v_medal_threshold` 与蛋重 `v_egg_medal`。

---

## 1. 已完成（准备阶段到此为止）

| 阶段 | 产出 | 状态 |
|---|---|---|
| 0 环境 | MySQL 8.4.9（服务 `MySQL84`，严格模式）、Python 3.12.10、Node 24.22.1、双库 `roco`/`roco_test`、账号 `roco@localhost` | ✅ |
| 1 工作区 | 目录骨架、git 首提交、`AGENTS.md`、`.env.example`、`.gitignore` | ✅ |
| 1 数据落地 | `data/upstream`（sparse clone，`BinData` 745 / `pets` 1065 / `tables` 12） | ✅ |
| 2 M0 勘察 | `docs/01-data-inventory.md`（24 个文件的结构 + 12 条异常 + 5 个待裁决口径） | ✅ |
| 事实底座 | `docs/00-facts.md`（16 条数据事实 + 5 条待验证） | ✅ |
| 决策记录 | `docs/DECISIONS.md`（D-001 ~ D-007） | ✅ |

**没做的事（有意为之）**：`schema.sql`、ER、范式分析、导入脚本、后端、前端、测试实现。
这些从 P3/P4 开始，属于开发阶段。

## 2. 三条必须带进下一会话的结论

1. **导入主源是 `pets/{id}.json` + `Pets.json`（1065 只），不是 BinData。**
   属性（`main_type`/`sub_type`，id 即 `types.json` 编号）、种族值、`evolution_tree`、`is_leader_form`、`move_pool`/`move_stones` 全在里面。
2. **属性 id 有三套体系，混用必错。** `pets` 用 `types.json`（草2/火3/水4/光5/地6/冰7）；`PETBASE_CONF.unit_type` 用另一套（草3/火4/水5/光6/地8/冰9）；`TYPE_DICTIONARY` 已损坏不可用。
3. ~~**`tables/` 是裁剪版**（`PETBASE_CONF` 1065 条 vs BinData 约 2000 条），且缺 `PET_CONF`/`LEVEL_SKILL_CONF`，只作校验，不当数据源。~~
   **2026-10-26 更正：`tables/` 的 12 个文件与 `BinData/` 同名文件逐条相同，不是裁剪版；只是缺 `PET_CONF`/`LEVEL_SKILL_CONF` 两个文件。主源仍用 `pets`，BinData 全量目录。**

## 3. 口径问题（P3 已全部裁决，原文保留作历史）

| # | 问题 | 卡住什么 | 结论（2026-10-26） |
|---|---|---|---|
| Q-A | 形态显示名拼接规则：`name` + `form` → `丢丢（火山附近的样子）`？有无例外 | 全站显示名、搜索 | `基础名（PETBASE.form）`；form 无括号、不含基础名；拼完 43 个重名显示名（140 条），不建唯一 |
| Q-B | 家族以 `PET_EVOLUTION_CONF`（309 条链）还是 `pets.evolution_tree` 为准 | `family` 表、五层排序聚合 | 用 `evolution_tree` 并查集 → 508 个家族（D-011） |
| Q-C | 技能学习面做到哪层：只做 `level` + `stone`，还是连 `blood_skill_*`（18 种血脉）与 `legendary_skill` 一起 | `sprite_move` 结构与数据量 | level+stone+pool；血脉（10044 条）与 legendary 本轮不入库（D-013） |
| Q-D | `PET_CONF` 6708 条与 1065 只精灵的关系（实例 vs 种属） | 是否需要该表 | 怪物实例，798 个 `base_id`，不入库（D-009） |
| Q-E | 图鉴编号用哪个字段（`PET_HANDBOOK` 只有 347 条，覆盖不全） | 列表排序、编号搜索 | `pictorial_book_id`，可空非唯一（D-012） |
| Q-F | 蛋区间如何对齐到 sprite | 蛋预测候选映射 | 无可靠外键；只认 `egg_sample.hatched_sprite_id`（D-014） |
| Q-G | 技能 id 空间 | `move`/`sprite_move` 建表 | 同一空间，530/530 命中 `SKILL_CONF`；`moves.json` 不可用 |

## 4. 已冻结的验收断言（不可漂移）

五层分层排序的判定规则（来自需求定稿，**与 schema 无关，先冻结**）：

| 精灵 | 属性 | 选(火,草)时期望位置 |
|---|---|---|
| A | 火+草 | 1（tier 1，双全中） |
| B | 纯火 | 2（tier 2，组内第一） |
| C | 纯草 | 3（tier 2，组内第二） |
| D | 火+水 | 4（tier 3，命中火，混了水） |
| E | 草+地 | 5（tier 3，命中草，混了地） |
| F | 水+地 | 不返回（hit=0） |

选(火,NULL) 时期望返回 `A, B, D`：tier 全部降级，纯火在前。

> **⚠ 2026-10-26：这行断言与工程方案 §4.4 的 tier 公式冲突**（公式推出 `B, A, D`）。冻结表不改，规则进 `DECISIONS.md` D-008 待拍板，P8 第一步必须先定这个。

这条表要在 M3 用 6 条手造数据 + pytest 固化，`ORDER BY tier, grp, sort_order, sprite.id` 必须逐行对上。

## 5. 已知坑（别重复踩）

| 坑 | 说明 |
|---|---|
| 中文路径 | `docs/源/` 必须保留，词包按此路径引用；`.ps1` 里用码点拼，保持脚本纯 ASCII |
| 执行策略 | 本机 `LocalMachine=AllSigned`，跑 `.ps1` 用 `-ExecutionPolicy Bypass`；若文件带 MOTW，`Unblock-File` 可解 |
| 密码 | 只从 `.env` 读，`.env` 已在 `.gitignore`；命令行 `-p` 会进 PSReadLine 历史 |
| `Out-File` 编码 | PowerShell 5.1 下先设 `[Console]::OutputEncoding = [Text.Encoding]::UTF8`，否则 Python 的中文输出全部乱码且不报错 |
| `Pets.json` 体量 | 3.9 MB，禁止打印原文；用 `tools/inspect_json.py` |
| BinData 外包装 | 数据在 `RocoDataRows` 下、字符串键；当数组读会得 0 条 |
| ~~`tables/` 与 `BinData/` 同名不同内容~~ | **10-26 更正：同名文件内容完全相同，`tables/` 只是精选 12 个文件的镜像；主源仍用 `pets`** |
| `PET_EGG_CONF` 的 weight | **蛋重（克），不是成体体重**；奖牌区间取 `PETBASE.weight_low/high` |

## 6. 新会话开场（数据维护 / 答辩准备）

```
先读 AGENTS.md、docs/HANDOFF.md、docs/00-facts.md、docs/02-data-dictionary.md、docs/DECISIONS.md、docs/09-data-maintenance.md。
当前阶段：P3–P12 已交付，进入数据维护与答辩准备。
本次任务：先跑 py -3.12 tools/import_all.py 与 tools/dbcheck.py 确认基线，再按 09 手册处理 data/overrides。
注意：多首领形态的分支映射按 D-025 处理（sprite_patch 显示名 + evolution_override delete/insert）。
```

## 7. 下一步路线

| 词包 | 产出 | 依赖 | 状态 |
|---|---|---|---|
| P3 | `docs/02-data-dictionary.md` | 本文件 §3 | ✅ 2026-10-26 |
| P4 | `db/schema.sql` + `docs/03-ER.md` | P3 + D-008/三个待定项 | ✅ 2026-10-27（v1.3）；2026-11-08 升 v1.4（13 CHECK，+`random_egg_ok`） |
| P5 | `docs/04-normalization.md` | P4 | ✅ |
| P6 | 导入管线 + `dbcheck.py` | P4 | ✅ |
| P7 | FastAPI 骨架 + `docs/05-api.md` | P4 | ✅ |
| P8–P10 | 三个核心查询 | P6/P7 | ✅ |
| P11 | 前端四页 | P7 | ✅ |
| P12 | 验收与答辩 | 全部 | ✅ 2026-10-30 |
| 维护 | 首领形态分支映射与人工纠错 | D-025 | ✅ 6 组已重连；深渊罗隐/高帽鹬者待补 |
| 发布 | 单端口生产模式 + `start_web.bat` 一键局域网 + `docs/10-deploy.md` | 前端 dist | ✅ 2026-10-30 本机 8000/局域网已验证；**决定不买服务器和域名**，课设用局域网演示 |
| 协作 | 组员 onboarding / 美术指南 / GitHub 发布 | 仓库 | ✅ 2026-12-08：`docs/12`、`docs/13`、`docs/14`、`publish_github.bat`、`tools/check_portraits.py`、`portraits/preview.html` |
