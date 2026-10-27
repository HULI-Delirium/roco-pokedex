# 开发阶段词包（P3–P12）· v2

> 2026-10-27 修订。**相对 v1 的实质变化**：蛋模型由「分箱概率 + 样本」改为「单潜变量 t 反解」（工程方案 v1.3，C11–C14）。
> **进度**：P0–P4 已完成（`02-data-dictionary.md`、`db/schema.sql` v1.2 连跑两次零报错）。
> 本文件把 P3/P4 保留为「已完成 + 补丁」，**P5 起为待执行**。新增 **附录 E：其他会话必须回看核对的清单**。
> 每个词包 = 一次独立会话。开新会话 → 粘正文 → 替换 `{{}}` → 发送。

---

## 0. 环境体检

| # | 项目 | 实测结果 | 判断 |
|---|---|---|---|
| E1 | 项目骨架 | `AGENTS.md`/`README.md`/`.gitignore`/`.env.example`/`docs/`/`tools/` 齐 | ✅ |
| E2 | 上游数据 | `data/upstream/public/data`（BinData 745 / pets 1065 / tables 12） | ✅ |
| E3 | MySQL | `C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe` | ✅ |
| E4 | Python | `...\Programs\Python\Python312\python.exe` | ✅ |
| E5 | Node | `C:\Program Files\nodejs\node.exe` | ✅ |
| E6 | `.env` | 2026-10-26 已建（含真实密码，已 gitignore） | ✅ |
| E7 | `db/schema.sql`、`db/verify.sql` | v1.2 已落地，空库连跑两次零报错 | ✅（**v1.3 需增补，见 P4 补丁**） |
| E8 | `data/selected/` | 9 个文件 + `docs/selected-sha256.csv` | ✅ |
| E9 | DSH 命令执行 | 2026-10-26 恢复；**2026-10-27 本会话再次 `0xC0000142`** | ⚠️ 会话级、会复发 |

### 0.1 E9 的处理

2026-10-25 全线 `0xC0000142` → 10-26 新会话自愈 → 10-27 又出现。**不能指望它一直好**：

1. 每个需要执行的任务，先跑 `echo ok` 确认；不通就把命令清单交给用户在你自己的终端跑，把输出贴回会话。
2. 兜底：把「建表 / 导入 / 自检 / 启动」写成 `tools/*.ps1`，外部终端双击可跑。
3. **不要**在 shell 不通时写「应该可以」——这违反 AGENTS.md §6。

---

## 1. 通用约定

**开场三句**：

```
先读 AGENTS.md、docs/HANDOFF.md、docs/00-facts.md、docs/01-data-inventory.md、docs/02-data-dictionary.md。
用一句话复述任务与验收标准，列出 ≤6 步计划，等我确认再动手。
```

**交付标准**：命令 + 真实输出 + 可证伪的数字。没有输出的「已完成」一律打回。

**四条红线**：

1. 不许把 `Pets.json`（3.9 MB）或整个 BinData 打印进对话。
2. 不许凭印象写字段名；不确定写「待验证」并给验证命令。
3. 不许改冻结的验收断言来迁就实现（含 §4.5 的三枚实蛋数据）。
4. **不许把模型假设藏起来**。涉及蛋反解的任何输出，必须同时给出「假设」与「拟合残差」，不许只给一个百分比。

---

## 2. P3 · 数据字典（✅ 已完成 2026-10-26）

已裁：Q-A 显示名、Q-B 家族（`evolution_tree` 并查集 508）、Q-C 学习面（`level`/`stone`/`pool`）、Q-D `PET_CONF` 不入库、Q-E 图鉴号（`pictorial_book_id`，可空非唯一）、Q-G 技能 id 同一空间（530/530）。

### 2.1 【补丁】P3-Patch：Q-F 结论修正 + 三枚实蛋

**为什么要改**：Q-F 原结论是「蛋区间与 sprite 无可靠外键，不建映射」。2026-10-27 的三枚实蛋证明**存在可用的归属规则**，只是当年查的是 `breeding.pet_id`，而不是 `variants[].id`。

