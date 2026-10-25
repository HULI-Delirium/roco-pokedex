# 交接单（prep-done）

> 本文件是「准备阶段」的终点与「开发阶段」的起点。新会话先读它，再读 `AGENTS.md` 和 `docs/00-facts.md`。
> 生成时间：2026-10-25 · 上游 commit `4f685ac`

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
3. **`tables/` 是裁剪版**（`PETBASE_CONF` 1065 条 vs BinData 约 2000 条），且缺 `PET_CONF`/`LEVEL_SKILL_CONF`，只作校验，不当数据源。

## 3. 五个待裁决口径（P3 的第一件事）

| # | 问题 | 卡住什么 |
|---|---|---|
| Q-A | 形态显示名拼接规则：`name` + `form` → `丢丢（火山附近的样子）`？有无例外 | 全站显示名、搜索 |
| Q-B | 家族以 `PET_EVOLUTION_CONF`（309 条链）还是 `pets.evolution_tree` 为准 | `family` 表、五层排序聚合 |
| Q-C | 技能学习面做到哪层：只做 `level` + `stone`，还是连 `blood_skill_*`（18 种血脉）与 `legendary_skill` 一起 | `sprite_move` 结构与数据量 |
| Q-D | `PET_CONF` 6708 条与 1065 只精灵的关系（实例 vs 种属） | 是否需要该表 |
| Q-E | 图鉴编号用哪个字段（`PET_HANDBOOK` 只有 347 条，覆盖不全） | 列表排序、编号搜索 |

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
| `tables/` 与 `BinData/` | 同名不同内容，别混用 |

## 6. 新会话开场（直接粘）

```
先读 AGENTS.md、docs/HANDOFF.md、docs/00-facts.md、docs/01-data-inventory.md。
本次任务：P3 数据字典。产出 docs/02-data-dictionary.md。
先回答 HANDOFF 第 3 节的 Q-A ~ Q-E 五个口径问题，每个都要「结论 + 字段路径 + 样例值 + 验证命令」四件套。
不确定的写「待验证」，不要猜。
```

## 7. 下一步路线（供参考）

| 词包 | 产出 | 依赖 |
|---|---|---|
| P3 | `docs/02-data-dictionary.md` | 本文件 §3 |
| P4 | `db/schema.sql` + `docs/03-ER.md` | P3 |
| P5 | `docs/04-normalization.md` | P4 |
| P6 | 导入管线 + `dbcheck.py` | P4 |
| P7 | FastAPI 骨架 + `docs/05-api.md` | P4 |
| P8–P10 | 三个核心查询 | P6/P7 |
| P11 | 前端四页 | P7 |
| P12 | 验收与答辩 | 全部 |
