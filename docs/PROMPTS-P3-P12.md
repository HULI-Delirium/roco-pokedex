# 开发阶段词包（P3–P12）

> 生成：2026-10-25 · 依据 `docs/HANDOFF.md`、`00-facts.md`、`01-data-inventory.md`、`DECISIONS.md`
> 适用范围：`D:\dev\roco-pokedex`。准备阶段（P0–P2）已完成，本文件从 **P3 数据字典** 开始。
> 每个词包 = 一次独立会话。开新会话 → 粘正文 → 替换 `{{}}` → 发送。

---

## 0. 环境体检（2026-10-25 实测，开工前先看）

| # | 项目 | 实测结果 | 判断 |
|---|---|---|---|
| E1 | 项目骨架 | `AGENTS.md`/`README.md`/`.gitignore`/`.env.example`/`docs/{00,01,DECISIONS,HANDOFF,源}`/`tools/probe_p3.py` 齐 | ✅ |
| E2 | 上游数据 | `data/upstream/public/data` 已就位（BinData 745 / pets 1065 / tables 12） | ✅ |
| E3 | MySQL | `C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe` 存在 | ✅（服务状态仍需命令确认） |
| E4 | Python | `C:\Users\BULI\AppData\Local\Programs\Python\Python312\python.exe` 存在 | ✅ |
| E5 | Node | `C:\Program Files\nodejs\node.exe` 存在 | ✅ |
| E6 | `.env` | **只有 `.env.example`，没有 `.env`** | ❌ P7 之前必须建，否则 `config.py` 按 D-004 会启动失败 |
| E7 | `db/schema.sql`、`db/verify.sql` | 全盘无 `.sql` 文件 | ✅ 符合预期（M1 还没开始） |
| E8 | `data/selected/` | ✅ **2026-10-26 已落地**：9 个文件 / 11.5 MB + `docs/selected-sha256.csv`（D-006） | ✅ |
| E9 | DSH 命令执行 | ✅ **2026-10-26 实测恢复正常**（`pwsh` 可执行，Python/MySQL 调用正常）；2026-10-25 的 `0xC0000142` 已消失 | ✅ |

### 0.1 E9（已解决，保留排查记录）

2026-10-25 全部 `pwsh` 调用报 `0xC0000142`；2026-10-26 新会话直接恢复，未定位到根因（推测为会话级 DLL/环境问题）。排查步骤留档：重启 DSH → 系统终端复测 → 查 `PATH` 长度与杀软隔离 → 兜底把四件事写成 `tools/*.ps1`。

### 0.2 开工前的三件事（30 分钟）

> 2026-10-26 状态：第 2 步（快照）已完成 → `data/selected/` 9 个文件 + `docs/selected-sha256.csv`；第 1 步（`.env`）与第 3 步（MySQL 连接确认）**仍待你执行**。

```powershell
# 1) 建 .env（密码从你自己的记录里取，不要贴进对话）
Copy-Item .env.example .env

# 2) 数据快照 + 指纹（D-006）
New-Item -ItemType Directory -Force data\selected | Out-Null
$files = 'PET_EGG_CONF','PETBASE_CONF','PET_EVOLUTION_CONF','PET_HANDBOOK','SKILL_CONF','LEVEL_SKILL_CONF','PET_INFO_CONF','PET_CONF'
foreach ($f in $files) { Copy-Item "data\upstream\public\data\BinData\$f.json" data\selected\ }
Get-FileHash data\selected\*.json -Algorithm SHA256 |
  Select-Object @{n='file';e={Split-Path $_.Path -Leaf}},Hash |
  Export-Csv docs\selected-sha256.csv -NoTypeInformation -Encoding utf8

# 3) 确认服务与连接（输出贴回来，进 00-facts）
Get-Service MySQL84 | Select-Object Name,Status
& 'C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe' -u roco -p roco -e "SELECT VERSION();"
```

顺手修一处文档：`README.md` 第 25 行还写着「数据尚未拉取」，已过期，改成当前状态。

---

## 1. 通用约定（每个包都成立）

**开场三句**（粘在正文最前）：

```
先读 AGENTS.md、docs/HANDOFF.md、docs/00-facts.md、docs/01-data-inventory.md。
用一句话复述任务与验收标准，列出 ≤6 步计划，等我确认再动手。
```

