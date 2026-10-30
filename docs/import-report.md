# 导入报告（P6 · v1.3）

> 执行：2026-10-27 · 目标库 `roco` · 上游 commit `4f685ac` · MySQL 8.4.9
> 命令：`py -3.12 -X utf8 tools/import_all.py`（建表/种子另行执行）
> 结果：**8 张表全部导入，对账差值逐条解释，`db/verify.sql` 断言与孤儿全 0**

---

## 1. 对账总表

| 表 | 源 | 源条目数 | 入库行数 | 差值 | 差值原因 |
|---|---|---|---|---|---|
| `type` | `db/seed/type_order.sql`（源自 `types.json` 19 条） | 20 | 20 | 0 | 19 条元素属性 + 补充 `20/未知`（8 条非精灵占位用） |
| `family` | `pets.evolution_tree` 并查集（1065 只） | 508 | 508 | 0 | 由并查集推导，非独立源文件 |
| `sprite` | `pets/{id}.json` ×1065 | 1065 | 1065 | 0 | 全量入，含 452 只未实装与 8 条非精灵占位（D-009） |
| `move` | `pets` 内嵌技能对象（并集） | 530 | 530 | 0 | `move_pool` ∪ `move_stones` |
| `evolution` | `pets.evolves_from_id` | 470 | 470 | 0 | 127 条无条件文本 → NULL；另按 D-021 过滤 1198 条材料条件（1114 条「消耗」+ 84 条「需准备…材料」） |
| `sprite_move` | `LEVEL_SKILL_CONF` + `pets` | 20112（原始） | **20083** | **−29** | 64 个 `LEVEL_SKILL` id 不属于任何 sprite（如 3220–3224、20001…），其 `level[]` 行共 29 条被跳过；`stone` 9035 与 `pool` 2866 均无差异 |
| `sprite_egg_range` | `pets.breeding.variants[]` | 3690（原始） | **219** | **−3471** | 见 §2：前缀归属 609 条 → 去重 390 条 7/8 位重复 → 219 条；3081 条跨精灵污染被排除 |
| `egg_case` | 手写（2026-10-27 实测） | 3 | 3 | 0 | 不是训练集，不参与预测（D-017） |

`sprite_move` 拆分：`level` **8182**（原始 8211 −29）+ `stone` 9035 + `pool` 2866 = 20083。

---

## 2. 蛋区间为什么从 3690 条变成 219 条（B 口径）

`pets.breeding.variants[]` 里混着**同族其他精灵**的区间，必须按规则归属（工程方案 §4.6）。实测：

| 步骤 | 条数 | 说明 |
|---|---|---|
| 原始 variants | 3690 | 298 只精灵 |
| id 前缀命中（`DIV 1000` 或 `DIV 10000`） | 609 | 219 只精灵 |
| 去掉 7 位/8 位重复（同一区间两个 id） | **219** | 每只恰好 1 条 |
| 被排除的跨精灵污染 | 3081 | 例：`3002 水蓝蓝` 的 variants 指向"迪莫（光系血脉）" |

**质量标记（B 口径）**：219 条全部入库，用 `v_egg_range_qc` 按 0.35/0.40 比值（±1%）判定：

| quality | 条数 |
|---|---|
| `ok` | **180** |
| `suspect` | **39** |

可疑样例（比值偏离）：

```text
3002 水蓝蓝    variant=3002001  0.998–1.360 kg   ratio=(1.001, 0.809)
3009 赤毛鸡仔  variant=3009001  0.001–0.010 kg   ratio=(0.286, 0.250)
3010 恶魔叮    variant=3010001  1.260–1.640 kg   ratio=(1.000, 0.788)
3034 蒲公英    variant=3034001  0.035–0.120 kg   ratio=(1.000, 0.500)
3060 小灵面    variant=3060001  0.035–0.060 kg   ratio=(1.000, 0.273)
3168 阿布      variant=3168001  5.572–6.368 kg   ratio=(1.000, 0.726)
```

> 蛋反解接口（P10）只用 `v_egg_range_qc.quality='ok'` 的 180 条；可疑区间保留在库里供人工复核，不删除（AGENTS §4：不许静默清洗）。

---

## 3. 幂等

连续执行两次 `import_all.py`：

```text
第 1 次：family 508 / sprite 1065 / move 530 / evolution 470 / sprite_move 20083 / sprite_egg_range 219 / egg_case 3
第 2 次：family 508 / sprite 1065 / move 530 / evolution 470 / sprite_move 20083 / sprite_egg_range 219 / egg_case 3
```

实现：单事务内「子表→父表 DELETE，父表→子表 INSERT」；不使用 `REPLACE`（会先删后插、级联触发，且掩盖外键错误）。

---

## 4. 导入后自检（`tools/dbcheck.py`）

```text
type 20 | family 508 | sprite 1065 | move 530 | evolution 470
sprite_move 20083 | sprite_egg_range 219 | egg_case 3

checks（8 条）violations 全 0
外键孤儿（7 条）全 0
种子：type_rows=20, distinct_sort=20, filterable=18
```

中文抽样：

```text
[精灵] 3081 | 治愈兔 | 火 | 萌 | stat_total=358   （dbcheck 直接 join type 出中文名，避免口述错配）
[技能] 7020490 | 偷袭 | type=1 | cost=3 | power=85
[学习面] 3049 白发懒人 level 47 / 3090 火尾瓦特 level 46 / 3091 火尾战士 level 46 …
```

CHECK 拒绝（负例）：

```text
INSERT INTO sprite_egg_range ... weight_min=20.0, weight_max=10.0, height_min=30, height_max=20
ERROR 3819 (HY000): Check constraint 'chk_ser_height' is violated.
```

三枚实蛋 SQL 复算：

```text
蛋 19.577 kg / 33.0 cm -> sprite 3014  t=0.98340  body=49.022  medal=big  (期望 big)
蛋 19.618 kg / 33.0 cm -> sprite 3014  t=0.99001  body=49.093  medal=big  (期望 big)
蛋 19.678 kg / 33.0 cm -> sprite 3014  t=0.99968  body=49.197  medal=big  (期望 big)
```

---

## 5. 耗时与遗留

- 构建数据集 0.7 s，写库 0.7 s（本机，1065 sprite + 20k 中间表）。
- 遗留：
  1. 39 条可疑蛋区间待人工复核（`v_egg_range_qc`，不阻塞 P7）；
  2. `sprite_move` 的 64 个孤儿 `LEVEL_SKILL` id 已在报告中列出，未建"缺失精灵"占位；
  3. 未做：`PET_HANDBOOK` 描述、血脉技能、克制矩阵（均为可选扩展）。
