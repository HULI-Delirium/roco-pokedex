# 决策记录（轻量 ADR）

> 每条写四件事：**结论 / 理由 / 放弃的备选及原因 / 影响面**。
> 只记「会改变实现」的决定，不记日常琐事。
> 被推翻的决策不要删，标「已废止」并指向新的那条——答辩时「为什么没选另一个」是高频道问题。

---

## D-001 技术栈锁定

- **结论**：MySQL 8.x + Python 3.12 + FastAPI + SQLAlchemy 2.x（同步）+ PyMySQL + Vue 3 + Vite + pytest。
- **理由**：课设评分权重在数据库层；FastAPI 自动出 `/docs`，答辩演示省事；Vue 3 + Vite 起项目快。
- **放弃**：Django（ORM 把 SQL 全包住，看不到手写查询，与评分点冲突）；PostgreSQL（课程要求 MySQL）；TypeScript（对 1–2 人 6 周的项目是纯负担）。
- **影响**：P7 之后不再讨论框架选型。
- 2026-10-25 · 生效

## D-002 MySQL 用「手工初始化 + Windows 服务」，不走 MySQL Installer

- **结论**：`mysqld --initialize-insecure` 初始化 + `--install MySQL84` 注册服务，配置写 `C:\ProgramData\MySQL\MySQL Server 8.4\my.ini`。
- **理由**：本机根本没装 Installer（实测），但 8.4.9 的二进制已就位；手工三步可复现、可写进文档、不需要 GUI 点击。
- **放弃**：winget 安装 Installer 再图形配置——依赖人肉点选，换台机器就复现不出来，也不适合写进答辩材料。
- **影响**：改配置要改 `my.ini` 后 `Restart-Service MySQL84`；`basedir/datadir` 已固定在上述路径，迁移时两个路径一起动。
- 2026-10-25 · 生效

## D-003 双库：`roco`（演示）+ `roco_test`（测试）

- **结论**：两个 schema，同一账号 `roco@localhost` 均有全部权限。
- **理由**：pytest 和导入重跑可以随意清表，不污染演示数据，省掉「先备份再试」的来回。
- **放弃**：单库 + 事务回滚——跨进程的测试脚本不在一个事务里，回滚不了。
- **影响**：所有连接串分两个变量（`ROCO_DB_URL` / `ROCO_DB_TEST_URL`）；pytest 只许连 `roco_test`。
- 2026-10-25 · 生效

## D-004 密码只从 `.env` 读，禁止出现在命令行和脚本里

- **结论**：`.env` 存真实密码且不进 git；只提交 `.env.example`。脚本用 `pydantic-settings` 读取。
- **理由**：本次环境配置中密码已进过 PowerShell 命令历史（`-p`/`--password=` 会落 PSReadLine 历史文件）。一旦抄进脚本或 README，就会跟着仓库走。
- **放弃**：把密码写进 `db/schema.sql` 注释——最容易被复制粘贴带出去。
- **影响**：P7 的 `config.py` 一律从环境变量取；缺变量就启动失败，不许有默认密码兜底。
- 2026-10-25 · 生效

## D-005 `docs/源/` 保留中文目录名与文件名

- **结论**：目录用 `docs/源/`，两份原始文档保留中文名（`工程方案.md`、`项目介绍.docx`）。
- **理由**：词包 P0–P12 全部按 `docs/源/工程方案.md` 这个路径引用，改名会让后续所有 prompt 失效。
- **放弃**：改成 ASCII（`docs/source/design.md`）——路径更干净，但会打断已有词包。
- **影响**：`bootstrap.ps1` 用码点拼中文路径，保持脚本纯 ASCII，避免 PowerShell 5.1 把 BOM-less UTF-8 当 ANSI 解码。
- 2026-10-25 · 生效

## D-006 数据目录三分：`raw` / `work` / `selected`

- **结论**：`data/raw/`（上游原始，只读）、`data/work/`（清洗中间产物）、`data/selected/`（实际用到的文件快照 + sha256 + 抓取日期）。
- **理由**：上游仓库会更新。答辩时被问「数据为什么和昨天不一样」是灾难；快照 5 分钟的成本能省一整晚排查。
- **放弃**：直接引用 `data/upstream/`——它是可变的工作副本，不是证据。
- **影响**：`raw/`、`upstream/` 不进 git；`selected/` 的清单表格进 `docs/01-data-inventory.md`。
- 2026-10-25 · 生效