**交付标准**：命令 + 真实输出 + 可证伪的数字。没有输出的「已完成」一律打回。

**三条红线**：
1. 不许把 `Pets.json`（3.9 MB）或整个 BinData 打印进对话；要结构就用 `tools/inspect_json.py`，要细节就写一次性脚本只打印结论。
2. 不许凭印象写字段名。字段只能来自 `01-data-inventory.md` 或本轮实测输出，不确定写「待验证」。
3. 不许改冻结的验收断言（HANDOFF §4）来迁就实现。断言与规则冲突时停下报告，不许自行调和。

---

## 2. P3 · 数据字典（M0 收口）

**目的**：把「字段」翻译成「表列」，同时把 HANDOFF 的五个口径问题钉死。这是后面所有词包的唯一事实来源。

```
【任务】产出 docs/02-data-dictionary.md。只写文档：不写 schema、不写导入脚本、不建表。

前置阅读（按序）：AGENTS.md → docs/HANDOFF.md → docs/00-facts.md → docs/01-data-inventory.md → docs/DECISIONS.md

一、裁决口径（每条四件套：结论 / 字段路径 / 样例值 / 可复现命令与输出片段）

Q-A 形态显示名：pets.localized.zh.name（基础名）+ PETBASE_CONF.form（形态名）怎么拼？
    抽 30 条统计：有 form 的占比、拼完重名的条数、form 本身已是完整名或自带括号的例外条数。
    给出最终拼接函数（含空值、重复、含括号三种分支）与 5 条对照样例。
Q-B 家族口径：PET_EVOLUTION_CONF（309 条链）与 pets.evolution_tree 是否等价？
    抽 5 个家族逐成员比对（贴两边的成员 id 集合），结论写「用哪个、另一个作什么」。
Q-C 学习面层级：level[]（level_point→param 技能 id）与 machine_skill_group[] 是否覆盖
    pets.move_pool / move_stones？blood_skill_*（18 种）与 legendary_skill 各多少条命中，
    入不入库？给数据量与理由。
Q-D PET_CONF：6708 条的 base_id 去重数是多少？与 1065 只精灵是什么关系（实例 / 种属）？
    结论：这张表要还是不要，要的话用在哪。
Q-E 图鉴编号：PET_HANDBOOK 仅 347 条。PETBASE_CONF.pictorial_book_id 与 petfree_sort 的
    非空率、唯一性、与 1065 的覆盖比各是多少？最终用哪个字段当「图鉴编号」，排序键用什么。

Q-F（本轮新增，必须回答）蛋区间如何对齐到 sprite：
    PET_EGG_CONF.pet_id 同时存在 3001001 段与 99000001 段两套编号；
    pets/*.json.breeding.pet_id 在 3001 上等于 3001001，但在 3288 上是 3029004。
    请推导换算规则（是 ×1000+序号？还是按 species/base 编号？），给 5 只精灵的对照表，
    并明确：蛋预测返回候选时，用什么键映射回 sprite.id。

Q-G（本轮新增，必须回答）技能 id 空间：
    我实测 "7020360"（抓挠）与 "7180120" 都以键的形式存在于 SKILL_CONF.json，
    而 SKILL_CONF 另有 200000 段（GM 被动类）。请统计 SKILL_CONF 的 id 分段分布
    （2xxxxx / 7xxxxxx / 其他 各多少条），并回答：
    pets.move_pool[].id、LEVEL_SKILL_CONF.level[].param、PetSkillIndex.skills[].id
    是否同一空间、能否直接 JOIN SKILL_CONF、缺失率多少。

二、字段映射矩阵（本文件的主表）
列：目标表 | 目标列 | 类型 | 可空 | 源文件 | 源字段路径 | 转换规则 | 证据
要求覆盖 sprite / type / family / evolution / move / sprite_move / egg_sample 七张表的每一列。
转换规则必须具体到能照着写代码，例如：
    weight_low/1000 → DECIMAL(6,3)（克→千克，保留 3 位）
    NULLIF(TRIM(form),'') → form_name，且 'default' 归一为 NULL
    属性 id 一律取 pets.main_type.id（types.json 空间），禁用 PETBASE_CONF.unit_type

三、以源数据为准的取舍清单
列出「看起来能用、实际不能用」的字段或文件，逐条给反例。至少覆盖：
    TYPE_DICTIONARY（字段错位）、tables/（与 BinData 逐条相同，只是精选镜像）、moves.json（id 空间不同）、
    LocalizationStrings（全空）。

四、给 P4 的输入
7 张表的列级草案 + 主键 + 外键 + 空值策略 + 预计行数（来自本文件实测）+ 3 个待定项。

【硬约束】
- 每个数字都要能一条命令复现；贴不出输出的结论标「未验证」
- 新事实按 00-facts.md §5 追加到第 3 节并标日期，冲突写进 DECISIONS.md
- 两种方案都成立时，给 A/B + 各自影响，我来拍板，不许自己选

【验收】
1. Q-A ~ Q-G 七个问题全部有结论，没有一条是「存在」「可能」
2. 映射矩阵七张表每列都有源路径，或明确标「自建」
3. 「取舍清单」≥4 条，每条带反例
4. 文档内任意抽 3 个数字，我能复制你的命令跑出同样结果
5. 没有出现大段 JSON 原文
```

