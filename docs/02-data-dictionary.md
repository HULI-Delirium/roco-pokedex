# 数据字典（P3 交付物 · M0 收口）

> 生成：2026-10-26 · 上游 commit `4f685ac` · 数据目录 `data/upstream/public/data`
> 复核脚本：`tools/probe_p3.py`（本文件每个数字都能用它跑出来，命令见各节"复现"）
> 结论先行：**精灵主源是 `pets/{id}.json`，不是 BinData**；**奖牌区间取 `PETBASE_CONF` 的成体体重，不是 `PET_EGG_CONF` 的蛋重**；**蛋区间与 sprite 没有可靠外键**。

---

## 〇、怎么复核

```powershell
py -3.12 -X utf8 tools/probe_p3.py          # 全部小节
py -3.12 -X utf8 tools/probe_p3.py QA QF    # 只跑 Q-A / Q-F
py -3.12 -X utf8 tools/probe_p3.py --list   # 小节列表
```

脚本只打印数字与样例，不打印原始 JSON（遵守 AGENTS.md §4 第 1 条）。

---

## 一、七个口径的裁决（Q-A ~ Q-G）

### Q-A 形态显示名：`基础名 + （形态名）`，形态名来自 `PETBASE_CONF.form`

- **结论**：`display_name = base_name`（`pets.localized.zh.name`）；若 `PETBASE_CONF.form` 非空且不等于 `default`，拼成 `base_name（form）`。源数据里 **形态名本身不带括号、也不等于基础名**，所以"含括号"分支不存在，不需要拆括号。
- **字段路径**：`pets/{id}.json → localized.zh.name`；`BinData/PETBASE_CONF.json → RocoDataRows[id].form`
- **样例**：`3001` → `喵喵`（form 为空）→ `喵喵`；`3288` → `丢丢` + `火山附近的样子` → `丢丢（火山附近的样子）`；`4005` → `圣水守护` + `首领形态` → `圣水守护（首领形态）`
- **分布**：`pets.form` 为 `"default"` 的有 533/1065（这个字段不是形态名，只是占位）；`PETBASE.form` 非空 **244/1065**，去重 **78** 个值（`首领形态` 76 次、`本来的样子` 13、`悲鸣的样子` 9…）
- **副作用（必须接受）**：拼名后 **43 个显示名重复、涉及 140 条**（`随机精灵` 23 条、`棋契陛下` 8 条、`钻石蜗` 6 条…）。基础名本身就有 136 个重复值。**显示名不建唯一约束**，搜索按模糊匹配。
- **外部校准（BWIKI，2026-10-26）**：wiki 卡片是「名字 + 形态标签」，例如 `圣光迪莫` + `首领形态`——说明 `form='首领形态'` 是**分类标签、不是名字后缀**（我们 76 条这类记录的 `base_name` 已是全名）。建议这 76 条 `display_name` **不拼后缀**，用 `is_leader_form` 出"首领"徽章；其余地域形态（`火山附近的样子` 等）仍拼 `基础名（form）`。⚠ 待你确认这一条。
- **复现**：`py -3.12 -X utf8 tools/probe_p3.py QA`

```
PETBASE.form 非空: 244/1065 ; 去重=78
拼名 1065 条 ; 重名显示名=43 个 / 涉及=140 条
含括号的 form: 0 ; form==基础名: 0 ; form=="首领形态": 76
```

### Q-B 家族：用 `pets.evolution_tree` 并查集，508 个家族；`PET_EVOLUTION_CONF` 只作校验

- **结论**：以 `pets/*.json.evolution_tree.stages[].monsters[].id` 建无向图，用并查集取连通分量 → **508 个家族**（297 个单成员，最大 19 只）。`PET_EVOLUTION_CONF` 的 309 条链只覆盖 **663/1065**，且形态并链方式与 `pets` 不一致（例：丢丢在 `pets` 的树有 6 个成员，链 112 只有 3 个）。
- **字段路径**：`pets/{id}.json → evolution_tree.stages[].monsters[].id`
- **样例**：3001 喵喵 → `{3001, 3007, 3025}`；3288 丢丢 → `{3058,3059,3157,3288,3291,3294}`；4005 圣水守护 → `{3002,3005,3033,4005,5010}`（跨了水蓝蓝家族）
- **族名规则**：家族内 `sprite.id` 最小者的 `display_name` + `家族`；存 `root_sprite_id` 便于追溯。
- **复现**：`py -3.12 -X utf8 tools/probe_p3.py QB`