```
【任务】修订 docs/02-data-dictionary.md 的 Q-F 与 §2.7，写进三枚实蛋的实测结论。只改文档。

修订一：Q-F「蛋区间对齐」
结论由「无可靠外键、不建映射」改为：
  1. 蛋区间来自 pets/{id}.json → breeding.variants[]，不需要 PET_EGG_CONF；
  2. 归属规则 = variants[].id DIV 1000 == sprite.id
     证据：阿米亚特 3014 ← variant 3014001 ✓；breeding.pet_id=3011003 → 3011 ✗
  3. 交叉校验 = weight_min ≈ 0.35×body_weight_min、weight_max ≈ 0.40×body_weight_max
     证据：喵喵 1267/3620=0.350、1840/4600=0.400；阿米亚特 13475/38500=0.350、19680/49200=0.400
     反例：3011003 的 25900–36800 对 38500–49200 得 0.67/0.75 → 不属于 3014
  4. 名字字段不可信（已有 252/298 反例），不得用于归属。

修订二：§2.7 表定义
  egg_sample（300–500 行）→ 拆成两张：
    sprite_egg_range：id, sprite_id, variant_id, weight_min/max(kg), height_min/max(cm), hatch_seconds
      3690 条 / 298 只；UNIQUE(variant_id)；索引 (weight_min, weight_max)
    egg_case：id, weight_kg, size_cm, hatched_sprite_id, expected_medal, note
      3 条（2026-10-27 实测），是回归用例不是训练集。

修订三：§4 行数表与「给 P4 的输入」同步；§6 待验证项里的「蛋样本首批录入 300–500」删除。

【硬约束】
- 覆盖率未验证前，归属规则标「待 P6 全量核验」，不许写成既成事实
- 三枚实蛋的数字原样抄：19.577/19.618/19.678 kg、33 cm、49.02/49.09/49.20 kg、79 cm
- 不改 Q-A~Q-E 的既有结论

【验收】
1. Q-F 一节能独立看懂：规则、证据、反例、待验证项四块齐
2. §2.7 两张表的列级定义可直接照写 DDL
3. 全文搜「300–500」应为 0 处
```

---

## 3. P4 · ER 与 DDL（✅ v1.2 已完成 2026-10-26）

已交付：8 节结构的 `db/schema.sql`（7 表 + 2 视图 + 生成列 + CHECK）、`docs/03-ER.md`。

### 3.1 【补丁】P4-Patch：schema v1.3 增量

```
【任务】在 db/schema.sql 上做 v1.3 增量，保持「可重复执行、空库两跑零报错」。

新增 2 表：
1) sprite_egg_range
   id BIGINT UNSIGNED AUTO_INCREMENT,
   sprite_id INT UNSIGNED NOT NULL,
   variant_id INT UNSIGNED NOT NULL,
   weight_min / weight_max DECIMAL(7,3) NOT NULL,   -- kg
   height_min / height_max DECIMAL(6,1) NOT NULL,   -- cm
   hatch_seconds INT UNSIGNED NULL,
   PRIMARY KEY(id),
   UNIQUE KEY uk_ser_variant (variant_id),
   KEY idx_ser_sprite (sprite_id),
   KEY idx_ser_weight (weight_min, weight_max),
   CONSTRAINT fk_ser_sprite FOREIGN KEY (sprite_id) REFERENCES sprite(id),
   CHECK (weight_min > 0 AND weight_max >= weight_min),
   CHECK (height_min > 0 AND height_max >= height_min)

2) egg_case   -- 替换 egg_sample，3 行回归用例
   id, weight_kg DECIMAL(7,3), size_cm DECIMAL(6,1),
   hatched_sprite_id INT UNSIGNED, expected_medal ENUM('big','small','none'),
   note VARCHAR(64), recorded_at DATE,
   CHECK (weight_kg > 0), CHECK (size_cm > 0)

新增 1 生成列：
3) sprite.stat_total SMALLINT UNSIGNED GENERATED ALWAYS AS
     (hp + phy_atk + phy_def + mag_atk + mag_def + spd) STORED

新增 2 视图：
4) v_egg_medal：
   SELECT r.id, r.sprite_id, r.variant_id,
          ROUND(r.weight_min + 0.98*(r.weight_max-r.weight_min), 3) AS big_min_kg,
          ROUND(r.weight_min + 0.02*(r.weight_max-r.weight_min), 3) AS small_max_kg
   FROM sprite_egg_range r
5) v_skill_breadth：
   SELECT sprite_id, COUNT(*) AS cnt FROM sprite_move GROUP BY sprite_id

删除：
6) DROP TABLE egg_sample；DROP VIEW v_egg_stats（连同文件头的 DROP 段一起改）

【验收（贴真实输出）】
1. 空库执行 v1.3 两次，均零报错
2. SHOW CREATE TABLE sprite 里能看到 stat_total 生成列
3. SELECT * FROM v_egg_medal LIMIT 3（空表可返回 0 行，但列要对）
4. SELECT COUNT(*) FROM sprite_egg_range（导入前为 0）
5. docs/03-ER.md 同步：表数 7→8，画 sprite 1:N sprite_egg_range

【禁止】把蛋区间塞回 sprite 的 JSON 列或 JSON 类型；保留 egg_sample 作为"兼容"。
```