## D-007 属性 `sort_order` 自建

- **结论**：19 条属性的固定顺序（水火草地萌…）由 `db/seed/type_order.sql` 定义，作为唯一来源。
- **理由**：源数据只有属性集合，没有顺序；而「组内按固定顺序排」是产品规则，也是分层排序的实现依赖。
- **放弃**：按属性名字典序 / 按 id 升序——两者都"能跑"，但不如按需求文档给的参考序自然。
- **补充（2026-10-26 用户确认）**：**顺序本身不重要，只要固定即可**。因此不再纠结核对参考产品的展示序（`00-facts` V5 关闭），`db/seed/type_order.sql` 就是唯一真源。
- **影响**：`sprite` 分层排序的第三排序键直接取 `type.sort_order`；改顺序只改这一个文件。
- 2026-10-25 · 生效

## D-008 单选（只选 1 个属性）时的分层口径 —— ✅ 已拍板：方案 A（保冻结表）

- **结论（2026-10-26 用户拍板）**：保留 `HANDOFF §4` 的冻结断言 `选(火) → A, B, D`，即"火草（双属性含火）"排在"纯火"前，"纯火"排在"火水"前。
- **冲突（已报告，未自行调和）**：工程方案 §4.4 的 `hit=2→tier1` 公式在单选时给 `B, A, D`；冻结表那句"tier 全部降级，纯火在前"也与 `A, B, D` 的字面顺序相悖。用户选择"保 A,B,D"。
- **实现口径（P8 用）**：`|S|=2` 走原公式；`|S|=1` 时
  - tier 1：双属性且"另一属性"在 `type.sort_order` 中位于命中属性之后（火+草 → 草 3 > 火 2）；
  - tier 2：纯属性；
  - tier 3：双属性且另一属性位于命中属性之前（火+水 → 水 1 < 火 2）。
  组内按另一属性 `sort_order` 升序、`sprite.id`。
- **诚实标注**：这条单选规则是为满足冻结表而定的一条特例，**不是通用公式的自然结果**（按"双属性优先"会得到 `A, D, B`）。P8 会用 6 条造数据把 `A,B,D` / `A,D,B` / `B,A,D` 三种输出各跑一遍，作为答辩时的"需求如何落到 SQL"的素材；若要改成"纯火最前"，只需改一个 `CASE`。
- **影响**：P8 第一步、`docs/06-test-plan.md` 断言、前端分组标题。
- 2026-10-25 提出 · 2026-10-26 拍板 A

## D-009 精灵主源改为 `pets/{id}.json`，BinData 只补四类字段

- **结论**：`sprite` 从 `pets/*.json` 导入；BinData 只取 `PETBASE_CONF.form`（形态名）、`PETBASE_CONF.weight_*/height_*`（成体区间）、`pictorial_book_id`（图鉴号）、`LEVEL_SKILL_CONF`（学习等级）。`PET_CONF`/`PET_EVOLUTION_CONF`/`PET_HANDBOOK`/`moves.json` 均不作主源。
- **理由**：实测 `pets` 含属性、6 项种族值、进化树、内嵌完整技能对象、`implemented`；`PET_CONF` 只有 5 个字段（6708 行 / 798 个 `base_id`）；`moves.json` 与 `SKILL_CONF` id 空间零交集。
- **放弃**：以 `PET_CONF` 为精灵主表（字段不够、实例与种属混淆）。
- **影响**：T0.1/T2.1 的源清单；工程方案 v1.2 §3。
- 2026-10-26 · 生效

## D-010 奖牌区间取 `PETBASE_CONF` 成体体重（推翻 v1.1 的 `PET_EGG_CONF`）

- **结论**：`v_medal_threshold` 的分母 = `sprite.body_weight_min/max`，来源 `PETBASE_CONF.weight_low/high ÷ 1000`；`PET_EGG_CONF` 只表示蛋重/蛋尺寸。
- **理由**：实测喵喵蛋 1267–1840 g / 23–31 cm，成体 3620–4600 g / 53–75 cm；`MEDAL_CONF` 1001 的定义是"本种群内体型最大的精灵"，分母必须是成体体型。用蛋重判成体体型，量纲对、语义错。
- **放弃**：`PET_INFO_CONF.weight_percent`（是百分比参数，不是区间）；用蛋样本反推（300–500 条估不出 2% 分位）。
- **影响**：工程方案 v1.2 C1；T3.4 的算例；蛋预测返回的 `medal` 字段。
- 2026-10-26 · 生效