**常见翻车**：把 `01-data-inventory.md` 的「三句话」抄成结论。开头就要求它「复核而非引用」，并在验收里抽查。

---

## 3. P4 · ER 与 DDL（M1 上半）

```
【任务】M1 数据库设计。分两步：第一步只出设计稿，我确认后再写文件。

第一步：设计稿（不写任何文件）
输入：docs/02-data-dictionary.md 第四节、docs/源/工程方案.md 第四节。

a) Mermaid erDiagram：7 张表 + 基数（sprite-family、sprite-move 多对多、sprite-evolution 自引用）
b) 表字段表：列名 | 类型 | 约束 | 说明 | 来自字典哪一行
c) 索引清单：索引名 | 列 | 类型（普通/唯一/复合） | 支撑哪条查询
d) 视图 / 生成列 / 触发器清单：对象名 | 定义要点 | 服务哪个功能
e) 三个待定项的处置建议（来自 P3 第四节）

必须落实的硬约束（写在设计稿里逐条对应）：
- sprite.id 直接使用源 id（3001 / 3288），不自增——LEVEL_SKILL_CONF.id、pets 文件名都靠它对齐
- 形态是独立 sprite 行：base_name + form_name，普通形态 form_name 为 NULL，另存 display_name 供搜索
- attr1_id / attr2_id 引用 type.id（types.json 空间），attr2 可空
- type 表入库 19 条，但「首领」(id 19) 不是元素属性（00-facts D8）：说明它入不入库、入的话如何排除在属性筛选之外
- 种族值 6 列：hp / phy_atk / phy_def / mag_atk / mag_def / spd
- 蛋区间：weight_low/high（kg，已 ÷1000）、height_low/high（cm），说明取自 pets.breeding 还是 PET_EGG_CONF
- egg_sample.weight_bin / size_bin 为 STORED 生成列，DECIMAL 精确运算，禁用 FLOAT
- CHECK：attr1_id <> attr2_id、weight>0、size>0、learn_method='stone' OR learn_level IS NOT NULL
- v_medal_threshold、v_egg_stats、trg_egg_stats（可选）

第二步（我确认后）：写 db/schema.sql + docs/03-ER.md + db/seed/type_order.sql + db/verify.sql
- MySQL 8.0+ / utf8mb4_0900_ai_ci / InnoDB / 每表带 COMMENT
- 文件头 DROP ... IF EXISTS，可重复执行
- 属性顺序按 DECISIONS D-007 写入 seed（19 条，含「首领」的位置说明）
- verify.sql 可重复执行：输出各表行数 + 三条断言（属性不等、阈值区间合理、生成列取值）

【验收（贴真实输出）】
1. mysql -u roco -p roco < db/schema.sql 零报错
2. 再执行一次，仍零报错
3. SHOW CREATE TABLE sprite 中能看到 CHECK 与索引
4. 执行 db/verify.sql，贴完整输出
5. information_schema 里的列数 / 索引数与 docs/03-ER.md 对得上

【禁止】加 create_time/update_time/is_deleted；引入迁移工具；为了「更规范」把 sprite 再拆出 sprite_form 表；让应用层承担 CHECK。
```