---

## 4. P5 · 范式与设计说明

```
【任务】写 docs/04-normalization.md，面向答辩。

输入：db/schema.sql（v1.3）、docs/03-ER.md、docs/02-data-dictionary.md

1. JSON → 3NF 的真实分解：用 pets/3014.json 的 breeding 段（含 variants[] 与概率数组），
   画出「原始 → 1NF → 2NF → 3NF」，标出每一步消掉的函数依赖。
   重点讲 variants[]：一个精灵 N 个蛋区间，且区间里混着别的精灵的记录（id 前缀不同）——
   这正是「数组不是关系」的教科书例子。
2. 逐表判定到第几范式，依据逐条列（主键 → 非主属性）。
3. 刻意保留的冗余（若有）+ 一致性保证方式。
4. 五问标准答案（每个 ≤120 字）：
   - 形态为什么不单独建表？
   - 属性为什么不存 JSON / 逗号分隔？
   - 奖牌阈值为什么放视图而不是应用层？
   - **蛋区间为什么必须独立成表，而不能塞进 sprite 的一列 JSON？**（1:N + 需要按区间范围检索）
   - 技能学习面为什么拆中间表？
5. schema 有不满足 3NF 的地方直接指出并给改法。

【验收】每条依赖判断能对上具体列名；五问里不出现「一般来说」；能指到 schema.sql 行号。
```

---

## 5. P6 · 导入管线

