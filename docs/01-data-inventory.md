# 数据盘点（自动生成）

- 生成时间: 2026-10-25 14:41
- 上游 commit: 4f685ac
- 覆盖文件: 24
- **人工结论修订: 2026-10-26（P3 复核，见 §0/§2/§3/§5 的 ⚠ 标记）**

> 下半部分是 `tools/inspect_json.py` 的机械输出（字段路径/类型/非空率/样例），
> 本节是人工结论。**两者冲突时以机械输出为准**，改本节。

---

## 0. 三句话

1. **导入主源是 `pets/{id}.json` + `Pets.json`（1065 只），不是 BinData。** 属性、种族值、进化树、技能池、首领标志位都在里面，且属性 id 直接是 `types.json` 的编号。
2. **属性 id 有三套互不兼容的体系。** `pets` 用 `types.json` 的（草=2/火=3/水=4/光=5/地=6/冰=7）；`PETBASE_CONF.unit_type` 用另一套（草=3/火=4/水=5/光=6/地=8/冰=9）；`TYPE_DICTIONARY` 是第三套且已损坏。混用必错。
3. ⚠ **（2026-10-26 更正）`tables/` 不是裁剪版。** 它 12 个文件与 `BinData/` 同名文件**逐条内容完全相同**（`content_equal=True`），只是"精选 12 个文件"的镜像，缺 `PET_CONF`/`LEVEL_SKILL_CONF`。真正要记的是：**主源用 `pets`，BinData 全量目录比 `tables/` 完整**。

## 1. 规模一览（实测，2026-10-25，上游 commit 4f685ac）

| 文件 | 条目数 | 主键 | 角色 |
|---|---|---|---|
| `types.json` | 19 | `id` 1–19 | 属性字典（含克制矩阵） |
| `Pets.json` | 1065 | `id` | 列表页数据 |
| `pets/*.json` | 1065 个文件 | `id` | **精灵详情，主源** |
| `PetSkillIndex.json` | 两段（`entries` / `skills`） | `pet_id` / `skill id` | 技能学习面索引 |
| `moves.json` | 475 | `id` | 技能简表（字段少于 SKILL_CONF） |
| `tables/PETBASE_CONF` | 1065 | `id` | 种属（与 BinData 同名文件完全相同） |
| `tables/PET_EGG_CONF` | 1623 | `pet_id` | 蛋重量/尺寸区间 |
| `tables/PET_EVOLUTION_CONF` | 309 | `id` | 进化链 |
| `tables/PET_HANDBOOK` | 347 | `id` | 图鉴编号/描述 |
| `tables/SKILL_CONF` | 1510 | `id` | 技能权威表 |
| `BinData/PET_CONF` | 6708 | `id` | 实例 id → base_id |
| `BinData/LEVEL_SKILL_CONF` | 884 | `id`(=`level_skill_conf_id`) | 升级技能 + 技能石 |
| `BinData/PET_INFO_CONF` | 1440 | `id` | 闪光率、身高百分比 |
| `BinData/TYPE_DICTIONARY` | 22 | `id` | 克制矩阵（名字字段损坏） |

### 1.1 数据快照（D-006，2026-10-26 落地）

`data/selected/` 已放实际用到的 **9 个文件**（11.5 MB），抓取日期 2026-10-26，上游 commit `4f685ac`；
sha256 清单见 `docs/selected-sha256.csv`。导入与答辩统一用这份快照，不再直接读 `data/upstream/`。

| 文件 | 字节 | 用途 |
|---|---|---|
| `PETBASE_CONF.json` | 4,975,106 | 形态名、成体体重/身高、图鉴号 |
| `PET_EGG_CONF.json` | 730,832 | 蛋重/蛋尺寸（参考） |
| `PET_EVOLUTION_CONF.json` | 231,476 | 进化链（仅校验） |
| `PET_HANDBOOK.json` | 465,564 | 图鉴描述（可选） |
| `SKILL_CONF.json` | 1,704,743 | 技能交叉校验 |
| `LEVEL_SKILL_CONF.json` | 2,477,083 | 技能学习等级、技能石 |
| `PET_INFO_CONF.json` | 646,023 | 闪光率等（可选） |
| `PET_CONF.json` | 841,314 | 怪物实例（不入库） |
| `types.json` | 4,013 | 属性表 |

> `pets/*.json`（1065 份）是主源，但不进 `selected/`：它由 `data/upstream/` 提供，P6 导入时按 `pets/*.json` 全量遍历；如需完全离线，P12 前再补一份 `pets/` 打包。

## 2. 结构异常（每条可复现）

| # | 异常 | 证据 |
|---|---|---|
| A1 | 全部 BinData 的 `LocalizationStrings` 都是空对象（0 条） | 盘点输出每张表都有「LocalizationStrings=0 条」 |
| A2 | 数据在 `RocoDataRows` 下、以**字符串** id 为键；当数组读会得到 0 条 | `PET_EGG_CONF` 首行 `"RocoDataRows": {` |
| A3 | ⚠ **（10-26 更正）** `tables/` 与 `BinData/` 同名文件**内容完全相同**（12 个文件逐条比对 `content_equal=True`），只是精选镜像，缺 `PET_CONF`/`LEVEL_SKILL_CONF` | `tables/` 12 文件 vs `BinData/` 逐键比对；PETBASE 1065=1065 |
| A4 | 属性编号三套不兼容 | 见 §0 第 2 条，样本：喵喵 `unit_type[3]`=草、圣水守护 `[5]`=水、迪莫 `[6]`=光 |
| A5 | `TYPE_DICTIONARY` 的 `type_name` 大面积是空字符串，且名/图标错位 | id 3 `type_name:"地"`、`short_name:"冰系"`、`evo_bg_path:"evo_cao"` |
| A6 | 同文件内**字段集不一致** | `PET_EGG_CONF` 有的记录有 `egg_base_glass_prob_array`/`voice_percent`，末条只有 `precious_egg_type` |
| A7 | 同名多条：`PET_EGG_CONF` 中「春团」有 **14** 条 | 全文匹配计数 |
| A8 | 首领形态是 `form` 的取值，共 **76** 条 `"form": "首领形态"`，且属性保持不变 | 圣水守护 id 4005：`form:"首领形态"`, `unit_type:[5]`=水 |
| A9 | `pets/*.json` 的 `form` 恒为 `"default"`，形态差异只体现在 slug（`diudiu_huoshan`）与 `PETBASE_CONF.form`（`火山附近的样子`） | `pets/3288.json` |
| A10 | `PetSkillIndex.json` 不是 id_map，是 `{entries, skills}` 两段结构，`inspect_json` 报「条目数 1」是误读 | 字段路径 `entries[]` / `skills[]` |
| A11 | **技能 id 两套**：`PetSkillIndex.skills[].id` 形如 `7180120`，`SKILL_CONF` 主键形如 `200000` | 两文件样例对比 |
| A12 | `pets/{id}.json` 的 `localized.zh.name` 只有基础名（`丢丢`），不带形态后缀 | `pets/3288.json` |

## 3. 口径待裁决（P3 必须回答）

| # | 问题 | 影响 |
|---|---|---|
| Q-A | 形态显示名怎么拼？`PETBASE.name`（丢丢）+ `PETBASE.form`（火山附近的样子）→ `丢丢（火山附近的样子）`？规则是否统一，有没有例外 | 全站显示名、搜索 |
| Q-B | 家族以谁为准？`PET_EVOLUTION_CONF` 的 309 条链，还是 `pets/*.json` 的 `evolution_tree`？两者是否等价 | `family` 表、五层排序的家族聚合 |
| Q-C | 技能学习面做到哪一层？`level[]`（含等级）+ `machine_skill_group[]`（技能石）已够；另有 `blood_skill_*`（18 种血脉技能）与 `legendary_skill` | `sprite_move` 表结构与数据量 |
| Q-D | `PET_CONF` 6708 条 → `base_id` 的映射，与 1065 只精灵是什么关系（实例 vs 种属？） | 是否需要这张表 |
| Q-E | 图鉴编号：`PET_HANDBOOK` 只有 347 条，覆盖不了 1065 只；用 `PETBASE.pictorial_book_id` 还是 `petfree_sort`？ | 列表排序、编号搜索 |
| Q-F | **（10-26 新增）** 蛋区间如何对齐到 sprite：`PET_EGG_CONF.pet_id` 同时有 3001001 段与 99000001 段；`pets.breeding.pet_id` 在 3288 上是 3029004。换算规则是什么？ | 蛋预测候选映射 |
| Q-G | **（10-26 新增）** 技能 id 空间：`7020360`/`7180120` 与 `SKILL_CONF` 的 `200000` 段是什么关系？`move_pool`/`LEVEL_SKILL`/`PetSkillIndex` 能否直接 JOIN | `move` / `sprite_move` 建表 |

## 4. 导入映射草案（P3 定稿）

| 目标表 | 主源 | 关键字段 |
|---|---|---|
| `sprite` | `pets/{id}.json` | `id`, `localized.zh.name`, `main_type.id`, `sub_type.id`, `base_*`×6, `is_leader_form`, `implemented`；← `PETBASE_CONF`：`form`（形态名）、`weight_*`/`height_*`（**成体**区间）、`pictorial_book_id` |
| `type` | `types.json` | `id`, `localized.zh`；另补 `20/未知`（8 条非精灵占位） |
| `family` | `pets.evolution_tree` 并查集 | 508 个家族；`PET_EVOLUTION_CONF` 只作校验（覆盖 663/1065） |
| `evolution` | `pets/*.json` | `evolves_from_id`（470 边）+ `evolution_tree` 的 `evolution_conditions` |
| `move` | `pets` 内嵌技能对象 | 530 个；`SKILL_CONF` 只做交叉校验，`moves.json` 不可用 |
| `sprite_move` | `LEVEL_SKILL_CONF` + `pets` | `level[]`(level)、`machine_skill_group[]`(stone)、无 `LEVEL_SKILL` 的 223 只用 `move_pool`(pool) |
| `egg_case` | 自建（实测） | **v1.3**：3 条实蛋回归用例（阿米亚特 3014），不是训练集 |
| `sprite_egg_range` | `pets/{id}.json → breeding.variants[]` | **v1.3 新增**：1 精灵 : N 蛋区间；归属规则见 §6 |

## 5. 被推翻的旧结论