```
pets.evolution_tree 并查集: 家族=508 ; 单成员=297 ; 最大=19
PET_EVOLUTION_CONF: 链=309 ; 成员并集=663 ; 覆盖 sprite=663/1065
```

### Q-C 学习面：`level` + `stone` + `pool` 三种口径

- **结论**：
  - 升级：`LEVEL_SKILL_CONF.level[]`，`level_point` → 等级，`param` → 技能 id，**8211 条**；
  - 技能石：`machine_skill_group[]`，**9035 条**，无语义等级；
  - **第三种：`pool`**。有 `move_pool` 但整只精灵没有 `LEVEL_SKILL` 行的情况 **223 只**（其中已实装 60 只），这些技能确实可学、只是源数据没给等级。记为 `learn_method='pool'`、`learn_level=NULL`。
  - `level[]` **100% 是** `pets.move_pool` 的子集（530 个技能 id），`machine[]` **100% 是** `move_stones` 的子集（402 个）。所以技能学习面可以从 `pets` 侧兜底校验。
  - 血脉技能：18 列共 **10044 条非空**、去重 **83 个**技能；`legendary_skill` 仅 14 条。**本轮不入库**（需要 `bloodline` 维度才能正确建模，属可选扩展），理由见第三节。
- **字段路径**：`BinData/LEVEL_SKILL_CONF.json → RocoDataRows[id].level[] / .machine_skill_group[]`
- **样例**：3001 喵喵 `level[0] = {level_point:1, param:7020360}`（1 级学抓挠）；`machine_skill_group[0] = {machine_skill_id:7120200, machine_skill_name:'毒沼'}`
- **复现**：`py -3.12 -X utf8 tools/probe_p3.py QC`

```
LEVEL_SKILL=884 ; ∩sprite=820 ; 仅表=64 ; 仅sprite=245
level[]=8211 ; machine=9035
pool=530 stone=402 ; level⊆pool=True ; machine⊆stone=True
有 move_pool 无 LEVEL_SKILL=223 (已实装 60)
血脉技能非空=10044 ; 去重=83 ; legendary 非空=14
```

> `LEVEL_SKILL` 的 64 个 id（3220–3224、20001…）在 `pets` 里不存在，导入时跳过并在对账里单列。

### Q-D `PET_CONF`：6708 条是"怪物实例"，与 1065 只精灵是"多对一"，不入库

- **结论**：`PET_CONF` 只有 5 个字段（`id / base_id / name / pet_info_id / is_task_reward`），**6708 行 → 798 个 `base_id`**（2 行连 `base_id` 都没有），全部 `base_id` 都能在 `PETBASE_CONF` 找到；反过来 `PETBASE` 有 **267 个种属没被引用**。它是"可出现的怪物实例"清单，不是精灵详情。**不需要这张表**，本轮直接不导入。
- **字段路径**：`BinData/PET_CONF.json → RocoDataRows[*].base_id`
- **样例**：`605` → `base_id 3011`（3011 是"恶魔狼"）；`base_id 3012` 有 83 条实例
- **复现**：`py -3.12 -X utf8 tools/probe_p3.py QD`

```
行=6708 ; base_id 去重=798 ; 缺 base_id=2 ; ⊆PETBASE=True ; PETBASE 未被引用=267
```

### Q-E 图鉴编号：用 `PETBASE.pictorial_book_id`，可空、非唯一；不用 `PET_HANDBOOK`

- **结论**：
  - `pictorial_book_id` 非空 **554/1065**、去重后 **375** 个值（同族形态共用一个号，如 11 号 13 条、40 号 13 条）→ 作 `handbook_no`，**允许 NULL、允许重复**，只用于显示与搜索，不作排序主键。
  - `petfree_sort` 非空 821 条但只有 **9 个取值**，是"排序桶"不是编号，**不用**。
  - `PET_HANDBOOK` 只有 347 条，`include_petbase_id` 能覆盖 **505/1065** 只，且它的 `id` 与 `pictorial_book_id` 不是一个空间 → **不入库**（可作为可选描述字段）。
  - **排序键**：`ORDER BY (handbook_no IS NULL), handbook_no, sprite.id`。
