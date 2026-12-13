# 范式分析（P5 · v1.3）

> 输入：`db/schema.sql`（v1.3）、`docs/03-ER.md`、`docs/02-data-dictionary.md`
> 真实样本：`pets/3014.json`（阿米亚特）的 `breeding` 段，2026-10-30 读取
> 行号均指 `db/schema.sql` 当前版本

---

## 1. 从嵌套 JSON 到 3NF：`breeding` 段的真实分解

### 1.1 原始形态（0NF）

`pets/3014.json → breeding` 是**一个对象里套对象、套数组**：

```text
breeding {
  id: 3011003, pet_id: 3011003, name: "阿米亚特",
  weight_low: 25900, weight_high: 36800, height_low: 52, height_high: 73,
  hatch_data: 300,
  egg_base_glass_prob_array: [5191, 5191],
  egg_add_glass_prob_array: [0, 0],
  is_contact_add_glass_prob: true,
  precious_egg_type: 1,
  variants: [ 22 条, 每条 {id, pet_id, name, weight_low, weight_high, height_low, height_high, hatch_data, ...} ]
}
```

问题不是"字段多"，而是**一个属性位置里放了多值**：`variants` 是数组、`egg_*_array` 是数组，且 `variants` 的 22 条里**混着别的精灵的记录**：

| variant id | 属于 | 名字字段 | 区间（克 / cm） |
|---|---|---|---|
| 3011003 | 3011（`3011003 DIV 1000`） | 阿米亚特 | 25900–36800 / 52–73 |
| 3011005 | 3011 | 阿米亚特 | 25900–36800 / 52–73 |
| **3014001** | **3014（自己）** | 绿草精灵（地系血脉） | **13475–19680 / 24–33** |
| 3165001 | 3165 | 小草虫 | 4340–6320 / 22–31 |

这就是"数组不是关系"的教科书现场：**名字不可信**（3014001 的名字是"绿草精灵（地系血脉）"，但按 id 前缀它属于 3014，且 0.35/0.40 比值与 3014 的成体区间精确吻合），**归属只能靠 id 前缀**（工程方案 §4.6）。

### 1.2 → 1NF：数组拆行、对象拆列

| 原位置 | 1NF 处理 | 落到哪里 |
|---|---|---|
| `variants[]`（22 条） | 每条一行；`sprite_id` 由 `variant.id DIV 1000/10000` 判定 | `sprite_egg_range`（160 行起） |
| `move_pool[]` / `move_stones[]` | 每个技能一条"精灵-技能"行 | `sprite_move`（139 行起） |
| `move_pool[].move_type{id,name}` | 取 `id` 作外键，名字不复制 | `move.type_id → type.id` |
| `evolution_tree.stages[].monsters[]` | 每条"从谁到谁"一行 | `evolution`（124 行起） |
| `egg_base_glass_prob_array: [5191,5191]` | **不入库**（闪光概率数组，本期功能不用）；若要建模需再拆 `egg_prob(sprite_id, kind, idx, value)` | 无 |
| `localized.zh.name` | 取叶子值作 `base_name` | `sprite.base_name` |

1NF 判据：每列只放原子值、每行只描述一个实体的一次出现。`variants` 拆完后，`sprite_egg_range` 的 `weight_min/max` 才能建范围索引（`idx_ser_weight`）。

### 1.3 → 2NF：消掉对"复合键一部分"的依赖

以 `sprite_move` 为例。拆数组得到的原始宽表是：

```text
( sprite_id, move_id, learn_method, learn_level, move_name, move_type_id, cost, power )
```

主键 `(sprite_id, move_id, learn_method)`。但：

- `move_name / move_type_id / cost / power` 只依赖 **`move_id`**，与 `sprite_id`、`learn_method` 无关 → **部分依赖**，违反 2NF；
- 拆出 `move`（106 行起）：`move.id → name, type_id, category, cost, power, effect_desc`；
- 留下 `sprite_move`（139 行起）：只有 `learn_level` 依赖整个键（以及 `learn_method` 的语义约束）。