| 旧结论 | 现状 |
|---|---|
| 以 BinData 为权威数据源 | ❌ 改为 `pets/*.json` 为主源，BinData 补中文形态名/图鉴号/成体区间/学习等级 |
| 属性存在 `PETBASE_CONF` | ❌ 属性在 `pets.main_type/sub_type`；`unit_type` 是另一套编号 |
| BinData 共 676 个文件 | ❌ 实际 745 个 json（+18 个分类 md） |
| `PETBASE_CONF` 约 1015 条 | ⚠ **（10-26 更正）** `tables/` 与 `BinData/` 都是 **1065** 条且逐条相同；旧文写的"BinData 约 2000"是错的 |
| ⚠ **（10-26 新增）** `PET_EGG_CONF` 的 weight 是"精灵体重"、可作奖牌 2% 基数 | ❌ 它是**蛋重/蛋尺寸**；奖牌区间取 `PETBASE.weight_low/high`（成体） |
| ⚠ **（10-26 新增）** `PET_EGG_CONF.pet_id` 与 sprite 一一对应 | ❌ `breeding.pet_id` 仅 46/298 名称一致；v1.3 改用 `breeding.variants[]` + 前缀/比值归属（§6） |
| 属性展示顺序需自建 `type_order.sql` | ⚠️ `types.json` 的 id 序（普通→草→火→水…）**不是**产品序（水、火、草、地、萌…），仍需自建 |
| 「6 个必答口径问题」 | ➕ 实际是 7 个（Q-A…Q-G），已全部在 `docs/02-data-dictionary.md` 裁决 |
| ⚠ **（10-27 新增）** 蛋样本可手工积累 300–500 条 | ❌ 育种蛋种族已知、未知蛋无配对、孵化耗时不现实 → v1.3 取消，改 3 条回归用例 |

## 6. 蛋区间（2026-10-27 新增）

**提取脚本**：`tools/probe_egg_range.py`（只读，打印结论）。

**来源**：`pets/{id}.json → breeding.variants[]`，字段 `id / weight_low / weight_high / height_low / height_high / hatch_data`；`PET_EGG_CONF` 不是蛋区间源（数值与实测不符）。

**归属规则**：

1. `variant.id DIV 1000 = sprite.id`（7 位）或 `DIV 10000 = sprite.id`（8 位）；
2. `weight_min ≈ 0.35 × body_weight_min`、`weight_max ≈ 0.40 × body_weight_max`（±1%）；
3. 名字字段不可信，不参与归属。

**覆盖率（实测）**：

| 指标 | 数值 |
|---|---|
| 有 `variants` 的精灵 | 298 / 1065 |
| 原始区间条数 | 3690 |
| 前缀命中（条 / 只） | 609 / 219 |
| 比值命中（条） | 1430 |
| 前缀 ∧ 比值（条 / 只） | 517 / 180（**60.4%**） |
| 去重后（每只 1 条） | **180** |
| 明显坏值（比值 <0.2） | 22（如 3009 恶魔狼 `1..10 g`） |

**三枚实蛋对照（阿米亚特 3014）**：蛋区间 `13.475–19.680 kg / 24–33 cm`，成体 `38.5–49.2 kg / 57–79 cm`。

| 蛋重 | 蛋尺寸 | t | 预测成体重 | 实测 | 预测身高 | 奖牌 |
|---|---|---|---|---|---|---|
| 19.577 | 33 | 98.340% | 49.022 | 49.02 | 32.85 | big |
| 19.618 | 33 | 99.001% | 49.093 | 49.09 | 32.91 | big |
| 19.678 | 33 | 99.968% | 49.197 | 49.20 | 33.00 | big |

> 由成体反算的 t 与由蛋算出的 t 差 ≤0.032 个百分点，可用两侧 0.01 kg 显示取整解释；尺寸预测 32.85/32.91/33.00 全部显示 33 → 顶部无分辨率，尺寸只做弱确认。

**结论**：覆盖率 60.4% < 95% 门槛，按工程方案 §4.6 停下报数，口径待 `DECISIONS` D-018 拍板（A 180 条 / B 219 条）。

---

## types.json

- 文件大小: 3.9 KB
- 顶层类型: list
- 形态判定: array
- 条目数: 19
- 字段数(去重路径): 5

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `id` | int | 100% | 1 ； 2 ； 3 |
| `localized.zh` | str | 100% | 普通 ； 草 ； 火 |
| `name` | str | 100% | Normal ； Grass ； Fire |
| `resistant_to[]` | str | 100% | Ghost ； Water ； Mechanical |
| `vulnerable_to[]` | str | 100% | Fighting ； Flying ； Ground |


---

## Pets.json

- 文件大小: 3.9 MB
- 顶层类型: list
- 形态判定: array
- 条目数: 1065
- 字段数(去重路径): 64

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `base_hp` | int | 100% | 65 ； 75 ； 70 |
| `base_mag_atk` | int | 100% | 66 ； 76 ； 37 |
| `base_mag_def` | int | 100% | 91 ； 79 ； 43 |
| `base_phy_atk` | int | 100% | 66 ； 35 ； 84 |
| `base_phy_def` | int | 100% | 49 ； 56 ； 105 |
| `base_spd` | int | 100% | 33 ； 51 ； 78 |
| `breeding` | null | 0% |  |
| `breeding.egg_add_glass_prob_array` | null | 0% |  |
| `breeding.egg_add_glass_prob_array[]` | int | 39% | 1 ； 0 ； 2 |
| `breeding.egg_base_glass_prob_array` | null | 0% |  |
| `breeding.egg_base_glass_prob_array[]` | int | 39% | 8 ； 531 ； 395 |
| `breeding.hatch_data` | int | 47% | 43200 ； 72000 ； 28800 |
| `breeding.height_high` | int | 47% | 31 ； 27 ； 29 |
| `breeding.height_low` | int | 47% | 23 ； 19 ； 21 |
| `breeding.id` | int | 47% | 3001001 ； 3002001 ； 3003001 |
| `breeding.is_contact_add_glass_prob` | bool | 39% | True |
| `breeding.is_contact_add_shining_prob` | null | 4% | True |
| `breeding.model_id` | int | 47% | 3001001 ； 3002001 ； 3003001 |
| `breeding.name` | str | 47% | 喵喵 ； 迪莫（光系血脉） ； 迪莫 |
| `breeding.pet_id` | int | 47% | 3001001 ； 3002001 ； 3003001 |
| `breeding.precious_egg_type` | null | 10% | 1 ； 2 |
| `breeding.variants[].egg_add_glass_prob_array` | null | 0% |  |
| `breeding.variants[].egg_add_glass_prob_array[]` | int | 39% | 1 ； 0 ； 2 |
| `breeding.variants[].egg_base_glass_prob_array` | null | 0% |  |
| `breeding.variants[].egg_base_glass_prob_array[]` | int | 39% | 8 ； 531 ； 395 |
| `breeding.variants[].hatch_data` | int | 47% | 43200 ； 72000 ； 28800 |
| `breeding.variants[].height_high` | int | 47% | 31 ； 27 ； 29 |
| `breeding.variants[].height_low` | int | 47% | 23 ； 19 ； 21 |
| `breeding.variants[].id` | int | 47% | 3001001 ； 3002001 ； 3003001 |
| `breeding.variants[].is_contact_add_glass_prob` | bool | 39% | True |
| `breeding.variants[].is_contact_add_shining_prob` | null | 4% | True |
| `breeding.variants[].model_id` | int | 47% | 3001001 ； 3002001 ； 3003001 |
| `breeding.variants[].name` | str | 47% | 喵喵 ； 迪莫（光系血脉） ； 迪莫 |
| `breeding.variants[].pet_id` | int | 47% | 3001001 ； 3002001 ； 3003001 |
| `breeding.variants[].precious_egg_type` | null | 10% | 1 ； 2 |
| `breeding.variants[].weight_high` | int | 47% | 1840 ； 1360 ； 3400 |
| `breeding.variants[].weight_low` | int | 47% | 1267 ； 998 ； 2660 |
| `breeding.weight_high` | int | 47% | 1840 ； 1360 ； 3400 |
| `breeding.weight_low` | int | 47% | 1267 ； 998 ； 2660 |
| `breeding_profile.egg_groups[]` | int | 100% | 6 ； 12 ； 2 |
| `breeding_profile.female_rate` | int | 95% | 50 ； 20 ； 80 |
| `breeding_profile.male_rate` | int | 95% | 50 ； 80 ； 20 |
| `breeding_profile.pet_base_id` | int | 100% | 3001 ； 3002 ； 3003 |
| `breeding_profile.proportion_male` | int | 95% | 5 ； 8 ； 2 |
| `default_legacy_type.id` | int | 100% | 2 ； 4 ； 3 |
| `default_legacy_type.localized.zh` | str | 100% | 草 ； 水 ； 火 |
| `default_legacy_type.name` | str | 100% | Grass ； Water ； Fire |
| `evolves_from_id` | int | 58% | 3033 ； 3032 ； 3025 |
| `form` | str | 100% | 喵喵 ； 水蓝蓝 ； 火花 |
| `id` | int | 100% | 3001 ； 3002 ； 3003 |
| `implemented` | bool | 100% | True ； False |
| `is_leader_form` | bool | 100% | False |
| `leader_potential` | bool | 100% | False ； True |
| `localized.zh.name` | str | 100% | 喵喵 ； 水蓝蓝 ； 火花 |
| `main_type.id` | int | 100% | 2 ； 4 ； 3 |
| `main_type.localized.zh` | str | 100% | 草 ； 水 ； 火 |
| `main_type.name` | str | 100% | Grass ； Water ； Fire |
| `name` | str | 100% | miaomiao ； shuilanlan ； huohua |
| `preferred_attack_style` | str | 100% | Both ； Magic ； Physical |
| `species_id` | int | 100% | 2 ； 8 ； 5 |
| `sub_type` | null | 0% |  |
| `sub_type.id` | int | 44% | 16 ； 10 ； 18 |
| `sub_type.localized.zh` | str | 44% | 恶 ； 毒 ； 幻 |
| `sub_type.name` | str | 44% | Dark ； Poison ； Illusion |


---

## PetSkillIndex.json

- 文件大小: 785.1 KB
- 顶层类型: dict
- 形态判定: object
- 条目数: 1
- 字段数(去重路径): 7

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `entries[].move_pool_ids[]` | int | 100% | 7020360 |
| `entries[].move_stone_ids[]` | int | 100% | 7120200 |
| `entries[].pet_id` | int | 100% | 3001 |
| `skills[].id` | int | 100% | 7180120 |
| `skills[].move_category` | str | 100% | Physical Attack |
| `skills[].name` | str | 100% | 暗突袭 |
| `skills[].type_label` | str | 100% | 恶 |


---

## moves.json

- 文件大小: 239.1 KB
- 顶层类型: list
- 形态判定: array
- 条目数: 475
- 字段数(去重路径): 12

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `description` | str | 100% | Skips this turn and restores 5 energy. ； Deals physical/magic damage based on user's higher attack st… ； Opponent gains move energy cost +6 this turn. |
| `energy_cost` | int | 100% | 0 ； 2 ； 1 |
| `id` | int | 100% | 1 ； 2 ； 3 |
| `localized.zh.description` | str | 100% | 本回合不做其他行动，恢复5点能量。 ； 造成物理/魔法伤害，应对成功时，本次威力提高150%，应对状态。 ； 敌方本回合使用的技能能耗+6。 |
| `localized.zh.name` | str | 100% | 聚能 ； 愿力冲击 ； 操控 |
| `move_category` | str | 100% | Status ； Magic Attack ； Physical Attack |
| `move_type` | null | 0% |  |
| `move_type.id` | int | 99% | 1 ； 2 ； 3 |
| `move_type.localized.zh` | str | 99% | 普通 ； 草 ； 火 |
| `move_type.name` | str | 99% | Normal ； Grass ； Fire |
| `name` | str | 100% | Focus ； Willpower Impact ； Control |
| `power` | int | 62% | 80 ； 40 ； 120 |