- **字段路径**：`BinData/PETBASE_CONF.json → RocoDataRows[id].pictorial_book_id`
- **样例**：3001 `pictorial_book_id=2`；3288 为 `NULL`；4005 为 `10`
- **外部校准（BWIKI 图鉴，2026-10-26）**：wiki 编号 001–010 与 `pictorial_book_id` **逐条对上**：迪莫 1 / 喵喵 2 / 喵呜 3 / 魔力猫 4 / 火花 5 / 焰火 6 / 火神 7 / 水蓝蓝 8 / 波波拉 9 / 水灵 10；首领形态与本体共用同一编号（与"去重 375"一致）。来源：`https://wiki.biligame.com/nrc/精灵图鉴`
- **复现**：`py -3.12 -X utf8 tools/probe_p3.py QE`

```
pictorial_book_id 非空=554/1065 ; 去重=375 ; 重复号 top5=[(11, 13), (40, 13), (65, 9), (20, 9), (236, 9)]
petfree_sort 非空=821 ; 去重值=9（是排序桶，不是编号）
PET_HANDBOOK 覆盖 petbase=505 ; 覆盖 sprite=505/1065
```

### Q-F 蛋区间对齐：**没有可靠外键，不建映射**

- **结论**：三条候选路径实测都不可用：
  1. `pets.breeding.pet_id` → `PET_EGG_CONF.pet_id`：298 条全部"命中"，但其中只有 **46/298** 的蛋名与精灵名一致。反例：`3002 水蓝蓝` 的 breeding 指向 `3002001`，蛋名是"迪莫（光系血脉）"；`3003 火花` 指向的蛋名是"迪莫"。
  2. `pet_id // 1000 == sprite.id`：只对 **187/298** 成立（`3288 → 3029004`，`//1000 = 3029 ≠ 3288`）。
  3. 按名字匹配：`egg.name` 精确命中精灵名 **808/1623 行**，但只覆盖 **167/1065** 只精灵（精灵名本身有 136 组重名）。
- **因此**：**蛋预测的候选一律以 `egg_sample.hatched_sprite_id` 为准**（人工录入"这个蛋孵出了谁"）。`PET_EGG_CONF` 只作为"官方蛋重/蛋尺寸区间"的参考展示与输入合法性提示，**不建外键、不参与候选映射**。
- **字段路径**：`BinData/PET_EGG_CONF.json → pet_id / name / weight_low / weight_high / height_low / height_high`
- **关键反例（也证明它是"蛋"不是"成体"）**：

| 精灵 | 蛋重 g | 蛋尺寸 cm | 成体体重 g（PETBASE） | 成体身高 cm |
|---|---|---|---|---|
| 喵喵 3001 | 1267–1840 | 23–31 | 3620–4600 | 53–75 |
| 水蓝蓝 3002 | 998–1360 | 19–27 | 2850–4205 | 45–65 |
| 迪莫 3004 | 2660–3400 | 23–29 | 5500–7000 | 54–78 |

- **复现**：`py -3.12 -X utf8 tools/probe_p3.py QF`

```
pets 有 breeding.pet_id=298/1065 ; 命中 PET_EGG=298 ; PET_EGG 未被引用=1401
//1000 公式成立=187/298
breeding.pet_id 对应的 egg.name == sprite 名: 46/298
egg.name 精确命中精灵名: 808/1623 行 ; 覆盖精灵=167/1065
```

### Q-G 技能 id 空间：同一空间，530 个技能 100% 命中 `SKILL_CONF`

- **结论**：`pets.move_pool[].id`、`pets.move_stones[].id`、`LEVEL_SKILL.level[].param`、`LEVEL_SKILL.machine_skill_group[].machine_skill_id`、`PetSkillIndex.skills[].id` **是同一个 id 空间**，并集 **530 个**，**530/530 全部**能在 `SKILL_CONF` 找到键。
- **`SKILL_CONF` 分段**：`2xxxxx` **383 条**（GM/被动，如"GM被动"）+ `7xxxxxx` **1127 条**（真实技能），合计 1510。
- **`moves.json` 不可用**：475 条、id 范围 **1–3643**，与 `SKILL_CONF` **交集 0**，名字里也没有"偷袭"。彻底放弃。
- **技能数据从哪来**：`pets` 内嵌的 530 个技能对象字段完整（名称、描述、属性、分类、耗能、威力），`SKILL_CONF` 只做交叉校验（name 不一致抽样 0 条）。
- **样例**：`7020360` 抓挠 → 普通 / Physical Attack / cost 0 / power 35 / "造成物伤，自己回复1能量。"
- **复现**：`py -3.12 -X utf8 tools/probe_p3.py QG`