## D-011 家族用 `pets.evolution_tree` 并查集（508 个）

- **结论**：家族 = `evolution_tree.stages[].monsters[].id` 的连通分量，508 个（297 个单成员，最大 19）；`family.root_sprite_id` = 分量内最小 `sprite.id`。
- **理由**：`PET_EVOLUTION_CONF` 309 条链只覆盖 663/1065，且形态并链口径与 `pets` 不一致（丢丢：树 6 成员 vs 链 3 成员；圣水守护不在任何链里）。
- **放弃**：用 `species_id` 当家族（同一进化链上每级 `species_id` 不同：喵喵 2 / 喵呜 3 / 魔力猫 4）。
- **影响**：`family` 表、五层排序的家族聚合、P6 导入顺序。
- 2026-10-26 · 生效

## D-012 图鉴号用 `pictorial_book_id`，可空且非唯一

- **结论**：`sprite.handbook_no ← PETBASE_CONF.pictorial_book_id`（554/1065 非空，去重 375）；不建 `PET_HANDBOOK` 表；排序 `ORDER BY (handbook_no IS NULL), handbook_no, sprite.id`。
- **理由**：`PET_HANDBOOK` 347 条只覆盖 505 只，且其 `id` 与 `pictorial_book_id` 不同空间；`petfree_sort` 只有 9 个取值，是排序桶。
- **放弃**：用 `PET_HANDBOOK.id` 当编号（覆盖不足、空间不同）。
- **影响**：列表排序、编号搜索、P9 详情页。
- 2026-10-26 · 生效

## D-013 学习面增加 `pool` 口径（有技能池、无学习等级）

- **结论**：`sprite_move.learn_method ∈ ('level','stone','pool')`；223 只精灵（其中已实装 60 只）有 `move_pool` 但无 `LEVEL_SKILL`，记为 `pool`、`learn_level=NULL`；CHECK 改双向。
- **理由**：`level[]` 8211 条 ⊆ `move_pool`、`machine[]` 9035 条 ⊆ `move_stones`，说明技能池是超集；整只缺 `LEVEL_SKILL` 是源数据缺口，不是"不可学"。
- **放弃**：丢掉这 223 只的学习面（会丢 2866 行真实可学技能）；把 `learn_level` 填 0（脏数据）。
- **影响**：`sprite_move` 主键三列、CHECK、P9 详情页"等级未知"展示。
- 2026-10-26 · 生效

## D-014 蛋区间不建外键，候选只认 `egg_sample.hatched_sprite_id` —— ❌ 已废止（v1.3）

- ~~**结论**：`PET_EGG_CONF` 不入库（或仅作参考展示），`egg_sample` 不做 `pet_egg_id` 外键。~~
- **废止原因**：2026-10-27 实测证明蛋区间在 `pets.breeding.variants[]`，且**存在可用的归属规则**（id 前缀 + 0.35/0.40 比值，覆盖 180/298）；`egg_sample` 采集方案整体取消。
- **现行决策**：见 D-016（单潜变量反解）、D-017（取消样本）、D-018（归属规则与覆盖率）。
- 2026-10-26 提出 · 2026-10-27 废止

## D-015 显示名：`首领形态` 只作标签，不拼进名字

- **结论**：`display_name` 三档——`form_name` 为空 → `base_name`；`form_name='首领形态'` → `base_name`（**不拼后缀**）；其他地域形态 → `base_name（form_name）`。`is_leader_form` 单独出"首领"徽章。
- **理由**：BWIKI 卡片是「名字 + 标签」结构（`圣光迪莫` + `首领形态`）；我们 76 条 `form='首领形态'` 记录的 `base_name` 本身已是全名，拼成"圣光迪莫（首领形态）"是冗余。用户 2026-10-26 确认按 wiki 格式。
- **放弃**：统一拼后缀（重名从 62 个降到 43 个，但名字冗余、与游戏内显示不一致）。
- **影响**：`sprite.display_name`、列表/详情页展示、搜索（按 `display_name` 模糊匹配）。
- 2026-10-26 · 生效

## D-016 蛋反解：单潜变量 t 模型（推翻"分箱概率"）