---

## 3288.json

- 文件大小: 15.4 KB
- 顶层类型: dict
- 形态判定: object
- 条目数: 1
- 字段数(去重路径): 99

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `base_hp` | int | 100% | 50 |
| `base_mag_atk` | int | 100% | 50 |
| `base_mag_def` | int | 100% | 50 |
| `base_phy_atk` | int | 100% | 50 |
| `base_phy_def` | int | 100% | 50 |
| `base_spd` | int | 100% | 5 |
| `breeding.egg_add_glass_prob_array[]` | int | 100% | 0 |
| `breeding.egg_base_glass_prob_array[]` | int | 100% | 531 |
| `breeding.hatch_data` | int | 100% | 28800 |
| `breeding.height_high` | int | 100% | 23 |
| `breeding.height_low` | int | 100% | 16 |
| `breeding.id` | int | 100% | 3029004 |
| `breeding.is_contact_add_glass_prob` | bool | 100% | True |
| `breeding.is_contact_add_shining_prob` | null | 0% |  |
| `breeding.model_id` | int | 100% | 3029002 |
| `breeding.name` | str | 100% | 丢丢 |
| `breeding.pet_id` | int | 100% | 3029004 |
| `breeding.precious_egg_type` | int | 100% | 2 |
| `breeding.variants[].egg_add_glass_prob_array[]` | int | 100% | 0 |
| `breeding.variants[].egg_base_glass_prob_array[]` | int | 100% | 531 |
| `breeding.variants[].hatch_data` | int | 100% | 28800 |
| `breeding.variants[].height_high` | int | 100% | 23 |
| `breeding.variants[].height_low` | int | 100% | 16 |
| `breeding.variants[].id` | int | 100% | 3029004 |
| `breeding.variants[].is_contact_add_glass_prob` | bool | 100% | True |
| `breeding.variants[].is_contact_add_shining_prob` | null | 0% |  |
| `breeding.variants[].model_id` | int | 100% | 3029002 |
| `breeding.variants[].name` | str | 100% | 丢丢 |
| `breeding.variants[].pet_id` | int | 100% | 3029004 |
| `breeding.variants[].precious_egg_type` | int | 100% | 2 |
| `breeding.variants[].weight_high` | int | 100% | 2280 |
| `breeding.variants[].weight_low` | int | 100% | 1435 |
| `breeding.weight_high` | int | 100% | 2280 |
| `breeding.weight_low` | int | 100% | 1435 |
| `breeding_profile.egg_groups[]` | int | 100% | 3 |
| `breeding_profile.female_rate` | int | 100% | 50 |
| `breeding_profile.male_rate` | int | 100% | 50 |
| `breeding_profile.pet_base_id` | int | 100% | 3288 |
| `breeding_profile.proportion_male` | int | 100% | 5 |
| `catch_info.catch_ball_level` | int | 100% | 1 |
| `catch_info.catch_guarant_rate` | int | 100% | 3000 |
| `catch_info.catch_threshold` | int | 100% | 1000 |
| `default_legacy_type.id` | int | 100% | 2 |
| `default_legacy_type.localized.zh` | str | 100% | 草 |
| `default_legacy_type.name` | str | 100% | Grass |
| `evolution_tree.current_monster_id` | int | 100% | 3288 |
| `evolution_tree.max_depth` | int | 100% | 2 |
| `evolution_tree.species_id` | int | 100% | 3288 |
| `evolution_tree.stages[].depth` | int | 100% | 0 |
| `evolution_tree.stages[].is_leader_stage` | bool | 100% | False |
| `evolution_tree.stages[].monsters[].evolution_conditions[]` | str | 100% | <empty> |
| `evolution_tree.stages[].monsters[].form` | str | 100% | 一窝蜂 |
| `evolution_tree.stages[].monsters[].id` | int | 100% | 3058 |
| `evolution_tree.stages[].monsters[].is_leader_form` | bool | 100% | False |
| `evolution_tree.stages[].monsters[].localized.zh` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.id` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.localized` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.name` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].name` | str | 100% | xiaomifeng |
| `evolution_tree.stages[].monsters[].species_id` | int | 100% | 82 |
| `evolution_tree.stages[].monsters[].sub_type.id` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].sub_type.localized` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].sub_type.name` | str | 100% | <max-depth> |
| `evolution_tree.total_unique_monsters` | int | 100% | 6 |
| `evolves_from_id` | null | 0% |  |
| `form` | str | 100% | default |
| `id` | int | 100% | 3288 |
| `implemented` | bool | 100% | False |
| `is_leader_form` | bool | 100% | False |
| `leader_potential` | bool | 100% | False |
| `legacy_moves[]` | str | 100% | <empty> |
| `localized.zh.name` | str | 100% | 丢丢 |
| `main_type.id` | int | 100% | 2 |
| `main_type.localized.zh` | str | 100% | 草 |
| `main_type.name` | str | 100% | Grass |
| `move_pool[]` | str | 100% | <empty> |
| `move_stones[]` | str | 100% | <empty> |
| `name` | str | 100% | diudiu_huoshan |
| `preferred_attack_style` | str | 100% | Both |
| `species.id` | int | 100% | 3288 |
| `species.localized.zh` | str | 100% | 丢丢 |
| `species.name` | str | 100% | diudiu_huoshan |
| `sub_type.id` | int | 100% | 3 |
| `sub_type.localized.zh` | str | 100% | 火 |
| `sub_type.name` | str | 100% | Fire |
| `trait.description` | str | 100% | 自己力竭时，少损失1点魔力。 |
| `trait.icon_id` | str | 100% | 200081 |
| `trait.id` | int | 100% | 200081 |
| `trait.localized.zh.description` | str | 100% | 自己力竭时，少损失1点魔力。 |
| `trait.localized.zh.name` | str | 100% | 诈死 |
| `trait.name` | str | 100% | 诈死 |
| `world_profile.classis_id` | int | 100% | 5 |
| `world_profile.classis_name` | str | 100% | 昆虫类精灵 |
| `world_profile.description_habitat` | null | 0% |  |
| `world_profile.handbook_area_ids[]` | str | 100% | <empty> |
| `world_profile.introduction` | str | 100% | 呲溜，呲溜。 在火山附近总能听到这样的声音。 搬开石头看的话，能看到这个小家伙在有节奏地舔舐，舔着一颗被烧焦的花蕊。 |
| `world_profile.movement_type` | str | 100% | 步行 |
| `world_profile.refresh_locations[]` | str | 100% | 由于昼夜或者天气的原因，这只精灵还没有出现哦！ |
| `world_profile.type_desc` | null | 0% |  |


---

## 4005.json

- 文件大小: 40.3 KB
- 顶层类型: dict
- 形态判定: object
- 条目数: 1
- 字段数(去重路径): 102

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `base_hp` | int | 100% | 0 |
| `base_mag_atk` | int | 100% | 0 |
| `base_mag_def` | int | 100% | 0 |
| `base_phy_atk` | int | 100% | 0 |
| `base_phy_def` | int | 100% | 0 |
| `base_spd` | int | 100% | 0 |
| `breeding` | null | 0% |  |
| `breeding_profile.egg_groups[]` | str | 100% | <empty> |
| `breeding_profile.female_rate` | null | 0% |  |
| `breeding_profile.male_rate` | null | 0% |  |
| `breeding_profile.pet_base_id` | int | 100% | 4005 |
| `breeding_profile.proportion_male` | null | 0% |  |
| `catch_info` | null | 0% |  |
| `default_legacy_type.id` | int | 100% | 4 |
| `default_legacy_type.localized.zh` | str | 100% | 水 |
| `default_legacy_type.name` | str | 100% | Water |
| `evolution_tree.current_monster_id` | int | 100% | 4005 |
| `evolution_tree.max_depth` | int | 100% | 3 |
| `evolution_tree.species_id` | int | 100% | 10 |
| `evolution_tree.stages[].depth` | int | 100% | 0 |
| `evolution_tree.stages[].is_leader_stage` | bool | 100% | False |
| `evolution_tree.stages[].monsters[].evolution_conditions[]` | str | 100% | <empty> |
| `evolution_tree.stages[].monsters[].form` | str | 100% | 水蓝蓝 |
| `evolution_tree.stages[].monsters[].id` | int | 100% | 3002 |
| `evolution_tree.stages[].monsters[].is_leader_form` | bool | 100% | False |
| `evolution_tree.stages[].monsters[].localized.zh` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.id` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.localized` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.name` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].name` | str | 100% | shuilanlan |
| `evolution_tree.stages[].monsters[].species_id` | int | 100% | 8 |
| `evolution_tree.stages[].monsters[].sub_type` | null | 0% |  |
| `evolution_tree.total_unique_monsters` | int | 100% | 5 |
| `evolves_from_id` | int | 100% | 3005 |
| `form` | str | 100% | 圣水守护 |
| `id` | int | 100% | 4005 |
| `implemented` | bool | 100% | True |
| `is_leader_form` | bool | 100% | True |
| `leader_potential` | bool | 100% | False |
| `legacy_moves[].monster_id` | int | 100% | 4005 |
| `legacy_moves[].move.description` | str | 100% | 减伤70%，应对攻击：自己获得物攻和魔攻+70%。 |
| `legacy_moves[].move.energy_cost` | int | 100% | 2 |
| `legacy_moves[].move.icon_id` | str | 100% | 703005 |
| `legacy_moves[].move.id` | int | 100% | 7020790 |
| `legacy_moves[].move.localized.zh.description` | str | 100% | 减伤70%，应对攻击：自己获得物攻和魔攻+70%。 |
| `legacy_moves[].move.localized.zh.name` | str | 100% | 防反 |
| `legacy_moves[].move.move_category` | str | 100% | Defense |
| `legacy_moves[].move.move_type.id` | int | 100% | 1 |
| `legacy_moves[].move.move_type.localized.zh` | str | 100% | 普通 |
| `legacy_moves[].move.move_type.name` | str | 100% | Normal |
| `legacy_moves[].move.name` | str | 100% | 防反 |
| `legacy_moves[].move.power` | null | 0% |  |
| `legacy_moves[].move_id` | int | 100% | 7020790 |
| `legacy_moves[].type_id` | int | 100% | 1 |
| `localized.zh.name` | str | 100% | 圣水守护 |
| `main_type.id` | int | 100% | 4 |
| `main_type.localized.zh` | str | 100% | 水 |
| `main_type.name` | str | 100% | Water |
| `move_pool[].description` | str | 100% | 减伤70%，应对攻击。 |
| `move_pool[].energy_cost` | int | 100% | 1 |
| `move_pool[].icon_id` | str | 100% | 700023 |
| `move_pool[].id` | int | 100% | 7020780 |
| `move_pool[].localized.zh.description` | str | 100% | 减伤70%，应对攻击。 |
| `move_pool[].localized.zh.name` | str | 100% | 防御 |
| `move_pool[].move_category` | str | 100% | Defense |
| `move_pool[].move_type.id` | int | 100% | 1 |
| `move_pool[].move_type.localized.zh` | str | 100% | 普通 |
| `move_pool[].move_type.name` | str | 100% | Normal |
| `move_pool[].name` | str | 100% | 防御 |
| `move_pool[].power` | null | 0% |  |
| `move_stones[].description` | str | 100% | 造成魔伤，敌方获得魔防-50%。 |
| `move_stones[].energy_cost` | int | 100% | 3 |
| `move_stones[].icon_id` | str | 100% | 108024 |
| `move_stones[].id` | int | 100% | 7090290 |
| `move_stones[].localized.zh.description` | str | 100% | 造成魔伤，敌方获得魔防-50%。 |
| `move_stones[].localized.zh.name` | str | 100% | 寒风吹 |
| `move_stones[].move_category` | str | 100% | Magic Attack |
| `move_stones[].move_type.id` | int | 100% | 7 |
| `move_stones[].move_type.localized.zh` | str | 100% | 冰 |
| `move_stones[].move_type.name` | str | 100% | Ice |
| `move_stones[].name` | str | 100% | 寒风吹 |
| `move_stones[].power` | int | 100% | 70 |
| `name` | str | 100% | shuiling_shouling |
| `preferred_attack_style` | str | 100% | Both |
| `species.id` | int | 100% | 10 |
| `species.localized.zh` | str | 100% | 波波拉 |
| `species.name` | str | 100% | shuiling |
| `sub_type` | null | 0% |  |
| `trait.description` | str | 100% | 散发着危险气息的精灵，看不出特性 |
| `trait.icon_id` | str | 100% | img_wenhao |
| `trait.id` | int | 100% | 299002 |
| `trait.localized.zh.description` | str | 100% | 散发着危险气息的精灵，看不出特性 |
| `trait.localized.zh.name` | str | 100% | ？？？ |
| `trait.name` | str | 100% | ？？？ |
| `world_profile.classis_id` | int | 100% | 6 |
| `world_profile.classis_name` | str | 100% | 自然类精灵 |
| `world_profile.description_habitat` | str | 100% | 喵喵 |
| `world_profile.handbook_area_ids[]` | int | 100% | 1 |
| `world_profile.introduction` | str | 100% | “无论是云中落下的一滴水，还是湖面中微风吹起的一道涟漪，都有她的身影。” |
| `world_profile.movement_type` | str | 100% | 浮游 |
| `world_profile.refresh_locations[]` | str | 100% | <empty> |
| `world_profile.type_desc` | str | 100% | 魔力猫 |