同理，`sprite(attr1_id, attr1_name)` 的 `attr1_name` 只依赖 `attr1_id` —— 这属于下一节的传递依赖，先拆 `type`。

### 1.4 → 3NF：消掉"非主属性 → 非主属性"

| 传递依赖（原宽表） | 拆法 | 现状 |
|---|---|---|
| `sprite.id → attr1_id → type.name` | `type` 表（36 行起），`sprite.attr1_id/attr2_id` 只存 id | ✅ |
| `move.id → type_id → type.name` | 同上 | ✅ |
| `sprite.id → 种族值 6 项 → 总和` | `stat_total` 生成列（76 行），不手工维护 | ⚠ 就近冗余，见 §3 |
| `sprite.id → base_name + form_name → display_name` | 仍存实体列（66 行） | ⚠ 见 §4 的 3NF 问题 |
| `variants` 的 22 条 → 其中 1 条属自己 | `sprite_egg_range.sprite_id` + `UNIQUE(variant_id)` | ✅（variant_id 是候选键，`sprite_id` 直接依赖它） |
| 蛋区间的"成虫体重区间" | 不复制进 `sprite_egg_range`，用 `v_egg_medal` / 查询 join `sprite.body_weight_*` | ✅ |

**结果**：`sprite_egg_range` 只存"区间本身"（8 列），成体区间留在 `sprite`，奖牌换算放视图 —— 同一事实只有一处。

---

## 2. 逐表范式判定

| 表（行号） | 主键 / 候选键 | 函数依赖（逐条） | 范式 |
|---|---|---|---|
| `type`（36） | `id`；`sort_order` 唯一 | `id → name, name_en, sort_order, is_filterable`；`sort_order → id`（唯一） | 3NF（所有非主属性只依赖候选键） |
| `family`（51） | `id` | `id → name` | 3NF（`name` 是标签，不存 root 外键） |
| `sprite`（61） | `id` | `id → name, base_name, form_name, family_id, attr1_id, attr2_id, 6 项种族值, body_*, handbook_no, is_leader_form, implemented` | **非严格 3NF**：`base_name+form_name → display_name`、`6 项种族值 → stat_total`（见 §4） |
| `move`（106） | `id` | `id → name, type_id, category, cost, power, effect_desc` | 3NF |
| `evolution`（124） | `(from_sprite_id, to_sprite_id)` | 全键 → `evolve_condition` | 3NF（条件是这条边的属性） |
| `sprite_move`（139） | `(sprite_id, move_id, learn_method)` | 全键 → `learn_level` | 3NF（`learn_level` 不能只靠 `sprite_id` 或 `move_id` 决定） |
| `sprite_egg_range`（159） | `id`；`variant_id` 唯一 | `variant_id → sprite_id, weight_min, weight_max, height_min, height_max, hatch_seconds` | 3NF（`sprite_id` 依赖候选键 `variant_id`，非传递） |
| `egg_case`（181） | `id` | `id → weight_kg, size_cm, hatched_sprite_id, expected_medal, note, recorded_at` | 3NF |

---

## 3. 刻意保留的冗余

| 冗余 | 为什么留 | 怎么保证一致 |
|---|---|---|
| `sprite.stat_total`（76） | 详情页/排序要按种族值总和，生成列可直接建索引与 `ORDER BY`，避免每次 6 列相加 | **STORED 生成列**，值由 MySQL 计算，`UPDATE` 不进去 → 不可能漂移 |
| `sprite.display_name`（66） | 列表搜索/排序/去重显示都用它，派生列避免每次 `CONCAT` | 由导入脚本单点计算；见 §4 的改法（可升级为生成列） |
| `family.name` | 展示"喵喵家族"，避免每次 join 根精灵 | 导入时由 `MIN(sprite.id)` 的 `display_name` 生成；重跑导入幂等 |
| 视图 `v_medal_threshold` / `v_egg_medal` / `v_egg_range_qc` / `v_skill_breadth` | 业务规则集中 | 视图不落盘，天然无漂移 |

---

## 4. 不满足 3NF 的地方（直接指出，不替你圆）