**这一步的价值在于「第一步停下来」**。AI 很喜欢把 `sprite` 拆成 `sprite` + `sprite_form`，而你的答辩点恰恰是「形态是独立精灵记录」。设计稿先过目，返工成本最低。

---

## 4. P5 · 范式与设计说明（M1 下半）

```
【任务】写 docs/04-normalization.md，面向答辩。

输入：db/schema.sql、docs/03-ER.md、docs/02-data-dictionary.md、docs/源/工程方案.md 第九节

1. JSON → 3NF 的真实分解：挑 pets/3001.json 的 breeding 嵌套段（含 variants[] 与 egg 概率数组），
   用真实字段名画出「原始 → 1NF → 2NF → 3NF」的列变化，说明每一步消掉了哪个函数依赖。
   贴真实的一条数据，不要用抽象例子。
2. 逐表判定：每张表到第几范式，依据是「主键 → 非主属性」逐条列依赖，禁止一句话结论。
3. 刻意保留的冗余（若有）：说明为什么、怎么保证一致。
4. 五问的标准答案（每个 ≤120 字，能直接念）：
   - 形态为什么不单独建表？
   - 属性为什么不存 JSON / 逗号分隔？
   - 奖牌阈值为什么放视图而不是应用层？
   - 蛋区间为什么用生成列而不是程序算？
   - 技能学习面为什么拆中间表而不是给 sprite 加 JSON 列？
5. 如果我给的 schema 有不满足 3NF 的地方，直接指出并给改法，不要替我圆。

【验收】每个依赖判断都能对上具体列名；5 问答案里不出现「一般来说」；能指到 schema.sql 的行。
```

---

## 5. P6 · 导入管线（M2 上半）

```
【任务】实现 JSON → MySQL 导入，一条命令跑完，可重复执行，带对账。

输入：db/schema.sql、docs/02-data-dictionary.md、docs/01-data-inventory.md
产出：tools/import_all.py、tools/dbcheck.py、docs/import-report.md

源与去向（按 P3 结论执行，下列为默认口径）：
- sprite      ← pets/{id}.json（1065 个，逐个读，不用 Pets.json 当详情源）
                + PETBASE_CONF.form 补形态名 + P3 定下的图鉴号字段
- type        ← types.json（19 条，中文名取 localized.zh）
- family      ← P3 Q-B 的结论（PET_EVOLUTION_CONF 或 evolution_tree）
- evolution   ← evolution_tree.stages[]
- move        ← SKILL_CONF（按 P3 Q-G 的 id 分段结论过滤）
- sprite_move ← LEVEL_SKILL_CONF：level[] → ('level', level_point)、machine_skill_group[] → ('stone', NULL)
                LEVEL_SKILL_CONF.id 与 sprite.id 对齐，先验一次命中率
- egg_sample  ← tools/seed_egg_samples.csv（只放 20 条演示数据，明确标注「演示用，非真实样本」）

必须做到：
1. 幂等：可重复执行，行数不增不减。用「按批次 DELETE + 批量 INSERT」，说明为什么不用 REPLACE
2. 解包 BinData 的 RocoDataRows；遇到 LocalizationStrings 非空要处理（当前全空，断言即可）
3. 单位：蛋区间 weight_* ÷1000 转 kg（DECIMAL(6,3)），height_* 原样
4. 批量：每 500–1000 行 executemany；单条失败打印主键 + 原因，不许整体静默跳过
5. 对账：docs/import-report.md 表「表 | 源条目数 | 入库行数 | 差值 | 差值原因」，
   差值≠0 必须逐类解释（去重 / 缺主键 / 脏数据），禁止「可忽略」
6. tools/dbcheck.py：各表行数 + 跑 verify.sql + 3 条中文抽样（防乱码）+ 5 条外键孤儿检查
7. 日志落到 data/work/import-YYYYMMDD-HHMMSS.log

【验收（贴输出）】
1. 空库 → schema.sql → 导入 → 再导入一次：两次各表行数完全一致
2. import-report.md 每张表差值都有解释
3. SELECT id,name FROM sprite WHERE name LIKE '%治愈兔%' 有结果且不乱码
4. 故意插 attr1_id=attr2_id，被 CHECK 拒绝（贴报错）
5. sprite 行数 vs pets 文件数、sprite_move 行数 vs 源记录数，两个比值写清楚
6. 总耗时

【禁止】在导入里删「看起来异常」的业务数据（要报出来，不许静默清洗）；跳过外键裸插还不记录。
```