---

## 3001.json

- 文件大小: 44.1 KB
- 顶层类型: dict
- 形态判定: object
- 条目数: 1
- 字段数(去重路径): 131

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `base_hp` | int | 100% | 65 |
| `base_mag_atk` | int | 100% | 66 |
| `base_mag_def` | int | 100% | 91 |
| `base_phy_atk` | int | 100% | 66 |
| `base_phy_def` | int | 100% | 49 |
| `base_spd` | int | 100% | 33 |
| `breeding.egg_add_glass_prob_array[]` | int | 100% | 1 |
| `breeding.egg_base_glass_prob_array[]` | int | 100% | 8 |
| `breeding.hatch_data` | int | 100% | 43200 |
| `breeding.height_high` | int | 100% | 31 |
| `breeding.height_low` | int | 100% | 23 |
| `breeding.id` | int | 100% | 3001001 |
| `breeding.is_contact_add_glass_prob` | bool | 100% | True |
| `breeding.is_contact_add_shining_prob` | null | 0% |  |
| `breeding.model_id` | int | 100% | 3001001 |
| `breeding.name` | str | 100% | 喵喵 |
| `breeding.pet_id` | int | 100% | 3001001 |
| `breeding.precious_egg_type` | null | 0% |  |
| `breeding.variants[].egg_add_glass_prob_array[]` | int | 100% | 1 |
| `breeding.variants[].egg_base_glass_prob_array[]` | int | 100% | 8 |
| `breeding.variants[].hatch_data` | int | 100% | 43200 |
| `breeding.variants[].height_high` | int | 100% | 31 |
| `breeding.variants[].height_low` | int | 100% | 23 |
| `breeding.variants[].id` | int | 100% | 3001001 |
| `breeding.variants[].is_contact_add_glass_prob` | bool | 100% | True |
| `breeding.variants[].is_contact_add_shining_prob` | null | 0% |  |
| `breeding.variants[].model_id` | int | 100% | 3001001 |
| `breeding.variants[].name` | str | 100% | 喵喵 |
| `breeding.variants[].pet_id` | int | 100% | 3001001 |
| `breeding.variants[].precious_egg_type` | null | 0% |  |
| `breeding.variants[].weight_high` | int | 100% | 1840 |
| `breeding.variants[].weight_low` | int | 100% | 1267 |
| `breeding.weight_high` | int | 100% | 1840 |
| `breeding.weight_low` | int | 100% | 1267 |
| `breeding_profile.egg_groups[]` | int | 100% | 6 |
| `breeding_profile.female_rate` | int | 100% | 50 |
| `breeding_profile.male_rate` | int | 100% | 50 |
| `breeding_profile.pet_base_id` | int | 100% | 3001 |
| `breeding_profile.proportion_male` | int | 100% | 5 |
| `catch_info.catch_ball_level` | int | 100% | 1 |
| `catch_info.catch_guarant_rate` | int | 100% | 1700 |
| `catch_info.catch_threshold` | int | 100% | 1000 |
| `default_legacy_type.id` | int | 100% | 2 |
| `default_legacy_type.localized.zh` | str | 100% | 草 |
| `default_legacy_type.name` | str | 100% | Grass |
| `evolution_tree.current_monster_id` | int | 100% | 3001 |
| `evolution_tree.max_depth` | int | 100% | 2 |
| `evolution_tree.species_id` | int | 100% | 2 |
| `evolution_tree.stages[].depth` | int | 100% | 0 |
| `evolution_tree.stages[].is_leader_stage` | bool | 100% | False |
| `evolution_tree.stages[].monsters[].evolution_conditions[]` | str | 100% | <empty> |
| `evolution_tree.stages[].monsters[].form` | str | 100% | 喵喵 |
| `evolution_tree.stages[].monsters[].id` | int | 100% | 3001 |
| `evolution_tree.stages[].monsters[].is_leader_form` | bool | 100% | False |
| `evolution_tree.stages[].monsters[].localized.zh` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.id` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.localized` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.name` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].name` | str | 100% | miaomiao |
| `evolution_tree.stages[].monsters[].species_id` | int | 100% | 2 |
| `evolution_tree.stages[].monsters[].sub_type` | null | 0% |  |
| `evolution_tree.total_unique_monsters` | int | 100% | 3 |
| `evolves_from_id` | null | 0% |  |
| `form` | str | 100% | 喵喵 |
| `id` | int | 100% | 3001 |
| `implemented` | bool | 100% | True |
| `is_leader_form` | bool | 100% | False |
| `leader_potential` | bool | 100% | False |
| `legacy_moves[].monster_id` | int | 100% | 3001 |
| `legacy_moves[].move.description` | str | 100% | 对敌方精灵造成魔法伤害。 |
| `legacy_moves[].move.energy_cost` | int | 100% | 2 |
| `legacy_moves[].move.icon_id` | str | 100% | 101073 |
| `legacy_moves[].move.id` | int | 100% | 7020910 |
| `legacy_moves[].move.localized.zh.description` | str | 100% | 对敌方精灵造成魔法伤害。 |
| `legacy_moves[].move.localized.zh.name` | str | 100% | 星星撞击 |
| `legacy_moves[].move.move_category` | str | 100% | Magic Attack |
| `legacy_moves[].move.move_type.id` | int | 100% | 1 |
| `legacy_moves[].move.move_type.localized.zh` | str | 100% | 普通 |
| `legacy_moves[].move.move_type.name` | str | 100% | Normal |
| `legacy_moves[].move.name` | str | 100% | 星星撞击 |
| `legacy_moves[].move.power` | int | 100% | 90 |
| `legacy_moves[].move_id` | int | 100% | 7020910 |
| `legacy_moves[].type_id` | int | 100% | 1 |
| `localized.zh.name` | str | 100% | 喵喵 |
| `main_type.id` | int | 100% | 2 |
| `main_type.localized.zh` | str | 100% | 草 |
| `main_type.name` | str | 100% | Grass |
| `move_pool[].description` | str | 100% | 造成物伤，自己回复1能量。 |
| `move_pool[].energy_cost` | int | 100% | 0 |
| `move_pool[].icon_id` | str | 100% | 700005 |
| `move_pool[].id` | int | 100% | 7020360 |
| `move_pool[].localized.zh.description` | str | 100% | 造成物伤，自己回复1能量。 |
| `move_pool[].localized.zh.name` | str | 100% | 抓挠 |
| `move_pool[].move_category` | str | 100% | Physical Attack |
| `move_pool[].move_type.id` | int | 100% | 1 |
| `move_pool[].move_type.localized.zh` | str | 100% | 普通 |
| `move_pool[].move_type.name` | str | 100% | Normal |
| `move_pool[].name` | str | 100% | 抓挠 |
| `move_pool[].power` | int | 100% | 35 |
| `move_stones[].description` | str | 100% | 对敌方精灵造成物理伤害。 |
| `move_stones[].energy_cost` | int | 100% | 2 |
| `move_stones[].icon_id` | str | 100% | 111017 |
| `move_stones[].id` | int | 100% | 7120200 |
| `move_stones[].localized.zh.description` | str | 100% | 对敌方精灵造成物理伤害。 |
| `move_stones[].localized.zh.name` | str | 100% | 毒沼 |
| `move_stones[].move_category` | str | 100% | Physical Attack |
| `move_stones[].move_type.id` | int | 100% | 10 |
| `move_stones[].move_type.localized.zh` | str | 100% | 毒 |
| `move_stones[].move_type.name` | str | 100% | Poison |
| `move_stones[].name` | str | 100% | 毒沼 |
| `move_stones[].power` | int | 100% | 80 |
| `name` | str | 100% | miaomiao |
| `preferred_attack_style` | str | 100% | Both |
| `species.id` | int | 100% | 2 |
| `species.localized.zh` | str | 100% | 行踪神秘 |
| `species.name` | str | 100% | miaomiao |
| `sub_type` | null | 0% |  |
| `trait.description` | str | 100% | 使用草系技能后，回复10%生命。 |
| `trait.icon_id` | str | 100% | 200076 |
| `trait.id` | int | 100% | 200076 |
| … | | | 其余 11 个字段已省略, 用 --depth 或单文件查看 |


---

## 3004.json