```
SKILL_CONF=1510 ; 分段={'2xxxxx': 383, '7xxxxxx': 1127}
pets 技能并集=530 ; 命中 SKILL_CONF=530 (100.0%)
moves.json=475 ; id 范围 1..3643 ; 与 SKILL_CONF 交集=0
```

### 补充（Q-H）：实装标志、属性边界、奖牌定义、赛季

- `implemented`：**True 613 / False 452**。未实装里混着"随机精灵 / 幸运惊喜盒 / 木桶"等非精灵占位，其中 8 条 `main_type.id=20`（`Unknown/未知`，`types.json` 没有 20）。
- `sub_type` 非空 **432/1065**（双属性只占 40%）；`is_leader_form=True` **165**。
- 奖牌定义（`MEDAL_CONF`）：id 1001「大块头」= **"捕获本种群内，体型最大的精灵"**；1002「最好的伙伴」= **"体型最小的精灵"** → 分母是**种群（PETBASE）成体体型**，不是蛋。
- 赛季：`SEASON_CONF` 2 条（S1/S2），`SEASON_TIPS_NEW_PET_CONF` 只有 1 条、`new_pet` 8 个 id → **"按实装赛季筛选"不可做，取消**。
- **复现**：`py -3.12 -X utf8 tools/probe_p3.py QH`

---

## 二、字段映射矩阵（七张表逐列）

> 列含义：**可空** N/Y；**证据** 是实测行数或样例，均由 `tools/probe_p3.py` 的对应小节产出（`C`/`QA`…`QJ`/`QT`）。
> 约定：`NULLIF(TRIM(x),'')`；布尔 → `0/1`；克 → kg 一律 `ROUND(x/1000, 3)`。

### 2.1 `sprite`（精灵）— 1065 行

| 目标列 | 类型 | 可空 | 源文件 | 源字段路径 | 转换规则 | 证据 |
|---|---|---|---|---|---|---|
| `id` | INT UNSIGNED | N | `pets/{id}.json` | `id` | 直取（不用自增） | 1065 唯一 |
| `name` | VARCHAR(64) | N | `pets/{id}.json` | `name` | 直取（英文 slug） | 69 个重复，不建唯一 |
| `base_name` | VARCHAR(64) | N | `pets/{id}.json` | `localized.zh.name` | 直取 | 136 个重复值 |
| `form_name` | VARCHAR(64) | Y | `PETBASE_CONF` | `form` | `NULLIF(TRIM(form),'')`；`'default'` → NULL | 244 非空 |
| `display_name` | VARCHAR(128) | N | 派生 | `base_name` + `（form_name）` | form 为 NULL 时只取 `base_name` | 重名 43 个 |
| `family_id` | INT UNSIGNED | N | 派生（`evolution_tree` 并查集） | — | 见 `family` | 508 个家族 |
| `attr1_id` | TINYINT UNSIGNED | N | `pets/{id}.json` | `main_type.id` | 直取（`types.json` 空间） | 1–20，见待定 1 |
| `attr2_id` | TINYINT UNSIGNED | Y | `pets/{id}.json` | `sub_type.id` | `null` → NULL | 432 非空 |
| `hp` | SMALLINT UNSIGNED | N | `pets/{id}.json` | `base_hp` | 直取 | 100% |
| `phy_atk` | SMALLINT UNSIGNED | N | 同上 | `base_phy_atk` | 直取 | 100% |
| `phy_def` | SMALLINT UNSIGNED | N | 同上 | `base_phy_def` | 直取 | 100% |
| `mag_atk` | SMALLINT UNSIGNED | N | 同上 | `base_mag_atk` | 直取 | 100% |
| `mag_def` | SMALLINT UNSIGNED | N | 同上 | `base_mag_def` | 直取 | 100% |
| `spd` | SMALLINT UNSIGNED | N | 同上 | `base_spd` | 直取 | 100% |
| `body_weight_min` | DECIMAL(7,3) | N | `PETBASE_CONF` | `weight_low`（克） | `/1000`，保留 3 位 | 3620 → 3.620 |
| `body_weight_max` | DECIMAL(7,3) | N | `PETBASE_CONF` | `weight_high`（克） | 同上 | 100% 非空 |
| `body_height_min` | DECIMAL(6,1) | N | `PETBASE_CONF` | `height_low`（cm） | 直取 | 100% 非空 |
| `body_height_max` | DECIMAL(6,1) | N | `PETBASE_CONF` | `height_high`（cm） | 直取 | 100% 非空 |
| `handbook_no` | SMALLINT UNSIGNED | Y | `PETBASE_CONF` | `pictorial_book_id` | `null` → NULL | 554 非空 / 375 唯一 |
| `is_leader_form` | TINYINT(1) | N | `pets/{id}.json` | `is_leader_form` | bool → 0/1 | 165 个 True |
| `implemented` | TINYINT(1) | N | `pets/{id}.json` | `implemented` | bool → 0/1 | 613 个 True |