- **结论**：蛋重 → `t = (w − weight_min) / (weight_max − weight_min)` → 成体重/身高线性插值；`t ≥ 0.98` 大块头、`t ≤ 0.02` 小不点；尺寸只做残差弱确认（±0.6 cm）。概率只表达"是哪个种族"（区间重叠），不表达"是不是大块头"。
- **理由**：该游戏孵化无随机数，蛋的位置直接映射出生精灵的位置。三枚实蛋（19.577/19.618/19.678 kg → 49.02/49.09/49.20 kg）复算：t = 98.340%/99.001%/99.968%，成体重误差 ≤0.003 kg；由成体反算的 t 与由蛋算出的 t 差 ≤0.032 个百分点。尺寸预测 32.85/32.91/33.00 全部显示 33 → 顶部无分辨率。
- **放弃**：分箱统计 + 样本 + `HAVING n≥5`（为一个不存在的随机过程建概率模型，"概率的随机来源是什么"答辩答不出）。
- **影响**：`/api/egg/solve`、`sprite_egg_range`、`v_egg_medal`、P10/P11；`egg_sample`/`v_egg_stats` 废弃。
- 2026-10-27 · 生效

## D-017 取消手工蛋样本采集，改 3 条回归用例

- **结论**：不做 300–500 条手工样本；`egg_case` 存 3 条 2026-10-27 实测蛋（阿米亚特 3014，三枚均"大块头"），只用于回归断言。
- **理由**：① 育种蛋跟随母本、蛋名写明种族，**种族已知**，无预测价值；② 未知蛋无父母、孵出即终局，**不产生"预测-答案"配对**；③ 单账号 3 槽、打底 1 小时，300 条 ≈ 100 小时纯孵化，不可行。
- **放弃**：玩家回传累积样本（已有同类工具证明玩家几乎不回传；留作可选扩展）。
- **影响**：P6 不再有样本导入；P10 的验收改为"三蛋回归"而非回测命中率。
- 2026-10-27 · 生效

## D-018 蛋区间归属规则（前缀 + 比值）—— ✅ 已拍板：方案 B（219 条 + 质量标记）

- **结论（规则）**：蛋区间取 `pets.breeding.variants[]`，归属 = `variant.id DIV 1000`（7 位）或 `DIV 10000`（8 位）等于 `sprite.id`；名字字段不用。比值 `weight_min ≈ 0.35×body_weight_min`、`weight_max ≈ 0.40×body_weight_max`（±1%）只作质量标记，不作过滤。
- **实测（2026-10-27，`tools/probe_egg_range.py`）**：298 只有 variants / 3690 条；前缀命中 609 条 / 219 只；去重后 **219 条**入库（每只 1 条）。
- **用户拍板（2026-10-27）**：选 **B** —— 219 条全部入库，比值偏离的 **39 条**标记为 `suspect`（`v_egg_range_qc`），蛋反解只用 `quality='ok'` 的 **180 条**。理由：多覆盖 39 只，同时保留可疑数据供复核，不静默删除。
- **实现**：`sprite_egg_range` 219 行；`v_egg_range_qc`（ratio_min / ratio_max / quality）；`docs/import-report.md` 列出 39 条可疑样例。
- **放弃**：A（只入 180 条，少 39 只覆盖）；按名字模糊匹配（只多找回 1 只）。
- **影响**：`sprite_egg_range` 行数 219、`/api/egg/solve` 候选过滤条件、P6 对账（3690 → 609 → 219）。
- 2026-10-27 · 生效

## D-019 前端头像：使用仓库自带 `assets/webp/friends`，按 slug 映射

- **结论**：用上游仓库 `public/assets/webp/friends/JL_<slug>.webp`（621 张）做精灵头像；`tools/fetch_portraits.py` 压成 **256px webp** 输出到 `frontend/public/portraits/<slug>.webp` + `manifest.json`；前端按 `sprite.name` 拼 URL，**缺图回退到"首字 + 属性色块"**。
- **理由**：用户 2026-10-30 选方案 B。仓库自带头像命名与 `pets.name` 一致，已实装 slug 覆盖 **483/498（97%）**，不需要改 schema、不需要爬 wiki；压缩后总体积从 40.8 MB 降到 **7.4 MB**（622 个文件，平均 12 KB）。
- **放弃**：A 方案（纯 CSS 无图）；从 BWIKI 抓 633 页图（慢且不礼貌）；原图直出（git 仓库 40 MB+）。
- **合规**：素材版权归腾讯，用户确认仅课设自用、不公开部署；README 写明来源与限制。
- **影响**：P11 图鉴卡/详情页；仓库新增 `frontend/public/portraits/` 静态资源（622 个文件 / 7.4 MB）。
- 2026-10-30 · 生效