```
【任务】JSON → MySQL 导入，一条命令跑完，可重复执行，带对账。

输入：db/schema.sql（v1.3）、docs/02-data-dictionary.md
产出：tools/import_all.py、tools/dbcheck.py、docs/import-report.md

源与去向：
- sprite        ← pets/{id}.json + PETBASE_CONF（form / body_weight / body_height / pictorial_book_id）
- type          ← types.json（+ 20/未知）
- family        ← evolution_tree 并查集（508）
- evolution     ← evolves_from_id（470）
- move          ← pets 内嵌技能对象（530）
- sprite_move   ← LEVEL_SKILL_CONF.level[] / machine_skill_group[]（+ pool 口径）
- sprite_egg_range ← pets/{id}.json → breeding.variants[]，归属规则见工程方案 §4.6
- egg_case      ← 3 条 2026-10-27 实蛋，手写、不许造数

第一步（必须先做，做不完就停下报数）：蛋区间归属覆盖率
  对 1065 只精灵逐只跑两条规则：
    R1: variants[].id DIV 1000 == sprite.id
    R2: |weight_min/(0.35*body_weight_min) - 1| <= 0.01 且 |weight_max/(0.40*body_weight_max) - 1| <= 0.01
  输出：分母（有 variants 的精灵数）/ R1 命中 / R2 命中 / 交集命中 / 冲突样例 10 条
  交集覆盖率 < 95% → 停下，把数字和 10 条样例给我，不要自行放宽规则。

第二步：导入
  1. 幂等：按批次 DELETE + 批量 INSERT，说明为什么不用 REPLACE
  2. 解包 RocoDataRows；单位换算：body 与蛋重一律 ÷1000 → DECIMAL(7,3)；身高 cm 原样
  3. 批量 500–1000 行 executemany；单条失败打印主键 + 原因
  4. 对账：docs/import-report.md「表 | 源条目数 | 入库行数 | 差值 | 差异原因」，差值≠0 逐类解释
  5. 蛋区间异常单独一张表：比值偏离 >1% 的记录（如 3011003 的 25900–36800）列出并说明为何排除
  6. tools/dbcheck.py：行数 + verify.sql + 3 条中文抽样 + 5 条外键孤儿检查

【验收（贴输出）】
1. 覆盖率四行数字 + 10 条冲突样例
2. 空库 → schema → 导入 → 再导入：两跑行数完全一致
3. sprite_egg_range 行数与覆盖率报告对得上；egg_case = 3
4. 故意插 weight_min > weight_max，被 CHECK 拒绝
5. 总耗时

【禁止】静默删「看起来异常」的区间；把归属规则写死在脚本里却不记 DECISIONS。
```

---

## 6. P7 · 后端骨架 + 接口契约

```
【任务】FastAPI 骨架 + 契约冻结。业务逻辑返回 501。

技术：Python 3.12 / FastAPI / SQLAlchemy 2.x 同步 / PyMySQL / pydantic-settings / pytest

必须交付：
1. config.py 只读环境变量（D-004），缺 ROCO_DB_URL 启动失败
2. GET /health（真连库）、GET /api/meta/types（按 sort_order，排除 19/20）
3. 统一错误 {"code","message","detail"}；分页 {items,total,page,size}
4. docs/05-api.md 六个接口，其中**蛋接口是 `/api/egg/solve`**（不是 predict），响应结构：

   { "input": {weight_kg, size_cm},
     "assumptions": [<三条假设字符串>],
     "candidates": [{sprite_id, display_name, t, t_pct,
                     egg_range_kg:[min,max], egg_range_cm:[min,max],
                     predicted_body:{weight_kg, height_cm},
                     residual_cm, medal:'big'|'small'|null, prob_model}] }

5. pytest：health 200 且 db=ok（连 roco_test，不 mock）

【验收】/docs 可开、/health curl 输出、pytest -q 输出；ORM 字段与 information_schema 差异为 0。
【禁止】async SQLAlchemy；三层空壳；Docker；提前写业务 SQL。
```

---

## 7. P8 · 属性分层筛选

> D-008 已拍板（2026-10-26）：**保留冻结断言 `选(火) → A, B, D`**。本包不再讨论口径。

```
【任务】实现属性分层筛选，一条 SQL 完成打分与排序。

1. db/queries/sprite_filter.sql
   :sel1 / :sel2（NULL 表示只选一个）
   排序键：tier, 组间序（命中属性在点选序列中的下标）, 组内序（另一属性 sort_order）, sprite.id
   |S|=1 按 D-008 特例：双属性含选中（另一属性序在后）→ 纯属性 → 双属性含选中（另一属性序在前）
2. 造 6 条数据断言（roco_test）：A 火草 / B 纯火 / C 纯草 / D 火水 / E 草地 / F 水地
   断言 选(火,草) → A,B,C,D,E（F 不出现）
   断言 选(火,NULL) → A,B,D
3. GET /api/sprites?keyword=&attr1=&attr2=&implemented=&page= → 按 tier 分组返回

【验收（贴输出）】
1. SQL 原文 + EXPLAIN（type/rows/Extra）
2. 两条 pytest 断言的真实输出
3. 真实库抽查前 10 条，精灵名 + 属性逐行核对
4. 为什么不用 UNION ALL 拼五段

【禁止】Python 里 sorted() 分层；临时表；SELECT * 再丢字段。
```