- **主键** `(id)`；**外键** `family_id → family.id`、`attr1_id/attr2_id → type.id`
- **索引** `(attr1_id)`、`(attr2_id)`、`(display_name)`、`(name)`、`(handbook_no)`（均为普通索引；属性个数少，不建组合索引）
- **CHECK** `attr1_id <> attr2_id`、`body_weight_min <= body_weight_max`、`body_height_min <= body_height_max`
- **空值策略**：`form_name` / `attr2_id` / `handbook_no` 可为空，其余非空；导入时任何空值都写入 `data/work/import-*.jsonl` 报错清单，不静默补默认值。
- **不导入**：`trait`（特性）、`world_profile`（图鉴描述）、`catch_info`、`preferred_attack_style`、`legacy_moves` —— 详情页 v1 用不上，属于可选扩展（P4 若加，只加 `trait_name/trait_desc` 两列，不改主键）。

### 2.2 `family`（家族）— 508 行

| 目标列 | 类型 | 可空 | 源 | 转换规则 | 证据 |
|---|---|---|---|---|---|
| `id` | INT UNSIGNED AUTO_INCREMENT | N | 自建 | 插入顺序 | 508 |
| `name` | VARCHAR(64) | N | 派生 | 家族内最小 `sprite.id` 的 `display_name` + `家族` | 例：喵喵家族 |
| `root_sprite_id` | INT UNSIGNED | N | 派生 | 家族内最小 `sprite.id` | UNIQUE |

- **外键** `root_sprite_id → sprite.id`；`sprite.family_id → family.id`（先插 family 再回填 sprite，或先插 sprite 再 UPDATE，二选一，P6 定）

### 2.3 `evolution`（进化关系）— 470 行

| 目标列 | 类型 | 可空 | 源 | 转换规则 | 证据 |
|---|---|---|---|---|---|
| `from_sprite_id` | INT UNSIGNED | N | `pets/{id}.json` | `evolves_from_id` | 470 条非空，全部能在 sprite 找到 |
| `to_sprite_id` | INT UNSIGNED | N | 同上 | 当前 `id` |  |
| `condition` | VARCHAR(255) | Y | `pets/{id}.json` | `evolution_tree.stages[].monsters[id=自己].evolution_conditions` 用 `；` 连接 | 127 条为空 → NULL |

- **主键** `(from_sprite_id, to_sprite_id)`；**外键** 两列都指向 `sprite.id`；**索引** `(to_sprite_id)`
- **注意**：不要用 `stages` 相邻层做笛卡尔积（会得到 6023 条假边），只用 `evolves_from_id`。

### 2.4 `type`（属性）— 20 行

| 目标列 | 类型 | 可空 | 源 | 转换规则 | 证据 |
|---|---|---|---|---|---|
| `id` | TINYINT UNSIGNED | N | `types.json` | `id` | 19 条；另补 `20/未知` |
| `name` | VARCHAR(16) | N | `types.json` | `localized.zh` | 普通/草/火/水/光/地/冰/龙/电/毒/虫/武/翼/萌/幽/恶/机械/幻/首领 |
| `name_en` | VARCHAR(16) | N | `types.json` | `name` | Normal/Grass/Fire… |
| `sort_order` | TINYINT UNSIGNED | N | `db/seed/type_order.sql` | D-007 自建顺序 | 19/20 放末尾（98/99） |
| `is_filterable` | TINYINT(1) | N | 派生 | 19（首领，图鉴分类）、20（未知，占位）为 0 | 8 条精灵用 20 |