---

## 6. P7 · 后端骨架 + 接口契约（M2 下半）

```
【任务】FastAPI 骨架 + 接口契约。业务逻辑留空（返回 501），先把契约钉死。

技术：Python 3.12 / FastAPI / SQLAlchemy 2.x 同步 / PyMySQL / pydantic-settings / pytest

结构：
backend/app/{main.py, config.py, db.py, models/, api/, schemas/, sql/}
backend/requirements.txt
backend/tests/

必须交付：
1. config.py：只从环境变量读（D-004），缺 ROCO_DB_URL 直接启动失败，不许有默认密码
2. db.py：engine + session 依赖，连接池参数写明理由
3. GET /health → {"status","db","version"}，db 项真执行 SELECT 1
4. GET /api/meta/types → 属性列表按 sort_order（前端启动依赖）
5. 统一错误响应 {"code","message","detail"}，不漏堆栈
6. 分页封装 page/size → {items,total,page,size}
7. docs/05-api.md：四个功能对应的 5 个接口，写清路径/入参/出参/错误码/示例 JSON，
   实现留 501。这是 P8–P11 的共同契约
8. pytest：health 200 且 db=ok（连 roco_test，不 mock）

【验收】贴 /docs 可打开、/health 的 curl 输出、pytest -q 输出；
写脚本比对 ORM 模型字段与 information_schema，贴差异（应为 0）。

【禁止】async SQLAlchemy；repository/service 三层空壳；Docker；给 P8 之前就写业务 SQL。
```

---

## 7. P8 · 属性分层筛选（M3，最硬的一块）

> ⚠️ **开工前必须先解决一处断言冲突**（见下方「冲突」）。这正是本包的第一步。

```
【任务】实现属性分层筛选，一条 SQL 完成打分与排序，Python 只做参数绑定。

第一步：核对规则自洽性（不写代码）
HANDOFF §4 冻结了两张表：
  选(火,草) → A(火草), B(纯火), C(纯草), D(火水), E(草地)，F(水地) 不返回
  选(火,NULL) → A, B, D
但工程方案 §4.4 的 tier 定义是：tier1 双全中；tier2 hit=1 且 attr2 为空；tier3 hit=1 且混了别的。
按此定义，选(火) 时 B 属 tier2，A/D 属 tier3 → 顺序应为 B, A, D，与冻结表矛盾。
请指出这处矛盾，给出两种可选规则及各自输出（含组内排序键），等我在 DECISIONS.md 里拍板。
不要自行选一个，也不要改冻结表。

第二步（我拍板后）：db/queries/sprite_filter.sql
参数 :sel1 / :sel2（NULL 表示只选一个），用 SET @sel1='火', @sel2='草' 可在 mysql 客户端直接跑。
排序键：tier, 组间序（命中属性在点选序列中的下标）, 组内序（另一属性 type.sort_order）, sprite.id

第三步：造数据断言（roco_test）
插 6 条覆盖全部分支的 sprite：A 火+草 / B 纯火 / C 纯草 / D 火+水 / E 草+地 / F 水+地
pytest 断言：选(火,草) → 返回顺序 A,B,C,D,E（F 不出现）
断言：选(火,NULL) → 按拍板后的规则给期望值
用真实 MySQL 读，不 mock

第四步：GET /api/sprites?keyword=&attr1=&attr2=&season=&page=
返回按 tier 分组：[{tier:1, items:[...]}, ...]，前端据此画分割线

【验收（贴输出）】
1. 一条完整 SQL 原文 + EXPLAIN（type / rows / Extra）
2. pytest 两条断言的真实输出
3. 真实库抽查：选(火,草) 前 10 条，精灵名 + 属性，逐行核对
4. 解释为什么不用 UNION ALL 拼五段（或为什么用了）

【禁止】Python 里 sorted() 分层；为一次查询建临时表；SELECT * 再丢字段。
```