---

## 8. P9 · 精灵详情与技能反查

```
【任务】两个接口，先 SQL 后 API。

1. GET /api/sprites/{id}：基础信息、种族值与 stat_total、属性中文名、进化链、
   学习面（level/stone/pool 三组，level 按等级升序）、成体奖牌阈值（v_medal_threshold）
   要求：同 base_name 不同 form_name 的两条互不串数据；固定查询次数，禁 N+1
2. GET /api/moves/{id}/learners：{self, stone}，EXISTS 半连接，禁 JOIN 出重复行
   组内按家族聚合，再按 type.sort_order、图鉴号

【验收】SQL + EXPLAIN；「偷袭」(7020490) 前 10 条 + 总数；同精灵出现次数=1 的计数 SQL；
详情响应时间；说明为何选 EXISTS。
```

---

## 9. P10 · 蛋反解（重写）

```
【任务】实现蛋反解，一条 SQL 完成 t 计算与排序，Python 只做参数绑定。

背景（必读）：原「分箱概率 + 样本」方案已废弃——该游戏孵化无随机数，不存在可供统计的随机过程；
sample 也不可得（育种蛋种族已知、未知蛋无父母无二观测）。详见工程方案 v1.3 C11/C13。

第一步：口径自检（不写代码）
用三枚 2026-10-27 实蛋手算一遍，确认公式与容差：
  (19.577 kg, 33 cm) → 阿米亚特 3014，t=98.340%，成体重 49.022 kg
  (19.618 kg, 33 cm) → t=99.001%，成体重 49.093 kg
  (19.678 kg, 33 cm) → t=99.968%，成体重 49.197 kg
三只实测 49.02 / 49.09 / 49.20 kg、身高均 79 cm、奖牌均「大块头」。
不许改这三个数去迁就实现；对不上就停下报告。

第二步：db/queries/egg_solve.sql
  t        = (:w - weight_min) / NULLIF(weight_max - weight_min, 0)      -- 0<=t<=1
  h_pred   = height_min + t * (height_max - height_min)
  res      = ABS(:h - h_pred)
  容差     = 0.5 + 0.005 * (height_span / weight_span)，上限 1.0
  成体重   = body_weight_min + t * (body_weight_max - body_weight_min)
  成体高   = body_height_min + t * (body_height_max - body_height_min)
  奖牌     = t >= 0.98 'big' | t <= 0.02 'small' | NULL
  模型概率 = (1/weight_span) / SUM(1/weight_span) OVER ()     -- 均匀假设
  同一 sprite 多区间命中 → ROW_NUMBER() 取 res 最小的一条
  ORDER BY res, t DESC, sprite_id

第三步：pytest 回归（roco_test，真实 MySQL，不 mock）
  - 三枚实蛋：命中 sprite_id=3014；|t - 期望| <= 0.0005；|成体重 - 期望| <= 0.02；
    medal='big'；residual_cm <= 0.6
  - 区间外输入（如 1.0 kg, 10 cm）→ 空候选，HTTP 200 + 提示
  - w=0 / 负数 / 1e6 → 422
  - 概率之和 = 1.000（容差 0.001）

第四步：POST /api/egg/solve（按 docs/05-api.md 的结构返回，含 assumptions 三条）

【验收（贴输出）】
1. SQL 原文 + EXPLAIN，确认 idx_ser_weight 被用
2. 三枚实蛋的完整 JSON 响应
3. 手算表 vs 程序输出逐行对照
4. 概率归一化校验 SQL 与结果
5. 一句话回答：为什么这里不该用 egg_sample 做统计

【禁止】
- 在 Python 里算 t / 算排序 / 算奖牌
- 用 PET_EGG_CONF 的区间（与实测不符，见工程方案 §4.6）
- 把 prob_model 写成「准确率」或「命中率」
- 页面/接口返回不带 assumptions
```