- **主键** `(id)`；**不建** 克制矩阵表（`types.json` 的 `vulnerable_to/resistant_to` 是英文名，需要映射，属可选扩展）
- **注意**：`types.json` 的 id 序（普通→草→火→水→光→地…）**不是**产品展示序（水、火、草、地、萌…），展示序仍按 D-007 自建。

### 2.5 `move`（技能）— 530 行

| 目标列 | 类型 | 可空 | 源 | 转换规则 | 证据 |
|---|---|---|---|---|---|
| `id` | INT UNSIGNED | N | `pets/{id}.json` | `move_pool[].id` ∪ `move_stones[].id` | 530，100% 命中 `SKILL_CONF` |
| `name` | VARCHAR(32) | N | 同上 | `name`（已是中文） | 最长 9 字 |
| `type_id` | TINYINT UNSIGNED | N | 同上 | `move_type.id` | 1–18，全部在 `type` 内 |
| `category` | ENUM('physical','magic','status','defense') | N | 同上 | `'Physical Attack'→physical`、`'Magic Attack'→magic`、`'Status'→status`、`'Defense'→defense` | 4 个取值，**没有第五种** |
| `cost` | TINYINT UNSIGNED | N | 同上 | `energy_cost` | 0–… |
| `power` | SMALLINT UNSIGNED | Y | 同上 | `power`，`null` → NULL | 211 条为空（变化/防御类） |
| `effect_desc` | VARCHAR(255) | N | 同上 | `localized.zh.description`，缺省回退 `description` | 最长 68 字，无空 |

- **主键** `(id)`；**外键** `type_id → type.id`；**索引** `(name)`、`(type_id)`
- **来源说明**：530 个对象从 `pets` 内嵌技能里取（按 id 去重），`SKILL_CONF` 只校验；`moves.json` 不可用（id 空间独立）。

### 2.6 `sprite_move`（学习面）— 20112 行

| 目标列 | 类型 | 可空 | 源 | 转换规则 | 证据 |
|---|---|---|---|---|---|
| `sprite_id` | INT UNSIGNED | N | `LEVEL_SKILL_CONF` | `id` | 884 条中 820 命中 sprite |
| `move_id` | INT UNSIGNED | N | `LEVEL_SKILL_CONF` | `level[].param` / `machine_skill_group[].machine_skill_id` | 全在 530 内 |
| `learn_method` | ENUM('level','stone','pool') | N | `LEVEL_SKILL_CONF` + `pets` | `level[]`→level；`machine[]`→stone；无 `LEVEL_SKILL` 的精灵取其 `move_pool`→pool | 8211 + 9035 + 2866 |
| `learn_level` | SMALLINT UNSIGNED | Y | `LEVEL_SKILL_CONF` | `level[].level_point`；stone/pool 一律 NULL | 1–…（实测 1–16+） |

- **主键** `(sprite_id, move_id, learn_method)`（实测同精灵同技能无重复：level 0 条、machine 0 条）
- **外键** `sprite_id → sprite.id`、`move_id → move.id`；**索引** `(sprite_id, learn_method)`、`(move_id, learn_method)`
- **CHECK** `(learn_method='level' AND learn_level IS NOT NULL) OR (learn_method IN ('stone','pool') AND learn_level IS NULL)`
- **行数拆解**：8211（level）+ 9035（stone）+ 2866（223 只精灵的 pool 兜底）= **20112**
- **不入库**：血脉技能（18 列、10044 条）与 `legendary_skill`（14 条）。理由：同一只精灵在不同血脉下可学不同技能，`(sprite_id, move_id)` 无法表达"哪个血脉"，需要 `bloodline` 列/表，属可选扩展。

### 2.7 `egg_sample`（蛋样本）— 自建，首批 300–500 行

| 目标列 | 类型 | 可空 | 源 | 转换规则 | 证据 |
|---|---|---|---|---|---|
| `id` | BIGINT UNSIGNED AUTO_INCREMENT | N | 自建 | — | — |
| `weight` | DECIMAL(6,3) | N | 人工录入 | 页面单位 kg | 官方蛋重跨度 0.001–280 kg（中位 1.70、P90 13.37、仅 3 条 >100） |
| `size` | DECIMAL(5,1) | N | 人工录入 | 页面单位 cm | 官方蛋尺寸 1–110 cm（中位 27） |
| `hatched_sprite_id` | INT UNSIGNED | N | 人工录入 | 直接存 `sprite.id` | Q-F 结论：只认这个 |
| `recorded_at` | DATE | N | 人工录入 | 默认当天 | — |
| `source` | ENUM('manual','upload') | N | 自建 | 默认 `manual` | — |
| `weight_bin` | DECIMAL(6,3) GENERATED STORED | N | 派生 | `FLOOR(weight/0.25)*0.25` | 0.25 kg 步长 |
| `size_bin` | DECIMAL(5,1) GENERATED STORED | N | 派生 | `FLOOR(size/0.5)*0.5` | 0.5 cm 步长 |