---

## 8. P9 · 精灵详情与技能反查（M3）

```
【任务】两个接口，先给 SQL 再包 API。

1. GET /api/sprites/{id}
   返回：基础信息、种族值、属性（中文名）、进化链、奖牌阈值（join v_medal_threshold）、
        学习面（level/stone 两组，level 按 learn_level 升序）
   要求：两条同 base_name 不同 form_name 的精灵互不串数据（贴对照）
   要求：固定查询次数，禁止 N+1（贴 SQL 条数）

2. GET /api/moves/{id}/learners
   返回 {self:[...], stone:[...]}，用 EXISTS 半连接，不要 JOIN 出重复行
   组内按家族聚合，再按 type.sort_order、图鉴编号排序
   测试：技能「偷袭」（若库中不存在，改用 P3 里确认存在的同类技能，并说明换了哪个、为什么）

【验收】
1. 两个接口的 SQL + EXPLAIN
2. 「偷袭」实际返回前 10 条 + 总条数，与参考产品对照说明差异
3. 证明无重复行：同一精灵在结果中出现次数为 1（贴计数 SQL）
4. 详情接口本地响应时间（ms）
5. 说明为什么选 EXISTS 而不是 JOIN + DISTINCT
```

---

## 9. P10 · 蛋预测（M3）

```
【任务】POST /api/egg/predict {weight(kg), size(cm)}。先定口径，再写代码。

第一步：奖牌阈值的分母从哪来？（必须先回答）
「体重落在本族区间前 2% 为大块头、后 2% 为小不点」需要一个「本族体重区间」。
检查三个候选来源，各给覆盖数与合理性判断：
  a) PET_EGG_CONF 的 weight_low/high（蛋重，非成体体重）
  b) pets.breeding.weight_low/high
  c) PET_INFO_CONF.weight_percent（百分比参数，非区间）
都不合适就说明：阈值改用蛋样本统计反推，并写清反推公式与最小样本量。
结论写进 DECISIONS.md 再动手。

第二步：三层降级
L1 精确分箱（weight_bin/size_bin 全等），GROUP BY hatched_sprite_id，HAVING COUNT(*)>=5，取前 5
L2 (±1 bin, ±1 bin) 九宫格，HAVING COUNT(*)>=5
L3 返回 {"level":3,"n":0,"candidates":[]}，附最近 3 个非空分箱的 n，供前端提示

返回：{level, n, candidates:[{sprite_id, name, form_name, display_name, count, ratio, medal:{big_min,small_max}}]}

要求：
1. 分箱口径与生成列完全一致（0.25 kg / 0.5 cm），前端不重算
2. ratio 三位小数
3. 冷门区间必须返回 L3，不许编低概率
4. weight/size 非法值返回 422

【验收】
1. 造 30 条样本覆盖 3 个分箱，L1/L2/L3 各贴一次真实响应
2. 回测：随机抽 20 条，用其余样本预测，报 top1 命中数与命中率（低了就低了，如实写）
3. EXPLAIN 显示 (weight_bin,size_bin) 复合索引被使用
4. weight=0 / -1 / 1e6 的响应
```

---

## 10. P11 · 前端（M4）

```
【任务】Vue 3 + Vite 四个页面，按 docs/05-api.md 对接。

1. 图鉴列表：搜索（名字/编号/关键字）、属性多选（最多 2，选第 3 个自动移除最早选的）、
   赛季下拉（可空）、结果按 tier 分组（组标题 + 计数）
2. 精灵详情：信息卡 + 种族值条 + 进化链 + 技能两 tab（升级/技能石）+ 奖牌阈值
3. 蛋预测：重量/尺寸 → 概率条（标 n）→ 每候选附阈值；L3 时明示「数据不足」并给最近分箱的 n
4. 技能查询：搜索 → 详情卡 → 本身可学 / 技能石可学 两组名单

工程：
- src/api/ 集中封装 + 统一错误提示
- 每页 loading / empty / error 三态
- vite proxy 指后端，不写死域名
- 1280 宽下无横向滚动

【验收】npm run build 输出；四页截图，重点截「选第 3 个属性」的瞬间；
网络面板里请求参数与响应各贴一例。
```

---