---

## 10. P11 · 前端

```
【任务】Vue 3 + Vite 四页，按 docs/05-api.md 对接。

1. 图鉴列表：搜索（名字/编号）、属性多选（最多 2，第 3 个剔除最早）、"只看已实装"、按 tier 分组
2. 精灵详情：信息卡 + 种族值条 + stat_total + 进化链 + 技能三组页签（升级/技能石/等级未知）+ 成体奖牌阈值
3. 蛋反解：重量/尺寸输入 → 候选卡（体型百分比、预测成体体重/身高、奖牌、拟合残差、模型概率）
   → **页面顶部固定展示三条假设**；无候选时提示"输入值不在任何已知区间内"
4. 技能查询：搜索 → 详情卡 → 本身可学 / 技能石可学

工程：src/api/ 集中封装；三态；vite proxy；1280 宽无横向滚动。

【验收】npm run build；四页截图（重点：选第 3 个属性、蛋反解的假设声明）；
网络面板各贴一例请求与响应。
```

---

## 11. P12 · 验收与答辩

```
【任务】收口。

1. docs/06-test-plan.md：四功能各 ≥3 条，期望具体到顺序/百分比/数值
2. 三蛋回归单独一节：输入、期望 t、期望成体重、期望奖牌，与实际输出对照
3. 全量回归：pytest + 前端手测，贴完整输出
4. 三方对账：源条目数 / 入库行数 / 页面可见数
5. 答辩材料：知识点 → 文件 + 行号；3 分钟演示脚本；5 个预判提问
   必答两问：① 为什么不用概率统计？② 尺寸为什么不能用来判别？
6. 清理 + README（用 data/selected 快照）

【验收】外人照 README 15 分钟跑起来；用例表无「待验证」；每个知识点能指到行号。
```

---

## 附录 A · 打回话术

| 症状 | 一句话 |
|---|---|
| 说「已实现」无输出 | 「贴命令和真实输出。」 |
| 字段名对不上 | 「在哪一行？贴 grep。」 |
| SQL「应该可以」 | 「现在执行，报错原文贴出来。」 |
| 结果"差不多" | 「三枚实蛋的 t 误差是多少？逐条列。」 |
| 偷改测试 | 「测试恢复原状，改实现。」 |
| 自行调和矛盾 | 「停下，写 DECISIONS，给 A/B，我拍板。」 |
| 只给百分比不给假设 | 「assumptions 与 residual 一起给我。」 |

## 附录 B · 偏差状态（2026-10-27）

| # | 位置 | 问题 | 状态 |
|---|---|---|---|
| 1 | 工程方案 | 蛋预测建立在"分箱概率"上 | ✅ v1.3 改为 t 反解（C11） |
| 2 | 工程方案 §3.3 | `egg_sample` 300–500 条 | ✅ 取消，改 `egg_case` 3 条（C13） |
| 3 | 数据字典 Q-F | 「无外键、不映射」 | ✅ 2026-10-27 已改：variants 前缀 + 0.35/0.40 比值 |
| 4 | `db/schema.sql` | 缺 `sprite_egg_range`/`egg_case`/`stat_total`/2 视图 | ✅ 已升 v1.3，空库两跑零报错 |
| 5 | `docs/03-ER.md` | 表数 7，缺 1:N | ✅ 已改 v1.3（8 表 + 1:N） |
| 6 | HANDOFF §4 单选断言 | 与 tier 定义矛盾 | ✅ D-008 已拍板 A（保 `A,B,D`） |
| 7 | `PET_EGG_CONF` 当奖牌区间 | 量纲/语义错 | ✅ v1.2 C1 已改 `PETBASE_CONF` |
| 8 | `PET_EGG_CONF` 当蛋区间源 | 与实测不符 | ✅ v1.3 C12：改用 `pets.breeding.variants` |

## 附录 C · 排期（剩余部分）