- **主键** `(id)`；**外键** `hatched_sprite_id → sprite.id`；**索引** `(weight_bin, size_bin)`、`(hatched_sprite_id)`
- **CHECK** `weight > 0`、`size > 0`（只写下界，**不写上限**：官方区间最大 280 kg / 110 cm，硬上限会误杀合法值；`weight > 100` 的录入交给 `dbcheck.py` 出数据质量清单人工复核）
- **不做** `PET_EGG_CONF` 外键（Q-F）

---

## 三、取舍清单（看起来能用、实际不能用）

| # | 候选 | 反例（实测） | 结论 |
|---|---|---|---|
| 1 | `BinData/TYPE_DICTIONARY.json` 当属性字典 | id 3：`type_name:"地"`、`short_name:"冰系"`、`evo_bg_path:"evo_cao"` —— 名/短名/图标三者互相错位 | 弃用；属性一律取 `types.json` |
| 2 | `tables/` 当"裁剪版/不可用" | 实测 12 个文件与 `BinData/` 同名文件**逐条完全相同**（`content_equal=True`，PETBASE 1065=1065，PET_EGG 1623=1623…）；它只是"精选 12 个文件"的镜像，缺 `PET_CONF`/`LEVEL_SKILL_CONF` | 可用于快速校验；**主源仍用 BinData 全量目录**（文件多、不缺表） |
| 3 | `moves.json` 当技能表 | 475 条、id 1–3643，与 `SKILL_CONF` **交集 0**；搜"偷袭"无结果（真实 id 是 7020490） | 弃用 |
| 4 | `ATTRIBUTE_CONF` 当"元素属性配置" | 86 条字段是 `attribute / attribute_name / attribute_icon / attr_ui_type`，值是"生命/攻击…"，**不是元素属性**，也没有 `id` 字段 | 弃用（元素属性只用 `types.json`） |
| 5 | `PET_CONF` 当精灵表主源 | 6708 行只有 5 个字段，798 个 `base_id`，2 行缺 `base_id`；无属性、无种族值 | 不入库 |
| 6 | `PET_EGG_CONF.pet_id` 当 sprite 外键 | `breeding.pet_id` 命中 298 条但 252 条名字不符；`//1000` 只对 187/298 成立 | 不建外键（Q-F） |
| 7 | `PET_HANDBOOK.id` 当图鉴编号 | 347 条，只覆盖 505/1065；与 `pictorial_book_id` 不同空间 | 只作可选描述 |
| 8 | `PetSkillIndex.json` 当学习面源 | 只有 `{id,name,move_category,type_label}`，**没有学习等级**、没有"升级/技能石"区分 | 只当索引校验（530/530 一致） |
| 9 | `LocalizationStrings` 当中文来源 | 745 个 BinData 文件里**全部为空对象** | 中文名一律取 `pets.localized.zh` / `types.localized.zh` |
| 10 | 赛季筛选 | `SEASON_TIPS_NEW_PET_CONF` 1 条、`new_pet` 8 个 id；`SEASON_CONF` 2 条 | 功能取消 |

---

## 四、给 P4 的输入

### 4.1 七张表列级草案（P4 直接照此写 DDL）

| 表 | 行数（预计） | 主键 | 外键 | 关键约束/索引 |
|---|---|---|---|---|
| `sprite` | 1065 | `id` | `family_id→family`、`attr1_id/attr2_id→type` | CHECK 3 条；索引 (attr1_id)(attr2_id)(display_name)(name)(handbook_no) |
| `family` | 508 | `id` | `root_sprite_id→sprite` | UNIQUE(root_sprite_id) |
| `evolution` | 470 | `(from_sprite_id,to_sprite_id)` | 两列 → `sprite` | 索引 (to_sprite_id) |
| `type` | 20 | `id` | — | `is_filterable` 排除 19/20 |
| `move` | 530 | `id` | `type_id→type` | 索引 (name)(type_id) |
| `sprite_move` | 20112 | `(sprite_id,move_id,learn_method)` | `sprite_id→sprite`、`move_id→move` | CHECK 双向；索引 (sprite_id,learn_method)(move_id,learn_method) |
| `egg_sample` | 300–500 | `id` | `hatched_sprite_id→sprite` | 2 个生成列 + CHECK 1 条 + 复合索引 |