- 文件大小: 50.2 KB
- 顶层类型: dict
- 形态判定: object
- 条目数: 1
- 字段数(去重路径): 131

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `base_hp` | int | 100% | 120 |
| `base_mag_atk` | int | 100% | 80 |
| `base_mag_def` | int | 100% | 105 |
| `base_phy_atk` | int | 100% | 80 |
| `base_phy_def` | int | 100% | 105 |
| `base_spd` | int | 100% | 92 |
| `breeding.egg_add_glass_prob_array[]` | int | 100% | 1 |
| `breeding.egg_base_glass_prob_array[]` | int | 100% | 8 |
| `breeding.hatch_data` | int | 100% | 43200 |
| `breeding.height_high` | int | 100% | 29 |
| `breeding.height_low` | int | 100% | 23 |
| `breeding.id` | int | 100% | 3003001 |
| `breeding.is_contact_add_glass_prob` | bool | 100% | True |
| `breeding.is_contact_add_shining_prob` | null | 0% |  |
| `breeding.model_id` | int | 100% | 3003001 |
| `breeding.name` | str | 100% | 迪莫 |
| `breeding.pet_id` | int | 100% | 3003001 |
| `breeding.precious_egg_type` | null | 0% |  |
| `breeding.variants[].egg_add_glass_prob_array[]` | int | 100% | 1 |
| `breeding.variants[].egg_base_glass_prob_array[]` | int | 100% | 8 |
| `breeding.variants[].hatch_data` | int | 100% | 43200 |
| `breeding.variants[].height_high` | int | 100% | 29 |
| `breeding.variants[].height_low` | int | 100% | 23 |
| `breeding.variants[].id` | int | 100% | 3003001 |
| `breeding.variants[].is_contact_add_glass_prob` | bool | 100% | True |
| `breeding.variants[].is_contact_add_shining_prob` | null | 0% |  |
| `breeding.variants[].model_id` | int | 100% | 3003001 |
| `breeding.variants[].name` | str | 100% | 迪莫 |
| `breeding.variants[].pet_id` | int | 100% | 3003001 |
| `breeding.variants[].precious_egg_type` | null | 0% |  |
| `breeding.variants[].weight_high` | int | 100% | 3400 |
| `breeding.variants[].weight_low` | int | 100% | 2660 |
| `breeding.weight_high` | int | 100% | 3400 |
| `breeding.weight_low` | int | 100% | 2660 |
| `breeding_profile.egg_groups[]` | int | 100% | 1 |
| `breeding_profile.female_rate` | int | 100% | 50 |
| `breeding_profile.male_rate` | int | 100% | 50 |
| `breeding_profile.pet_base_id` | int | 100% | 3004 |
| `breeding_profile.proportion_male` | int | 100% | 5 |
| `catch_info.catch_ball_level` | int | 100% | 1 |
| `catch_info.catch_guarant_rate` | null | 0% |  |
| `catch_info.catch_threshold` | null | 0% |  |
| `default_legacy_type.id` | int | 100% | 5 |
| `default_legacy_type.localized.zh` | str | 100% | 光 |
| `default_legacy_type.name` | str | 100% | Light |
| `evolution_tree.current_monster_id` | int | 100% | 3004 |
| `evolution_tree.max_depth` | int | 100% | 1 |
| `evolution_tree.species_id` | int | 100% | 1 |
| `evolution_tree.stages[].depth` | int | 100% | 0 |
| `evolution_tree.stages[].is_leader_stage` | bool | 100% | False |
| `evolution_tree.stages[].monsters[].evolution_conditions[]` | str | 100% | <empty> |
| `evolution_tree.stages[].monsters[].form` | str | 100% | default |
| `evolution_tree.stages[].monsters[].id` | int | 100% | 3004 |
| `evolution_tree.stages[].monsters[].is_leader_form` | bool | 100% | False |
| `evolution_tree.stages[].monsters[].localized.zh` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.id` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.localized` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].main_type.name` | str | 100% | <max-depth> |
| `evolution_tree.stages[].monsters[].name` | str | 100% | dimo |
| `evolution_tree.stages[].monsters[].species_id` | int | 100% | 1 |
| `evolution_tree.stages[].monsters[].sub_type` | null | 0% |  |
| `evolution_tree.total_unique_monsters` | int | 100% | 7 |
| `evolves_from_id` | null | 0% |  |
| `form` | str | 100% | default |
| `id` | int | 100% | 3004 |
| `implemented` | bool | 100% | True |
| `is_leader_form` | bool | 100% | False |
| `leader_potential` | bool | 100% | True |
| `legacy_moves[].monster_id` | int | 100% | 3004 |
| `legacy_moves[].move.description` | str | 100% | 对敌方精灵造成魔法伤害。 |
| `legacy_moves[].move.energy_cost` | int | 100% | 2 |
| `legacy_moves[].move.icon_id` | str | 100% | 101073 |
| `legacy_moves[].move.id` | int | 100% | 7020910 |
| `legacy_moves[].move.localized.zh.description` | str | 100% | 对敌方精灵造成魔法伤害。 |
| `legacy_moves[].move.localized.zh.name` | str | 100% | 星星撞击 |
| `legacy_moves[].move.move_category` | str | 100% | Magic Attack |
| `legacy_moves[].move.move_type.id` | int | 100% | 1 |
| `legacy_moves[].move.move_type.localized.zh` | str | 100% | 普通 |
| `legacy_moves[].move.move_type.name` | str | 100% | Normal |
| `legacy_moves[].move.name` | str | 100% | 星星撞击 |
| `legacy_moves[].move.power` | int | 100% | 90 |
| `legacy_moves[].move_id` | int | 100% | 7020910 |
| `legacy_moves[].type_id` | int | 100% | 1 |
| `localized.zh.name` | str | 100% | 迪莫 |
| `main_type.id` | int | 100% | 5 |
| `main_type.localized.zh` | str | 100% | 光 |
| `main_type.name` | str | 100% | Light |
| `move_pool[].description` | str | 100% | 对敌方精灵造成物理伤害。 |
| `move_pool[].energy_cost` | int | 100% | 1 |
| `move_pool[].icon_id` | str | 100% | 700001 |
| `move_pool[].id` | int | 100% | 7020370 |
| `move_pool[].localized.zh.description` | str | 100% | 对敌方精灵造成物理伤害。 |
| `move_pool[].localized.zh.name` | str | 100% | 猛烈撞击 |
| `move_pool[].move_category` | str | 100% | Physical Attack |
| `move_pool[].move_type.id` | int | 100% | 1 |
| `move_pool[].move_type.localized.zh` | str | 100% | 普通 |
| `move_pool[].move_type.name` | str | 100% | Normal |
| `move_pool[].name` | str | 100% | 猛烈撞击 |
| `move_pool[].power` | int | 100% | 65 |
| `move_stones[].description` | str | 100% | 对敌方精灵造成魔法伤害。 |
| `move_stones[].energy_cost` | int | 100% | 3 |
| `move_stones[].icon_id` | str | 100% | 703102 |
| `move_stones[].id` | int | 100% | 7050180 |
| `move_stones[].localized.zh.description` | str | 100% | 对敌方精灵造成魔法伤害。 |
| `move_stones[].localized.zh.name` | str | 100% | 气泡 |
| `move_stones[].move_category` | str | 100% | Magic Attack |
| `move_stones[].move_type.id` | int | 100% | 4 |
| `move_stones[].move_type.localized.zh` | str | 100% | 水 |
| `move_stones[].move_type.name` | str | 100% | Water |
| `move_stones[].name` | str | 100% | 气泡 |
| `move_stones[].power` | int | 100% | 100 |
| `name` | str | 100% | dimo |
| `preferred_attack_style` | str | 100% | Both |
| `species.id` | int | 100% | 1 |
| `species.localized.zh` | str | 100% | 迪莫 |
| `species.name` | str | 100% | dimo |
| `sub_type` | null | 0% |  |
| `trait.description` | str | 100% | 造成克制伤害后，获得攻防速+20%，并回复2能量。 |
| `trait.icon_id` | str | 100% | 200191 |
| `trait.id` | int | 100% | 200191 |
| … | | | 其余 11 个字段已省略, 用 --depth 或单文件查看 |


---

## ACTIVITY_INHERITANCE_CONF.json

- 文件大小: 5.6 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 1
- 行主键样例: 3100001
- 字段数(去重路径): 7
- 注意: BinData 外包装已剥离：RocoDataRows=1 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `acceleration_date` | str | 100% | 2025-11-14 04:00:00 |
| `acceleration_rate` | int | 100% | 8 |
| `appearance` | int | 100% | 1 |
| `color_type[]` | int | 100% | 1 |
| `day_num` | int | 100% | 21 |
| `id` | int | 100% | 3100001 |
| `pet_whitelist[]` | int | 100% | 3008 |


---

## EGG_TYPE_CONF.json

- 文件大小: 4.5 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 9
- 行主键样例: 1, 2, 3
- 字段数(去重路径): 9
- 注意: BinData 外包装已剥离：RocoDataRows=9 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `ID` | int | 100% | 1 ； 2 ； 3 |
| `ball_range[]` | int | 89% | 0 |
| `cant_give_away` | bool | 89% | True |
| `display_order` | int | 100% | 100000 ； 107 ； 104 |
| `icon` | str | 89% | PaperSprite'/Game/NewRoco/Modules/System/Common/Raw/Frames/i… |
| `icon_tex` | str | 44% | MaterialInstanceConstant'/Game/ArtRes/UI/TUI/Materials/MI_UI… |
| `model_tex` | str | 44% | MaterialInstanceConstant'/Game/ArtRes/Material/Characters/Pe… |
| `precious_egg_type` | int | 89% | 1 ； 2 ； 3 |
| `small_icon` | str | 89% | PaperSprite'/Game/NewRoco/Modules/System/Common/Raw/Frames/i… |


---

## HOME_PET_LAY_EGG_RATE_CONF.json

- 文件大小: 6.6 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 65
- 行主键样例: 1, 2, 3
- 字段数(去重路径): 4
- 注意: BinData 外包装已剥离：RocoDataRows=65 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `egg_laying_nest_num` | int | 85% | 1 ； 2 ； 3 |
| `id` | int | 100% | 1 ； 2 ； 3 |
| `nest_num` | int | 100% | 1 ； 2 ； 3 |
| `pet_lay_egg_rate` | int | 69% | 250 ； 375 ； 500 |


---

## PETBASE_CONF.json

- 文件大小: 4.7 MB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 1065
- 行主键样例: 3001, 3002, 3003
- 字段数(去重路径): 174
- 注意: BinData 外包装已剥离：RocoDataRows=1065 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `Catch_Threshold_Bonus` | int | 100% | 10000 |
| `Catch_Threshold_Bonustime` | int | 100% | 1 |
| `JL_photo_res` | str | 8% | Texture2D'/Game/NewRoco/Modules/System/Handbook/Raw/HBPhoto/… |
| `JL_photo_shiny_res` | str | 14% | Texture2D'/Game/NewRoco/Modules/System/Handbook/Raw/HBPhoto/… |
| `JL_res` | str | 97% | Texture2D'/Game/NewRoco/Modules/System/Common/Icon/Pet1024/J… |
| `JL_shiny_res` | str | 17% | Texture2D'/Game/NewRoco/Modules/System/Common/Icon/Pet1024/J… |
| `JL_small_res` | str | 97% | Texture2D'/Game/NewRoco/Modules/System/Common/Icon/Pet256/JL… |
| `JL_small_shiny_res` | str | 17% | Texture2D'/Game/NewRoco/Modules/System/Common/Icon/Pet256/JL… |
| `Pet_Circadian` | int | 18% | 1 ； 2 |
| `SUM_race` | int | 100% | 346 ； 361 ； 382 |
| `ai_group_info_id` | int | 100% | 3001 ； 3002 ； 3003 |
| `appearTime` | int | 8% | 2 ； 1 |
| `audio_config_id` | int | 99% | 3001 ； 3002 ； 3003 |
| `axial_density` | str | 100% | 1.15 ； 1.4 ； 0.5 |
| `ban_free` | int | 1% | 1 |
| `base_point_limit` | int | 100% | 126 |
| `base_point_type` | int | 100% | 1 |
| `belong_season` | int | 17% | 2 ； 1 |
| `boss_type` | int | 86% | 22 ； 21 ； 20 |
| `bosspetbase_id` | int | 66% | 3025 ； 3033 ； 3032 |
| `bosspetbase_id_arry[]` | int | 22% | 3025 ； 3033 ； 3032 |
| `bosspetbase_rule` | int | 9% | 2 |
| `bosspetbase_rule_param[]` | int | 9% | 10000005 ； 10000006 ； 10000004 |
| `break_award_sort` | int | 100% | 1 ； 2 ； 3 |
| `break_spec_item_id` | int | 1% | 105001 ； 105002 |
| `can_swim` | int | 7% | 1 |
| `card_res_offset[]` | float | 82% | 0.0 ； -11.0 ； 20.0 |
| `card_res_ui_percentage` | float | 88% | 1.142428 ； 1.051868 ； 1.023833 |
| `common_enhance` | int | 8% | 2500 |
| `completeness` | int | 93% | 1 |
| `consume_role_hp` | int | 96% | 1 |
| `critical_dam` | int | 100% | 20000 |
| `custom_glass_egg_piece` | int | 99% | 112001 ； 112002 ； 112003 |
| `degenerate_pet_id` | int | 56% | 3033 ； 3032 ； 3025 |
| `demon_enhance` | int | 7% | 2500 |
| `description` | str | 97% | 喜欢阳光，喜欢新鲜的空气，会摇晃尾巴，受到惊吓会快速逃跑。虽然很胆小，但有时候也很调皮。 ； 漂浮在水面上的精灵，没事吐个泡泡，头顶有一个红色的蝴蝶结。不在水中的时候，身体上也覆盖了一层液体薄膜。 ； 像一团迸发的小火花，坦诚炙热，生性勇敢无畏。能熟练运用火元素，偶尔有点冒失，是值得信赖的伙伴。 |
| `dragon_enhance` | int | 3% | 2500 |
| `ecology_feature[]` | int | 100% | 0 ； 3 ； 4 |
| `egg_group[]` | int | 88% | 6 ； 12 ； 1 |
| `electric_enhance` | int | 5% | 2500 |
| `enjoy_field_type[]` | int | 100% | 3 ； 4 ； 6 |
| `evolution_need[].evolution_need_data1[]` | int | 60% | 1 ； 3 ； 2 |
| `evolution_need[].evolution_need_data2[]` | int | 2% | 18 ； 1 ； 3 |
| `evolution_need[].evolution_need_type` | int | 60% | 1 ； 7 ； 11 |
| `evolution_need_items[].evolution_need_item` | int | 15% | 100202 ； 100201 ； 100604 |
| `evolution_need_items[].number` | int | 17% | 10 ； 5 ； 2 |
| `evolution_need_level` | int | 60% | 36 ； 32 ； 40 |
| `evolution_need_money` | int | 17% | 30000 ； 15000 ； 12000 |
| `evolution_or_not` | int | 14% | 1 |
| `evolution_pet_id[]` | int | 58% | 3025 ； 3033 ； 3032 |
| `evolution_reward_items[].evolution_reward_item` | int | 17% | 100009 |
| `evolution_reward_items[].reward_number` | int | 17% | 10 ； 20 ； 15 |
| `evolution_task_id` | int | 0% | 1130023 |
| `evolution_type` | int | 60% | 1 ； 2 |
| `falling_resistance` | int | 100% | 100 |
| `fight_enhance` | int | 5% | 2500 |
| `fire_enhance` | int | 11% | 2500 |
| `form` | str | 18% | 蓬松的样子 ； 海神球形态 ； 枯水期的样子 |
| `formation_ui_scale` | float | 100% | 1.0 |
| `ghost_enhance` | int | 6% | 2500 |
| `grass_enhance` | int | 21% | 2500 |
| `grow_x_individuality` | int | 100% | 3 |
| `habit_1` | str | 93% | 行踪有些难以捉摸 ； 月牙湖岸、圣所前哨、叽叽喳喳台地 ； 叽叽喳喳台地 |
| `habit_2` | str | 1% | 不常出现 ； 成群出没 |
| `habit_3` | str | 0% | 据说奥贝斯坦湖出现过 |
| `handbook_capsule_offset[]` | float | 57% | 0.0 |
| `handbook_standpaint_bg` | str | 84% | Texture2D'/Game/NewRoco/Modules/System/Handbook/Raw/Common/Q… |
| `handbook_ui_percentage` | float | 100% | 0.7010623 ； 0.5854052 ； 0.51085 |
| `handbook_unknown_bg` | str | 84% | Texture2D'/Game/NewRoco/Modules/System/Handbook/Raw/Common/Q… |
| `hate_field_type[]` | int | 99% | 4 ； 20 ； 5 |
| `have_shiny` | int | 16% | 1 |
| `height_high` | int | 100% | 75 ； 65 ； 71 |
| `height_low` | int | 100% | 53 ； 45 ； 54 |
| `home_npc_id` | int | 100% | 710001 ； 710002 ； 710003 |
| `hp_max_first` | int | 100% | 10 |
| `hp_max_race` | int | 100% | 65 ； 75 ； 70 |
| `ice_enhance` | int | 7% | 2500 |
| `id` | int | 100% | 3001 ； 3002 ； 3003 |
| `individuality_lower_limit` | int | 100% | 7 ； 10 |
| `individuality_upper_limit` | int | 100% | 10 |
| `insect_enhance` | int | 8% | 2500 |
| `legal_petbase` | int | 81% | 1 |
| `level_skill_conf_id` | int | 100% | 3001 ； 3002 ； 3003 |
| `light_enhance` | int | 4% | 2500 |
| `max_energy` | int | 99% | 10 |
| `mechanic_enhance` | int | 3% | 2500 |
| `mimic_skill` | int | 0% | 7000170 |
| `mimic_target` | int | 4% | 20004 ； 20037 ； 20003 |
| `model_conf` | int | 100% | 14039 ； 14040 ； 14041 |
| `model_height` | float | 9% | -50.0 ； -100.0 ； -70.0 |
| `moe_enhance` | int | 8% | 2500 |
| `move_type` | str | 99% | 步行 ； 浮游 ； 地面 |
| `name` | str | 100% | 喵喵 ； 水蓝蓝 ； 火花 |
| `nature_ids[]` | int | 100% | 1 |
| `npc_id` | int | 100% | 50343 ； 50344 ； 50345 |
| `pet_bond_id` | int | 100% | 402 ； 301 ； 502 |
| `pet_chaos_feature` | int | 95% | 200076 ； 200107 ； 200146 |
| `pet_classis_id` | int | 100% | 3 ； 6 ； 17 |
| `pet_egg` | int | 95% | 107001 ； 107002 ； 107003 |
| `pet_egg_shining` | int | 14% | 150722 ； 150704 ； 150705 |
| `pet_evolution_id[]` | int | 97% | 4 ； 1 ； 2 |
| `pet_feature` | int | 95% | 200076 ； 200107 ； 200146 |
| `pet_glass_feature` | int | 95% | 200076 ； 200107 ； 200146 |
| `pet_habitat_group_role_type` | int | 100% | 1005 ； 1007 ； 1004 |
| `pet_idle_skill` | int | 100% | 7000030 |
| `pet_lackenergy_skill` | int | 100% | 7000010 |
| `pet_reaction[]` | int | 98% | 4002 ； 3002 ； 2004 |
| `pet_scale` | int | 100% | 1 ； 2 ； 3 |
| `pet_scroe` | int | 97% | 500 ； 1500 ； 1000 |
| `pet_settled_basic_reward` | int | 83% | 1200 ； 4000 ； 3000 |
| `pet_style` | str | 82% | 精灵无法使用完整人类语言，只能发出简单音节或拟声词，和个别最简单的表意文字，部分精灵会根据精灵种族特征相关（昆虫嗡嗡、鸟… ； 精灵无法使用完整人类语言，只能发出简单音节或拟声词表达情况，部分精灵会根据精灵种族特征相关（昆虫嗡嗡、鸟类嘶鸣等）有一些… ； 该精灵不说话 |
| `pet_text` | str | 81% | 喵~喵喵~ ； 哗——啦!啦——! ； 噼啪~噼啪噼啪! |
| `pet_track_fail_desc` | str | 100% | 由于昼夜或者天气的原因，这只精灵还没有出现哦！ |
| `pet_track_npc_id[]` | int | 100% | 10014 ； 10015 ； 10016 |
| `pet_ui_camera_type` | int | 100% | 2 ； 4 ； 3 |
| `pet_ui_percentage` | float | 100% | 0.72 ； 0.7 ； 1.0 |
| `petfree_sort` | int | 86% | 4 ； 9 ； 6 |
| `petpage_capsule_offset[]` | float | 64% | 0.0 |
| `petpage_ui_percentage` | float | 100% | 0.4123896 ； 0.344356 ； 0.3005 |
| `phantom_enhance` | int | 5% | 2500 |
| … | | | 其余 54 个字段已省略, 用 --depth 或单文件查看 |


---

## PET_BLOOD_CONF.json

- 文件大小: 27.9 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 24
- 行主键样例: 1, 2, 3
- 字段数(去重路径): 21
- 注意: BinData 外包装已剥离：RocoDataRows=24 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `attribute_type` | int | 88% | 39 ； 40 ； 41 |
| `blood` | int | 100% | 1 ； 2 ； 3 |
| `blood_name` | str | 100% | 水 ； 电系血脉 ； 翼 |
| `blood_skill[]` | int | 100% | 7700001 ； 7700002 ； 7700003 |
| `blood_tips` | int | 100% | 1 ； 2 |
| `blood_type` | int | 100% | 2 ； 3 ； 4 |
| `change_blood_action[]` | int | 88% | 15 ； 29 |
| `change_to_this_blood_action[]` | int | 83% | 15 ； 26 ； 39 |
| `icon` | str | 100% | PaperSprite'/Game/NewRoco/Modules/System/Common/Icon/XueMai/… |
| `icon_1` | str | 83% | PaperSprite'/Game/NewRoco/Modules/System/Common/Icon/XueMai1… |
| `icon_activity_limited_flower_seed` | str | 75% | PaperSprite'/Game/NewRoco/Modules/System/Common/Icon/huazhon… |
| `icon_flower` | str | 75% | PaperSprite'/Game/NewRoco/Modules/System/MagicManual/Raw/Mag… |
| `icon_flower_2` | str | 75% | Texture2D'/Game/NewRoco/Modules/System/TeamBattle/Raw/TeamBa… |
| `icon_magicbook_limited_flower_seed` | str | 75% | PaperSprite'/Game/NewRoco/Modules/System/MagicManual/Raw/Mag… |
| `id` | int | 100% | 1 ； 2 ； 3 |
| `inherit_or_not` | int | 75% | 1 |
| `is_precious` | int | 21% | 1 |
| `name` | str | 100% | 普通系血脉 ； 地 ； 虫系血脉 |
| `star_ratio` | int | 100% | 10000 ； 50000 |
| `team_battle_location` | str | 100% | /Game/ArtRes/Effects/BP/Xuemai/Color7/BP_Xuemai_TeamBattle_B… ； /Game/ArtRes/Effects/BP/Xuemai/Color7/BP_Xuemai_TeamBattle_G… ； /Game/ArtRes/Effects/BP/Xuemai/Color7/BP_Xuemai_TeamBattle_O… |
| `tips_desc` | str | 17% | 可以响应洛克的【进化之力】，在战斗中进化或激活远古血脉 ； 该血脉精灵，队伍中最多上阵1只，力竭时-2魔力 ； 拥有4个随机技能，无法更换，也无法学习新技能 |


---

## PET_CLASSIS_CONF.json

- 文件大小: 1.6 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 17
- 行主键样例: 1, 2, 3
- 字段数(去重路径): 3
- 注意: BinData 外包装已剥离：RocoDataRows=17 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `id` | int | 100% | 1 ； 2 ； 3 |
| `name` | str | 100% | ？？？类精灵 ； 漂浮类精灵 ； 猫咪类精灵 |
| `pet_classis` | int | 100% | 1 ； 2 ； 3 |


---

## PET_EGG_CONF.json

- 文件大小: 713.7 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 1623
- 行主键样例: 3001001, 3002001, 3003001
- 字段数(去重路径): 22
- 注意: BinData 外包装已剥离：RocoDataRows=1623 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `close_level` | int | 0% | 5 |
| `egg_add_glass_prob_array[]` | int | 68% | 1 ； 0 ； 2 |
| `egg_add_shining_prob_array[]` | int | 7% | 2 ； 0 ； 1 |
| `egg_base_glass_prob_array[]` | int | 68% | 8 ； 531 ； 400 |
| `egg_base_shining_prob_array[]` | int | 7% | 400 ； 5191 ； 531 |
| `form` | str | 12% | 蹦蹦种子（首领血脉） ； 绿草精灵 ； 伊贝儿 |
| `hatch_data` | int | 100% | 43200 ； 72000 ； 28800 |
| `height_high` | int | 100% | 31 ； 27 ； 29 |
| `height_low` | int | 100% | 23 ； 19 ； 21 |
| `id` | int | 100% | 3001001 ； 3002001 ； 3003001 |
| `is_contact_add_glass_prob` | bool | 68% | True |
| `is_contact_add_shining_prob` | bool | 7% | True |
| `model_id` | int | 100% | 3001001 ； 3002001 ； 3003001 |
| `name` | str | 100% | 喵喵 ； 迪莫（光系血脉） ； 迪莫 |
| `pet_bond_name` | int | 0% | 1 |
| `pet_id` | int | 100% | 3001001 ； 3002001 ； 3003001 |
| `precious_egg_type` | int | 47% | 1 ； 2 ； 5 |
| `random_eggs_group[].effect` | int | 25% | 1 |
| `random_eggs_group[].random_weight` | int | 25% | 100 |
| `voice_percent[]` | int | 100% | 0 |
| `weight_high` | int | 100% | 1840 ； 1360 ； 3400 |
| `weight_low` | int | 100% | 1267 ； 998 ； 2660 |


---

## PET_EVOLUTION_CONF.json

- 文件大小: 226.1 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 309
- 行主键样例: 1, 2, 3
- 字段数(去重路径): 13
- 注意: BinData 外包装已剥离：RocoDataRows=309 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `allow_show_team_battle_star` | int | 28% | 1 |
| `allow_show_team_battle_star_array[]` | int | 100% | 99 ； 1 |
| `evolution_chain[].pet_name` | str | 100% |  |
| `evolution_chain[].petbase_id` | int | 100% | 3002 ； 3003 ； 3004 |
| `evolution_chain[].stage` | int | 100% | 1 |
| `evolution_chain[].unit_type[]` | int | 100% | 5 ； 4 ； 6 |
| `evolution_group` | int | 97% | 1 ； 2 ； 3 |
| `handbook_evolution_group` | int | 97% | 1 ； 2 ； 3 |
| `id` | int | 100% | 1 ； 2 ； 3 |
| `name` | str | 100% | 水蓝蓝进化链 ； 喵喵进化链 ； 赤毛鸡仔进化链 |
| `pvp_mute_group` | int | 100% | 1 ； 2 ； 3 |
| `statistics_evolution_group` | int | 100% | 1 ； 2 ； 3 |
| `talent_random_id` | int | 100% | 2 |


---

## PET_HANDBOOK.json

- 文件大小: 454.7 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 347
- 行主键样例: 1, 2, 3
- 字段数(去重路径): 12
- 注意: BinData 外包装已剥离：RocoDataRows=347 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `belong_area_handbook[]` | int | 100% | 1 |
| `description_habitat` | str | 100% | 喵喵 ； 鸭吉吉 ； 硬壳精灵 |
| `id` | int | 100% | 1 ； 2 ； 3 |
| `include_petbase_id[].petbase_id[]` | int | 100% | 3004 ； 3001 ； 3025 |
| `name` | str | 100% | 迪莫 ； 行踪神秘 ； 草之灵 |
| `pet_topic[].topic_Id` | int | 100% | 1 |
| `pet_topic[].topic_cnt` | int | 100% | 1 |
| `pet_topic[].topic_desc` | str | 100% |  |
| `pet_topic[].topic_reward` | int | 100% | 202001 |
| `pet_topic[].topic_type` | int | 100% | 1 |
| `roco_scale` | float | 100% | 1.2 ； 1.0 ； 0.85 |
| `type_desc` | str | 100% | 迪莫 ； 永远的伙伴 ； 行踪神秘 |


---

## PET_RANDOM_EGG_CONF.json

- 文件大小: 10.6 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 14
- 行主键样例: 1, 2, 3
- 字段数(去重路径): 15
- 注意: BinData 外包装已剥离：RocoDataRows=14 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `RradientSpeed` | float | 100% | 0.3 |
| `icon_mark_mat` | str | 100% | Texture2D'/Game/ArtRes/AnimSequence/Pets/EggRandom/Tex/T_Egg… |
| `icon_mutation_mat` | str | 100% | MaterialInstanceConstant'/Game/ArtRes/UI/TUI/Materials/MI_UI… |
| `icon_mutation_safety_mat` | str | 36% | MaterialInstanceConstant'/Game/ArtRes/UI/TUI/Materials/MI_UI… |
| `id` | int | 100% | 1 ； 2 ； 3 |
| `is_precious` | bool | 93% | True |
| `known_mutation_glass_color` | bool | 36% | True |
| `known_mutation_glass_particle` | bool | 50% | True |
| `model_id` | int | 100% | 3000001 |
| `model_mark_tex` | str | 100% | Texture2D'/Game/ArtRes/AnimSequence/UI/UI_Egg_001/Tex/T_EggR… ； Texture2D'/Game/ArtRes/AnimSequence/UI/UI_Egg_001/Tex/T_UI_R… |
| `model_mutation_mat` | str | 100% | MaterialInstanceConstant'/Game/ArtRes/AnimSequence/UI/UI_Egg… |
| `mutation_param1` | int | 7% | 15 |
| `mutation_param2` | int | 21% | 1 ； 2 ； 3 |
| `mutation_type` | int | 79% | 8 ； 32 |
| `precious_egg_type` | int | 93% | 1 ； 6 ； 8 |


---

## PET_TALENT_CONF.json

- 文件大小: 48.7 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 91
- 行主键样例: 1, 101, 102
- 字段数(去重路径): 20
- 注意: BinData 外包装已剥离：RocoDataRows=91 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `active_type` | int | 21% | 1 ； 2 |
| `can_add` | int | 100% | 1 ； 6 ； 2 |
| `condition_group[].talent_condition` | int | 95% | 2 ； 3 ； 202 |
| `condition_group[].talent_condition_param[]` | int | 30% | 2000 ； 1000 ； 18 |
| `desc` | str | 91% | 投掷本精灵一定可以触发背袭，包括警惕性极高的噩梦污染精灵。 ； 本精灵的采集范围更大。 ； 本精灵再成长一些后可以携带其他洛克同乘。 |
| `editor_name1` | str | 86% | 1~1000 ； 下架 ； 下架，备用 |
| `editor_name2` | str | 19% | 1级特性 ； 嵌套 ； 投掷采集 |
| `effect_group[].effect` | int | 99% | 101 ； 2 ； 122 |
| `effect_group[].effect_param` | int | 88% | 1 ； 20000 ； 105 |
| `filter_enum_value` | str | 13% | PTFN_TALENT_1 ； PTFN_TALENT_2 ； PTFN_TALENT_3 |
| `icon` | str | 11% | PaperSprite'/Game/NewRoco/Modules/System/Travel/Raw/Frames/i… |
| `icon_visible_switch` | bool | 5% | True |
| `id` | int | 100% | 1 ； 101 ； 102 |
| `name` | str | 100% | 奇袭 ； 灵巧 ； 同乘 |
| `new_talent_id` | int | 54% | 1 |
| `priority` | int | 13% | 1 ； 2 ； 7 |
| `remove` | bool | 54% | True |
| `spec_desc` | str | 2% | 爱矿石 ； 爱旅行 |
| `talent_color` | str | 98% | 272727FF ； 5C9F11FF ； AE3D3EFF |
| `type` | int | 12% | 2 ； 3 |


---

## SKILL_CONF.json

- 文件大小: 1.6 MB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 1510
- 行主键样例: 200000, 200001, 200002
- 字段数(去重路径): 30
- 注意: BinData 外包装已剥离：RocoDataRows=1510 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `cd_round[]` | int | 100% | 0 ； 99 |
| `contact_type` | int | 100% | 1 |
| `dam_para[]` | int | 100% | 0 |
| `damage_type` | int | 100% | 1 |
| `delete_resonance_sk_black_list[]` | int | 10% | 20111160 ； 20230460 ； 20010054 |
| `delete_resonance_sk_black_list_layer[]` | int | 10% | 99 ； 1 |
| `delete_resonance_sk_black_list_target[]` | int | 10% | 1 ； 7 |
| `desc` | str | 100% | 回合末恢复10能量。 ； 神秘的光之精灵 ； 回合结束回复满生命 |
| `describe_type[]` | int | 99% | 0 |
| `energy_cost[]` | int | 100% | 0 |
| `flavor_text` | str | 1% | “嚼嚼嚼……” ； 免费的才是最贵的。 |
| `hit_para` | int | 100% | 10000 |
| `icon` | str | 100% | Texture2D'/Game/NewRoco/Modules/System/BattleUI/Raw/Atlas/Fe… |
| `id` | int | 100% | 200000 ； 200001 ； 200002 |
| `name` | str | 100% | GM被动 ； 光之精灵 ； GM不死 |
| `res_id` | str | 100% | /Game/ArtRes/Effects/G6Skill/Buff/200003 ； /Game/ArtRes/Effects/G6Skill/Jineng/200001 ； /Game/ArtRes/Effects/G6Skill/Buff/G6_Wat_JHJT_200059 |
| `resonance_sk_black_list[]` | int | 2% | 1004034 ； 1004035 ； 1004036 |
| `resonance_sk_black_list_feature[]` | int | 2% | 200107 ； 200076 ； 200146 |
| `skill_dam_type` | int | 100% | 1 ； 2 ； 7 |
| `skill_feature` | int | 36% | 1 |
| `skill_priority` | int | 99% | 1 |
| `skill_result[].buff_group_level` | int | 85% | 1 ； 10 ； 2 |
| `skill_result[].cast_moment` | int | 95% | 10 ； 11 ； 12 |
| `skill_result[].effect_id` | int | 95% | 20170170 ； 20171381 ； 1034001 |
| `skill_result[].result_target_type` | int | 95% | 1 ； 4 ； 5 |
| `skill_result[].success_rate` | int | 95% | 10000 |
| `target_blood_limit[]` | int | 100% | 0 |
| `target_count` | int | 100% | 1 |
| `target_type` | int | 100% | 9 ； 1 |
| `type` | int | 100% | 2 |


---

## PET_CONF.json

- 文件大小: 821.6 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 6708
- 行主键样例: 2000605, 2000606, 2000607
- 字段数(去重路径): 5
- 注意: BinData 外包装已剥离：RocoDataRows=6708 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `base_id` | int | 100% | 3011 ； 3050 ； 3060 |
| `id` | int | 100% | 2000605 ； 2000606 ； 2000607 |
| `is_task_reward` | bool | 1% | True |
| `name` | str | 100% | 恶魔狼 ； 记忆石 ； 小灵面 |
| `pet_info_id` | int | 100% | 2000605 ； 2000606 ； 2000607 |


---

## LEVEL_SKILL_CONF.json

- 文件大小: 2.4 MB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 884
- 行主键样例: 3001, 3002, 3003
- 字段数(去重路径): 28
- 注意: BinData 外包装已剥离：RocoDataRows=884 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `blood_skill_COMMON` | int | 87% | 7020910 ； 7020790 ； 7020370 |
| `blood_skill_DEMON` | int | 87% | 7180160 ； 7180210 ； 7180080 |
| `blood_skill_DRAGON` | int | 87% | 7100150 ； 7100210 ； 7100120 |
| `blood_skill_ELECTRIC` | int | 87% | 7110250 ； 7110280 ； 7110300 |
| `blood_skill_FIGHT` | int | 87% | 7140140 ； 7140100 ； 7140230 |
| `blood_skill_FIRE` | int | 87% | 7040260 ； 7040300 ； 7040370 |
| `blood_skill_GHOST` | int | 87% | 7170250 ； 7170260 ； 7170220 |
| `blood_skill_GRASS` | int | 87% | 7030170 ； 7030330 ； 7030430 |
| `blood_skill_ICE` | int | 87% | 7090160 ； 7090350 ； 7090250 |
| `blood_skill_INSECT` | int | 87% | 7130180 ； 7130220 ； 7130260 |
| `blood_skill_LIGHT` | int | 87% | 7060200 ； 7060230 ； 7060210 |
| `blood_skill_MECHANIC` | int | 87% | 7070170 ； 7070110 ； 7070010 |
| `blood_skill_MOE` | int | 87% | 7160200 ； 7160230 ； 7160240 |
| `blood_skill_PHANTOM` | int | 87% | 7190280 ； 7190400 ； 7190360 |
| `blood_skill_STONE` | int | 87% | 7080200 ； 7080400 ； 7080120 |
| `blood_skill_TOXIC` | int | 87% | 7120190 ； 7120200 ； 7120120 |
| `blood_skill_WATER` | int | 87% | 7050230 ； 7050170 ； 7050330 |
| `blood_skill_WING` | int | 87% | 7150300 ； 7150310 ； 7150190 |
| `blood_skill_level_point` | int | 100% | 15 |
| `id` | int | 100% | 3001 ； 3002 ； 3003 |
| `legendary_skill` | int | 1% | 7180230 ； 7999108 |
| `legendary_skill_condition` | int | 1% | 3182 ； 3232 |
| `level[].level_gain_skill` | int | 87% | 1 |
| `level[].level_point` | int | 87% | 1 |
| `level[].param` | int | 87% | 7020360 ； 7020780 ； 7020370 |
| `level[].stage` | int | 87% | 1 |
| `machine_skill_group[].machine_skill_id` | int | 87% | 7120200 ； 7090290 ； 7150210 |
| `machine_skill_group[].machine_skill_name` | str | 87% | 毒沼 ； 寒风吹 ； 风矢 |


---

## PET_INFO_CONF.json

- 文件大小: 630.9 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 1440
- 行主键样例: 1, 2, 3
- 字段数(去重路径): 27
- 注意: BinData 外包装已剥离：RocoDataRows=1440 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `ball_id` | int | 93% | 100002 ； 100286 |
| `blood_id` | int | 88% | 5 ； 4 ； 3 |
| `chaos_prob` | int | 1% | 10000 |
| `custom_glass.glass_param_1` | int | 1% | 1 ； 1000 |
| `custom_glass.glass_type` | int | 1% | 2 |
| `exp` | int | 90% | 190 ； 844865 ； 828710 |
| `gender` | int | 88% | 1 ； 2 |
| `glass_prob` | int | 8% | 10000 ； 1 ； 2596 |
| `height_percent[]` | int | 100% | 3333 ； 0 ； 5000 |
| `hp_max_talent` | int | 83% | 8 ； 10 |
| `id` | int | 100% | 1 ； 2 ； 3 |
| `is_unlock_all_machine_skill` | bool | 88% | True |
| `learn_skill_id` | int | 85% | 3004 ； 3005 ； 3006 |
| `nature_id[]` | int | 94% | 23 ； 28 ； 26 |
| `pet_break_times` | int | 88% | 5 |
| `pet_grow_times` | int | 88% | 50 |
| `pet_talent_rate` | int | 6% | 1 ； 4 |
| `phy_attack_talent` | int | 39% | 8 |
| `phy_defence_talent` | int | 22% | 8 |
| `shining_prob` | int | 2% | 10000 |
| `spe_attack_talent` | int | 36% | 8 |
| `spe_defence_talent` | int | 24% | 8 |
| `speed_talent` | int | 60% | 8 |
| `talent_id` | int | 88% | 1 |
| `talent_rand_value` | int | 0% | 8 |
| `voice_percent[]` | int | 100% | 50 ； 0 ； 99 |
| `weight_percent[]` | int | 88% | 5000 |


---

## TYPE_DICTIONARY.json

- 文件大小: 28.8 KB
- 顶层类型: dict
- 形态判定: id_map
- 条目数: 22
- 行主键样例: 1, 2, 3
- 字段数(去重路径): 34
- 注意: BinData 外包装已剥离：RocoDataRows=22 条，LocalizationStrings=0 条

| 字段路径 | 类型 | 非空率 | 样例 |
|---|---|---|---|
| `evo_banding_color` | str | 59% | #CEF7FFFF ； #70ECA0FF ； #FF7B7AFF |
| `evo_bg_path` | str | 95% | evo_cao ； evo_putong ； evo_huo |
| `field_res` | str | 86% | PaperSprite'/Game/NewRoco/Modules/System/Common/Icon/Species… |
| `hint_res` | str | 95% | PaperSprite'/Game/NewRoco/Modules/System/BattleUI/Raw/Atlas/… |
| `id` | int | 100% | 1 ； 2 ； 3 |
| `rolecard_favorite_pets_colour` | str | 82% | #3b7a96 ； #4fad67 ； #d24308 |
| `rolecard_favorite_pets_icon` | str | 82% | PaperSprite'/Game/NewRoco/Modules/System/Friend/Raw/Business… |
| `rolecard_favorite_pets_sequence` | int | 82% | 5 ； 1 ； 3 |
| `short_name` | str | 100% | 无 ； 火 ； 冰系 |
| `synchron_banner_res` | str | 86% | Texture2D'/Game/NewRoco/Modules/System/PetUI/Raw/PetTeam/img… |
| `synchron_petbag_icon` | str | 86% | PaperSprite'/Game/NewRoco/Modules/System/PetUI/Raw/PetBag/Fr… |
| `tips_base_icon` | str | 95% | PaperSprite'/Game/NewRoco/Modules/System/Common/Raw/Frames/i… ； PaperSprite'/Game/NewRoco/Modules/System/Common/Icon/Species… |
| `tips_res` | str | 95% | PaperSprite'/Game/NewRoco/Modules/System/Common/Raw/Frames/i… |
| `type_icon` | str | 86% | PaperSprite'/Game/NewRoco/Modules/System/Common/Icon/Species… |
| `type_immunity[]` | int | 91% | 20860020 ； 20030040 ； 20030030 |
| `type_name` | str | 100% | 无系别 ； 火系 ； 地 |
| `type_restraint10` | int | 36% | -1 ； 1 |
| `type_restraint11` | int | 18% | 1 ； -1 |
| `type_restraint12` | int | 36% | -1 ； 1 |
| `type_restraint13` | int | 18% | -1 ； 1 |
| `type_restraint14` | int | 27% | -1 ； 1 |
| `type_restraint15` | int | 23% | -1 ； 1 |
| `type_restraint16` | int | 23% | 1 ； -1 |
| `type_restraint17` | int | 32% | -1 ； 1 |
| `type_restraint18` | int | 27% | 1 ； -1 |
| `type_restraint19` | int | 59% | -1 ； 1 |
| `type_restraint2` | int | 9% | 1 ； -1 |
| `type_restraint20` | int | 18% | 1 ； -1 |
| `type_restraint3` | int | 41% | 1 ； -1 |
| `type_restraint4` | int | 32% | -1 ； 1 |
| `type_restraint5` | int | 18% | 1 ； -1 |
| `type_restraint6` | int | 18% | 1 ； -1 |
| `type_restraint8` | int | 45% | -1 ； 1 |
| `type_restraint9` | int | 36% | -1 ； 1 |


## 补充盘点 · 属性关系与技能例外（2026-12-13）

`public/data/types.json` 为 19 项数组，主键来自 id，映射通过英文 name 与 type.name_en 对账。页面中文名由已入库的 type.name 提供。Leader 不进入矩阵。以下两个数组的每个元素是攻击属性的英文名，当前记录本身是防守方。

| 字段 | 入库方向 | 数量 |
|---|---|---:|
| vulnerable_to | 数组元素 → 当前属性，克制 | 50 |
| resistant_to | 数组元素 → 当前属性，抵抗 | 63 |
| 两数组均无 | 补足剩余有向组合，包括对角线 | 211 |

`tools/import_type_rules.py` 先验证固定 SHA-256 和所有映射，拒绝重复、冲突与未知名称。源文件只读。4f685ac 中 move.effect_desc 对 7060220「天光」注明系别随天气变化，故排除。7130150「虫击」、7130350「草虫冲击」存在条件下忽略抵抗的效果，只展示基础倍率并附原始条件。物攻、魔攻中 5 项 power 为空，展示条件威力。