## 11. P12 · 验收与答辩（M5）

```
【任务】收口。

1. docs/06-test-plan.md：四功能各 ≥3 条用例，表格「编号 | 前置数据 | 操作 | 期望 | 实际 | 通过」，
   期望必须具体到顺序 / 条数 / n 值，禁止「正常显示」
2. 全量回归：pytest + 前端手测，贴一次完整输出
3. 三方对账：源条目数 / 入库行数 / 页面可见数，差异逐条解释
4. 答辩材料：
   - 知识点 → 文件 + 行号 的映射表（ER/范式/视图/索引/聚合+HAVING/CHECK/生成列/事务/触发器/EXISTS）
   - 3 分钟演示脚本：点什么、看什么、说什么
   - 5 个预判提问 + 30 秒答案
5. 清理：删调试代码与注释掉的旧实现；README 补「从零跑起来」，用 data/selected 里的快照而非 upstream

【验收】找个没参与的人照 README 在 15 分钟内跑起来；用例表里没有「待验证」；
每个知识点都能指到具体文件行号。
```

---

## 附录 A · 打回话术

| 症状 | 一句话 |
|---|---|
| 说「已实现」无输出 | 「贴命令和真实输出，不要描述。」 |
| 字段名对不上 | 「这个字段在哪一行？贴 grep 结果。」 |
| SQL「应该可以」 | 「现在就执行，报错原文贴出来。」 |
| 顺序可疑 | 「贴这个查询前 10 条完整结果。」 |
| 偷改测试 | 「测试恢复原状，改实现。」 |
| 自行调和矛盾 | 「停下。矛盾写进 DECISIONS.md，给 A/B 方案，我拍板。」 |
| 回答太泛 | 「不要方法论，给我这个项目里的文件和行号。」 |
| 反复试错 | 「列出试过的 3 条路和失败原因，给 2 个新方向。」 |

## 附录 B · 与现有文档的已知偏差

| # | 位置 | 问题 | 状态（2026-10-26） |
|---|---|---|---|
| 1 | `HANDOFF §4` | 单选断言 `A,B,D` 与 tier 定义推出的 `B,A,D` 矛盾 | ✅ 2026-10-26 拍板 A（保 `A,B,D`），实现特例与验证方式见 `DECISIONS` D-008 |
| 2 | `README.md` L25 | 仍写「数据尚未拉取」 | ✅ 已改 |
| 3 | `01-data-inventory.md §3` | 只有 Q-A~Q-E，缺蛋区间对齐（Q-F）与技能 id 空间（Q-G） | ✅ 已补，并在 `02-data-dictionary.md` 全裁 |
| 4 | `data/selected/` | 空，D-006 未落地 | ✅ 已落地（9 文件 + sha256） |
| 5 | `.env` | 不存在 | ❌ 待你建（0.2 第 1 步） |
| 6 | `SKILL_CONF` | 7020360/7180120 均在表内（另有 2xxxxx 段） | ✅ 已裁：同一空间，530/530 命中；`moves.json` 才是另一套 |
| 7 | `工程方案 §3` | **`PET_EGG_CONF` 被当成成体体重喂给奖牌视图** | ✅ 已改：v1.2 C1，改用 `PETBASE_CONF.weight_low/high` |

## 附录 C · 排期（6 周 / 压缩到 3 周）

| 周 | 词包 | 里程碑 |
|---|---|---|
| W1 后半 | P3 | 字典定稿，Q-A~Q-G 全裁 |
| W2 | P4、P5、P6 | schema 可执行、数据入库且对账平 |
| W3 | P7、P8 | 契约冻结、分层排序断言过 |
| W4 | P9、P10 | 四接口全通 |
| W5 | P11 | 四页可用 |
| W6 | P12 | 答辩材料齐 |

3 周压缩：P3 与 P4 合并成两天；前端只做图鉴列表 + 蛋预测两页；答辩火力集中在 P8 的 SQL 与 P10 的降级链。

## 附录 D · 双人分工

- 甲：P3、P4、P5、P6、P10（口径与分箱）、P12（对账）
- 乙：P7、P8、P9、P11、P12（用例与演示）
- 共同：P3 的 Q-B、Q-C、Q-F 必须一起过，否则 P4 返工