合计 **22705 行**（不含 `egg_sample` 的可变部分）：1065 + 508 + 470 + 20 + 530 + 20112。

### 4.2 三个待定项 —— ✅ 2026-10-26 已拍板（全部方案 A）

| # | 待定 | 结论（A） | 影响的验收 |
|---|---|---|---|
| 1 | 8 条非精灵占位（`main_type.id=20`：随机精灵×4、幸运惊喜盒×3、木桶×1） | **全量入 1065**，`type` 补 20/未知（`is_filterable=0`）；对账 1065=1065 | 导入报告 `type` 20 行、`sprite` 1065 行 |
| 2 | 452 只 `implemented=false`（含未上线精灵） | **全量入**，保留 `implemented` 标志；列表默认只看已实装，可关 | 图鉴默认结果 ≈613 条，关掉开关 1065 条 |
| 3 | 血脉技能（10044 条 / 83 个技能） | **不入库**；文档写明"属性 ≠ 血脉"，列为可选扩展 | `sprite_move` 只有 level/stone/pool 三种 |

### 4.3 P4 必须落实的硬约束（来自本字典）

1. `sprite.id` 直接使用源 id（3001 / 3288 / 10000…），**不自增**——`pets` 文件名、`LEVEL_SKILL_CONF.id`、`move_pool` 都靠它对齐。
2. 形态是独立 sprite 行：`base_name + form_name`，普通形态 `form_name IS NULL`，另存 `display_name` 供搜索。
3. `attr1_id/attr2_id` 引用 `type.id`（`types.json` 空间）；**禁止** `PETBASE.unit_type`（另一套编号：草=3/火=4/水=5…）。
4. 奖牌区间的两列取 `PETBASE.weight_low/high ÷1000`；**禁止**用 `PET_EGG_CONF`。
5. `egg_sample.weight_bin/size_bin` 用 STORED 生成列 + DECIMAL 精确运算，禁用 FLOAT。
6. 布尔统一 `TINYINT(1)`；`NULLIF(TRIM(x),'')` 统一处理空串。

---

## 五、遗留事项（本轮没做/需要人）

| # | 事项 | 谁 | 说明 |
|---|---|---|---|
| 1 | `.env` 不存在 | 你 | P7 前必须建（`.env.example` 已就位）；密码不要贴进对话 |
| 2 | ~~`data/selected/` 只有 `.gitkeep`~~ | — | ✅ 2026-10-26 已落地：9 个文件 / 11.5 MB + `docs/selected-sha256.csv` |
| 3 | MySQL 服务/连接确认 | 你 | `Get-Service MySQL84`、`mysql -u roco -p -e "SELECT VERSION()"` |
| 4 | 血脉技能 / 赛季 / 克制矩阵 | 待定 | 见 4.2（血脉）、D-029 口径（赛季取消）、克制矩阵属可选扩展 |
| 5 | P8 单选排序口径（A,B,D vs B,A,D） | 你 | ✅ 已拍板 A（保 A,B,D），实现特例见 `DECISIONS` D-008；P8 用造数据验证 |
| 6 | 蛋样本首批录入 | 你（游戏内） | 目标 300–500 条；格式在 P6 建 `tools/seed_egg_samples.csv` 时定 |

---

## 六、P3 验收自查

| 验收项（来自 P3 词包） | 落点 | 自检 |
|---|---|---|
| Q-A ~ Q-G 七问全部有结论，没有"存在/可能" | §一（每条四件套） | ✅ |
| 映射矩阵七张表每列都有源路径或标"自建" | §二（7 张表，70+ 列） | ✅ |
| 取舍清单 ≥4 条、每条带反例 | §三（10 条，均有实测反例） | ✅ |
| 任意抽 3 个数字能复制命令跑出同样结果 | `tools/probe_p3.py`（12 个小节） | ✅ |
| 没有大段 JSON 原文 | 脚本只打印统计与单行样例 | ✅ |
| 遗留问题列成 TODO 不藏 | §五（6 条） | ✅ |