| 周 | 词包 | 里程碑 |
|---|---|---|
| W1 末 | P3-Patch、P4-Patch | 文档与 schema 对齐 v1.3 |
| W2 | P5、P6 | 范式文档、数据入库 + 覆盖率报告 |
| W3 | P7、P8 | 契约冻结、分层排序断言过 |
| W4 | P9、P10 | 四接口全通 + 三蛋回归绿 |
| W5 | P11 | 四页可用 |
| W6 | P12 | 答辩材料齐 |

## 附录 D · 分工

- 甲：P3-Patch、P4-Patch、P5、P6、P10（口径与 SQL）、P12（对账）
- 乙：P7、P8、P9、P11、P12（用例与演示）
- 共同：P6 的覆盖率结论、P10 的三蛋断言，必须两人一起看

---

## 附录 E · 其他会话必须回看核对的清单（重要）

> 这些是"上一版口径"残留的地方，**任何新会话开工前先对照这里**，别在旧结论上继续盖楼。

| # | 会话 / 文件 | 必须核对什么 | 不对齐的后果 |
|---|---|---|---|
| 1 | **P3 会话** → `02-data-dictionary.md` | Q-F 的「无外键、不映射」已过时；新规则是 `variants[].id DIV 1000 = sprite.id` + 0.35/0.40 比值。§2.7 的 `egg_sample` 300–500 行整节作废 | 导入脚本会去建不存在的映射，或继续用 300–500 的目标 |
| 2 | **P4 会话** → `db/schema.sql` | 现有 v1.2 缺 `sprite_egg_range`、`egg_case`、`stat_total`、`v_egg_medal`、`v_skill_breadth`；`egg_sample`/`v_egg_stats` 要删 | P10 的 SQL 无表可查，直接卡死 |
| 3 | **P4 会话** → `docs/03-ER.md` | 表数 7，缺 `sprite 1:N sprite_egg_range` 这条关系 | ER 图与 schema 不一致，答辩被问住 |
| 4 | **P6 会话**（导入） | 覆盖率已测：**60.4%（180/298）**，未过 95% 门槛，按约定停在 D-018 待拍板（A 180 条 / B 219 条） | 未拍板前不许导入 `sprite_egg_range`；其余 7 表可先导 |
| 5 | **P7 会话**（契约） | 接口是 `/api/egg/solve`，不是 `/api/egg/predict`；响应含 `assumptions` 与 `residual_cm` | 前后端契约对不上，P10/P11 返工 |
| 6 | **P8 会话** | D-008 已拍板，别再重开「单选 A,B,D 还是 B,A,D」的讨论 | 白烧一轮，还把已冻结的断言改坏 |
| 7 | **P9 会话** | 学习面是三组（level/stone/**pool**），不是两组 | 223 只精灵的技能显示不全 |
| 8 | **P11 会话** | 蛋页要展示「假设 + 残差」，不是「概率条 + n 值」 | 会照旧版方案做出一个不存在的东西 |
| 9 | `01-data-inventory.md` | 缺 §6：3690 条蛋区间的提取脚本、归属覆盖率、三蛋对照实验 | 数据盘点不完整，面试/答辩问来源时无据 |
| 10 | `00-facts.md` | 待补 D17–D19：t 守恒（≤0.032pp）、尺寸取整压平（33/79）、蛋/成体 0.35–0.40 比值 | 事实底座与最新结论脱节 |
| 11 | `DECISIONS.md` | 待补 D-016（单潜变量模型）/ D-017（取消样本采集）/ D-018（蛋区间归属规则） | 答辩问"为什么这么设计"时无据可查 |
| 12 | **任何人** | `PET_EGG_CONF` 已被两次降级：v1.2 不再是奖牌区间、v1.3 不再是蛋区间源，现在**只作交叉校验** | 还在用它当数据源 = 直接错 |

**特别提醒**：三枚实蛋（19.577/19.618/19.678 kg → 49.02/49.09/49.20 kg）是目前**唯一的硬证据**，任何会话都不许把它们"估算"或"补全"，也不许用合成数据替换。
