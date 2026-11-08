# 人工数据覆盖层（overrides）

> 用途：在不改数据库、不改上游快照的前提下，补充或修正游戏数据。
> 每次 `tools/import_all.py` 都会在基础导入之后、**同一个事务里**重放本目录的 CSV；任何一行失败 → 整批回滚。

## 通用规则

1. **每行必须有 `source` 与 `recorded_at`**：来源（如 `BWIKI 2026-10-30`、`游戏内实测`、`官方公告`）与日期。缺了会直接报错回滚。
2. 只写"要改的东西"，不需要整行数据；空单元格 = 不改。
3. 幂等：基础数据每次全量重建，覆盖层每次重放，重复执行结果一致。
4. 新增精灵请用 `sprite_new.csv`（id 已存在会报错，改数据用 `sprite_patch.csv`）。
5. 运行方式：`py -3.12 -X utf8 tools/import_all.py`（自动应用）；只校验不提交：`py -3.12 -X utf8 tools/apply_overrides.py`。

## 文件与用途

| 文件 | 用途 | 关键列 |
|---|---|---|
| `sprite_delete.csv` | 删除占位精灵（默认只删 `stat_total=0`，确需删有数据的填 `force=1`） | sprite_id, force, source, recorded_at |
| `move_new.csv` | 新增技能 | id, name, type_id, category, cost, power, effect_desc |
| `sprite_new.csv` | 新增精灵 | id, name(英文 slug), base_name, form_name, family_id **或** family_name, attr1_id, attr2_id, 6 项种族值, body_*, implemented |
| `sprite_patch.csv` | 修正已有精灵 | sprite_id + 要改的列（种族值/属性/身体区间/图鉴号/implemented/random_egg_ok…） |
| `sprite_move_patch.csv` | 增删学习面 | op(add/remove), sprite_id, move_id, learn_method(level/stone/pool), learn_level |
| `egg_range_patch.csv` | 增删蛋区间 | op(add/remove), sprite_id, variant_id, weight_min/max, height_min/max, hatch_seconds |
| `evolution_rule.csv` | **批量正则替换**进化条件 | pattern, replacement（回溯引用用 `$1`） |
| `evolution_override.csv` | 单条进化条件 / 边 | to_sprite_id, mode(append/replace/insert/delete), condition(insert 可留空 → NULL), from_sprite_id(insert/delete 必填) |

## 示例

### 1. 修正进化条件（多菇丁：等级 + 大世界下雨）

```csv
from_sprite_id,to_sprite_id,mode,condition,source,recorded_at
3378,3379,replace,等级达到 36 级；大世界下雨时,游戏内实测,2026-10-30
```

- `replace` 整条替换；`append` 追加到现有条件后；`insert` 新增一条进化边（需 `from_sprite_id`，`condition` 留空写 NULL）；`delete` 删除 `from_sprite_id → to_sprite_id` 这条边（不校验 condition）。
- 不知道 `to_sprite_id` 时先查库：`SELECT id, display_name FROM sprite WHERE display_name='多菇丁';`

### 1.1 批量替换（正则，一次改很多条）

`evolution_rule.csv`，在单条 override **之前**执行，适合“措辞统一”的改动：

```csv
pattern,replacement,source,recorded_at
需激活第 ([0-9]+) 条进化分支,突破 $1 次,游戏内实测,2026-10-30
```

- 语义是 MySQL `REGEXP_REPLACE(evolve_condition, pattern, replacement)`；
- 回溯引用用 **`$1`**（不是 `\1`）；整条不匹配就不会被改；
- 想只改某一条，仍用 `evolution_override.csv`（后者优先级更高）。

### 2. 同步种族值 / 学习面（版本更新后）

```csv
sprite_id,base_name,display_name,attr1_id,attr2_id,hp,phy_atk,phy_def,mag_atk,mag_def,spd,body_weight_min,body_weight_max,body_height_min,body_height_max,handbook_no,implemented,is_leader_form,source,recorded_at
3081,,,,,,,,,,,120,,,40,,,,,BWIKI 2026-11-01,2026-11-01
```

只写 `hp=120`、`body_weight_min=40`，其余留空。改了 `base_name` 而没给 `display_name` 时，会自动按「基础名（形态）」重算显示名。

```csv
op,sprite_id,move_id,learn_method,learn_level,source,recorded_at
add,3081,7020490,level,52,BWIKI 2026-11-01,2026-11-01
remove,3081,7020360,stone,,BWIKI 2026-11-01,2026-11-01
```

### 3. 新增精灵（含新技能、新家族、蛋区间、头像）

先加技能（若新精灵带新技能）：

```csv
id,name,type_id,category,cost,power,effect_desc,source,recorded_at
7999999,新技能,3,magic,4,80,造成魔伤。,游戏内实测,2026-11-01
```

再加精灵（`family_name` 不存在会自动建家族；也可以填已有 `family_id`）：

```csv
id,name,base_name,form_name,family_id,family_name,attr1_id,attr2_id,hp,phy_atk,phy_def,mag_atk,mag_def,spd,body_weight_min,body_weight_max,body_height_min,body_height_max,handbook_no,is_leader_form,implemented,source,recorded_at
950001,xinjingling,新精灵,,,新精灵家族,3,14,70,80,60,50,55,90,5.2,7.8,60,80,900,0,1,游戏内实测,2026-11-01
```

学习面、蛋区间分别写 `sprite_move_patch.csv`、`egg_range_patch.csv`。
头像：把 `<slug>.webp`（256px，slug = `name` 列）放进 `frontend/public/portraits/`，缺图会自动回退首字块。

### 4. 删除占位/重复记录

```csv
sprite_id,force,source,recorded_at
4086,0,游戏内实测（0 种族值占位）,2026-10-30
```

- 默认只允许删 `stat_total=0` 的精灵；`force=1` 才允许删有数据的（谨慎）。
- 会连带删除它的 `sprite_move`、进化边（双向）、蛋区间、回归用例引用。

## 校验与回滚

- 导入结束后自动跑 `tools/dbcheck.py`：行数、9 条断言、7 条外键、三蛋回归；
- 覆盖层写错 → 导入整体回滚，库里保持上一次成功状态；
- 覆盖层只影响数据库，`docs/import-report.md` 的对账数字会变，记得同步更新。