1. **`sprite.display_name` 是传递依赖**：`id → base_name, form_name → display_name`。严格 3NF 应删列、用时 `CONCAT`。**改法**（MySQL 8 支持，可替换第 66 行）：

   ```sql
   display_name VARCHAR(64) GENERATED ALWAYS AS (
     CASE WHEN form_name IS NULL OR form_name = '首领形态' THEN base_name
          ELSE CONCAT(base_name, '（', form_name, '）') END
   ) STORED
   ```

   当前保留实体列的理由：导入脚本要按 `display_name` 去重/纠错，且生成列一旦规则变更需要 `ALTER`；但这确实是范式债。

2. **`sprite.stat_total` 是传递依赖**，但它是 STORED 生成列——MySQL 保证只读派生，等价于"物化视图"，属于可接受的冗余；若课程要求"零冗余"，改成视图 `v_sprite_stat` 即可，代价是每次排序都要算 6 列之和。

3. **`evolution.evolve_condition` 把字符串数组用 `；` 拼成一列**（124 行），严格 1NF 应再拆 `evolution_condition(from,to,idx,text)`。当前只用它做详情页展示，不参与筛选/排序；若要做"按条件筛选进化"，必须拆表。**改法**：新增 `evolution_condition` 表并以 `(from,to)` 外键关联。

4. `sprite_move` 的 `learn_level` 是否为空由 `learn_method` 决定，这是**语义约束**而非函数依赖；用双向 CHECK 表达（143–147 行），不构成范式问题。

---

## 5. 五问标准答案（答辩可直念，每条 ≤120 字）

**① 形态为什么不单独建表？**
形态是同一精灵的变体，属性、种族值、学习面都可能不同；独立成行才能各自被筛选。拆成"精灵+形态"两表，查询要两次连接，且形态没有独立生命周期。

**② 属性为什么不存 JSON / 逗号分隔？**
属性要参与分层排序和"最多两个"判定。逗号串无法建外键、无法写 `CHECK(attr1_id<>attr2_id)`、无法按属性建索引；拆成两列后，SQL 直接比较即可。

**③ 奖牌阈值为什么放视图而不是应用层？**
"本族成体体重前/后 2%"是业务规则。放视图后详情页、蛋页共用同一口径，改规则只改一处；应用层算会出现两份实现，早晚漂移。

**④ 蛋区间为什么必须独立成表？**
一只精灵有 N 条区间（3014 的 `variants` 有 22 条，只有 1 条属于自己），且要按重量范围检索、按 `variant_id` 唯一约束。JSON 列无法建范围索引，也无法参与外键与 CHECK。

**⑤ 技能学习面为什么拆中间表？**
精灵与技能是多对多，"学习方式/等级"是联系自身的属性。塞进 `sprite` 的 JSON 列会重复存技能名，无法按技能反查（`EXISTS`），也无法用 CHECK 约束"升级必有等级"。

---

## 6. 自查

| 验收项 | 落点 |
|---|---|
| 每条依赖判断能对上具体列名 | §2 每行都列了列名与行号 |
| 五问不出现"一般来说" | §5 全是本项目的具体表/列 |
| 能指到 `schema.sql` 行号 | 表行号 36/51/61/106/124/139/159/181，视图 201/215/227/240 |
| 真实数据而非抽象例子 | `pets/3014.json` 的 22 条 variants + 4 条对照 |
| 不满足 3NF 处直接指出 | §4 四条 + 改法 |

## 7. 研究室的函数依赖

规则版本 id 和 version_label 各自唯一，决定来源、摘要、核验日期、状态、三个合成倍率。版本属性只记录在 type_rule_set。type_matchup 中 (rule_set_id, attack_type_id, defense_type_id) 整体决定单属性倍率，调换两个属性会改变含义。属性名称由 type 提供。两张新增表均满足 3NF。

双属性合成、精灵总榜及家族可达路径随版本或筛选范围变化，均在读取时计算。属性成员视图通过 UNION ALL 保留双属性成员，精灵总榜直接使用有效种族值视图，避免对双属性重复计数。后续配队可复用精灵、技能、属性、规则版本的 ID，当前不存储队伍。
