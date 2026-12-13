# 接口契约（P7 · v1）

> 服务：FastAPI · 同步 SQLAlchemy 2.x · PyMySQL · 端口 8000（本地）
> 2026-12-13 增量扩展至 17 个接口。原接口契约保留。参数模型及可交互示例见本机 /docs。
> 统一错误体：`{"code": "...", "message": "...", "detail": ...}`；成功响应直接返回数据（分页接口返回 `{items,total,page,size}`）。

| # | 方法 | 路径 | 状态 |
|---|---|---|---|
| 0 | GET | `/health` | ✅ 已实现 |
| 1 | GET | `/api/meta/types` | ✅ 已实现 |
| 2 | GET | `/api/sprites` | ✅ P8 已实现（属性分层排序） |
| 3 | GET | `/api/sprites/{id}` | ✅ P9 已实现（固定 3 次查询） |
| 4 | GET | `/api/moves` | ✅ P9 已实现 |
| 5 | GET | `/api/moves/{id}/learners` | ✅ P9 已实现（EXISTS 半连接） |
| 6 | POST | `/api/egg/solve` | ✅ P10 已实现（明牌蛋；三蛋回归通过） |
| 7 | POST | `/api/egg/candidates` | ✅ D-027 已实现，随机蛋双区间命中、面积排序、无概率 |

| # | 方法 | 路径 | 功能 |
|---|---|---|---|
| 8 | GET | `/api/analysis/compare` | 三只以内同图对比 |
| 9 | GET | `/api/analysis/rankings` | 分组榜单、聚合与分页 |
| 10 | GET | `/api/sprites/{sprite_id}/evolution-tree` | 可见家族森林 |
| 11 | GET | `/api/evolution/path` | 起点到目标的有向路径 |
| 12 | POST | `/api/moves/search-combination` | 正反向技能组合 |
| 13 | GET | `/api/types/matrix` | 已核验单属性矩阵 |
| 14 | GET | `/api/types/effectiveness` | 单次攻击倍率 |
| 15 | GET | `/api/sprites/{sprite_id}/matchups` | 目标弱点与抗性 |
| 16 | POST | `/api/analysis/counters` | 具备实际攻击技能的精灵 |

---

## 0. `GET /health`

```json
{"status":"ok","db":"ok","version":"0.1.0"}
```

`db` 项真执行 `SELECT 1`；失败返回 `"db":"down"`（HTTP 仍 200，供探活区分进程活/库活）。

## 1. `GET /api/meta/types`

按 `type.sort_order` 升序，**只返回 `is_filterable=1` 的 18 条**（排除 19 首领 / 20 未知）。

```json
[
  {"id":4,"name":"水","name_en":"Water","sort_order":1},
  {"id":3,"name":"火","name_en":"Fire","sort_order":2},
  {"id":2,"name":"草","name_en":"Grass","sort_order":3}
]
```

## 2. `GET /api/sprites`

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `keyword` | string | 否 | 匹配 `display_name` / 英文 slug / 图鉴编号 |
| `attr1` | int | 否 | 第一属性 id（`types.json` 空间） |
| `attr2` | int | 否 | 第二属性 id；只传 `attr1` 即单选，走 D-008 特例 |
| `page` / `size` | int | 否 | 默认 1 / 20，`size ≤ 100` |

响应（P8 实测，选火+草、仅已实装：total=126，tier 分布 2/48/76）：

```json
{
  "items": [
    {"id":3081,"display_name":"治愈兔","attr1":{"id":3,"name":"火"},"attr2":{"id":14,"name":"萌"},
     "stat_total":358,"handbook_no":null,"implemented":true,
     "tier":1,"grp":1}
  ],
  "total": 12, "page": 1, "size": 20,
  "groups": [{"tier":1,"count":3},{"tier":2,"count":5},{"tier":3,"count":4}]
}
```

- 排序：`tier, 组间序, 组内 type.sort_order, sprite.id`（工程方案 §4.4 + D-008 单选特例）；
- `groups` 给前端画分割线，`items` 已按序平铺（前端不必重排）。

## 3. `GET /api/sprites/{id}`

```json
{
  "id": 3014, "display_name": "阿米亚特", "base_name": "阿米亚特", "form_name": null,
  "types": [{"id":6,"name":"地"}],
  "stats": {"hp":60,"phy_atk":60,"phy_def":60,"mag_atk":60,"mag_def":60,"spd":60,"total":360},
  "family": {"id": 123, "name": "阿米亚特家族"},
  "evolution": {"from": [{"id":3013,"display_name":"…","condition":"等级达到 16 级"}],
                  "to":   [{"id":3015,"display_name":"…","condition":"等级达到 16 级"}]},
  "moves": {"level":[{"id":7020360,"name":"抓挠","level":1}], "stone":[…], "pool":[…]},
  "medal": {"big_min":48.886,"small_max":38.714,"basis":"adult"}
}
```

- `medal` 来自 `v_medal_threshold`（成体口径）；
- 固定查询次数（详情 1 + 学习面 1 + 进化 1），禁止 N+1；
- 同 `base_name` 不同 `form_name` 的精灵互不串数据（按 `id` 取）。

## 4. `GET /api/moves`

`?keyword=&page=&size=`，按 `name` 模糊匹配 530 条技能：

```json
{"items":[{"id":7020490,"name":"偷袭","type":{"id":1,"name":"普通"},"category":"physical",
           "cost":3,"power":85,"effect_desc":"造成物伤，自己回复1能量。"}],
 "total":1,"page":1,"size":20}
```

## 5. `GET /api/moves/{id}/learners`

```json
{
  "move": {"id":7020490,"name":"偷袭"},
  "self":  [{"sprite_id":3049,"display_name":"白发懒人","family":"白发懒人家族","level":47}],
  "stone": [{"sprite_id":3101,"display_name":"动力猿","family":"动力猿家族"}]
}
```

- 用 `EXISTS` 半连接（不是 `JOIN + DISTINCT`），同一精灵只出现一次；
- `self` 含 `pool` 时 `level` 为 `null`（页面显示"等级未知"）。

## 6. `POST /api/egg/solve`（**蛋反解**，不是 predict）

请求：

```json
{"weight_kg": 19.618, "size_cm": 33, "sprite_id": 3014}
```

- `weight_kg > 0`、`size_cm > 0`，否则 **422**；
- `sprite_id` 可选：不传 = 全部候选；传了 = 只验这一只（**明牌蛋**，父母已知），跳过 `quality` 门槛，只校验蛋是否落在该精灵区间内；
- 不传 `sprite_id` 时仍只取 `quality='ok'` 的区间（D-018 B 口径，180 条可用）。

响应（P10 实现后）：

```json
{
  "input": {"weight_kg": 19.618, "size_cm": 33},
  "assumptions": [
    "孵化无随机数：蛋的体型百分比 = 出生精灵的体型百分比",
    "体型百分比 t 由体重唯一确定，尺寸是按 t 派生后被取整的",
    "各候选种族等先验、t 在区间内均匀（正态仅作对照）"
  ],
  "candidates": [
    {
      "sprite_id": 3014, "display_name": "阿米亚特",
      "t": 0.99, "t_pct": 99.0,
      "egg_range_kg": [13.475, 19.680], "egg_range_cm": [24, 33],
      "predicted_body": {"weight_kg": 49.093, "height_cm": 78.8},
      "residual_cm": 0.09,
      "medal": "big",
      "prob_model": 0.93
    }
  ]
}
```

规则与边界：

- `t = (weight_kg − weight_min) / (weight_max − weight_min)`，必须 ∈ [0,1]；
- `medal`：`t ≥ 0.98 → "big"`，`t ≤ 0.02 → "small"`，否则 `null`；
- `residual_cm = |size_cm − h_pred|`，容差 ≤ **0.6 cm**；超出容差的候选**不删除**，按残差升序排在后面（页面标注"尺寸不符"）；
- 同一精灵多条区间命中时取残差最小的一条；
- 输入不落在任何区间 → `"candidates": []`（HTTP 200，不报错）；
- `prob_model` 是"均匀假设下的后验"，**页面必须同时展示 `assumptions` 与 `residual_cm`**，不许只给百分比（词包红线）。

错误码：

| HTTP | code | 场景 |
|---|---|---|
| 422 | `VALIDATION_ERROR` | 负数 / 0 / 非数字 |
| 501 | `NOT_IMPLEMENTED` | P7 阶段的占位 |
| 500 | `INTERNAL_ERROR` | 未捕获异常（响应不含堆栈） |

## 7. `POST /api/egg/candidates`（**随机蛋**：给候选物种，不给概率）

> D-026（2026-11-08）：18 个随机蛋实测证明「蛋的 t = 成体的 t」不成立（r≈0.05），
> 随机蛋只携带**物种尺度**；因此随机蛋不再做单点反解，改成「双区间命中 + 距中点排序」。

请求：

```json
{"weight_kg": 5.74, "size_cm": 37, "limit": 50}
```

响应（2026-11-08 实测，5.74 kg / 37 cm）：

```json
{
  "input": {"weight_kg": 5.74, "size_cm": 37},
  "assumptions": [
    "随机蛋的重量、尺寸都在该物种的蛋区间内随机取值（与成体大小无关）",
    "候选 = 蛋重区间与蛋尺寸区间同时命中的已实装精灵",
    "区间面积（蛋重区间×尺寸区间）越小越靠前，即区间越窄越“具体”；面积相同再比重心距离；第一名不是概率"
  ],
  "total": 12,
  "candidates": [
    {
      "sprite_id": 3019, "display_name": "蹦蹦花",
      "types": [{"id":2,"name":"草"}],
      "egg_range_kg": [4.2, 6.1], "egg_range_cm": [30, 39],
      "body_range_kg": [11.0, 17.0], "body_range_cm": [60, 85],
      "egg_area": 35.7, "mid_dist": 0.32, "quality": "ok", "is_best": true
    }
  ]
}
```

规则与边界：

- 双区间都 `BETWEEN` 才算命中（含端点）；`quality != ok` 的区间标记 `suspect`，仍展示但页面加「区间可疑」徽章；
- `egg_area = wspan × hspan`，升序；同一精灵多条区间命中时取面积最小的那条；面积相同再按 `mid_dist = |w − wc| / (wspan/2) + |h − hc| / (hspan/2)` 升序；
- **不返回 `prob_model`/百分比**：候选之间没有先验可谈，第一名只标「最可能」；
- `limit` 默认 50、最大 200；候选为空返回 `total: 0` + HTTP 200；
- 前端 `/egg` 分「随机蛋 / 明牌蛋」两个 tab：随机蛋走本接口，明牌蛋仍走 `/api/egg/solve`（t、成体、奖牌、残差）。

## 8. 研究室数值分析

- GET `/api/analysis/compare?ids=3001&ids=3002&ids=3003`。1–3 个不同的正整数，返回 items、scale 和合并榜参与数 total。每项有 id、name、display_name、types、is_leader_form、stat_total、stats、delta、ranking。首只为基准，缺失数据的名次为空，任一侧缺失时差值为空。初始三只总和 370、372、368。
- GET `/api/analysis/rankings?metric=stat_total&leader_scope=all&type_id=4&page=1&size=24`。metric 默认为 stat_total，还支持 hp、phy_atk、phy_def、mag_atk、mag_def、spd。范围 normal（默认）、leader、all。type_id 可省略，或设为 1–18。page 从 1 起，size 1–100。返回 items、total、page、size、average、highest、lowest。每项含 ranking 与 score。空页仍保留统计值。

## 9. 进化

- GET `/api/sprites/3307/evolution-tree` 返回 family_id、current_root、roots 和 nodes。每个节点含 root_id、depth、parent_id、condition 与精灵摘要。父指针即对应真实边，空条件表示未收录。
- GET `/api/evolution/path?from_id=3307&to_id=5050` 返回 reachable、reason、steps 与有序 nodes。例子为 3307、3451、5050 共两步。同一节点为零步。逆向、兄弟分支、独立起点和跨族返回 200 及具体原因，不可达的 steps 为 null。不存在或未实装返回 404。多父、跨族边、循环或超过 32 步返回 409。

## 10. 技能组合

POST `/api/moves/search-combination`，以下请求返回 73 只。各组按 ID 去重后上限 8，至少填一组。match_mode 为 all（默认）、any、at_least，只有 at_least 需要 min_matches，范围 1 至包含项数。

```json
{
  "include_move_ids":[7020490,7020620,7021110],
  "exclude_move_ids":[7020970],
  "match_mode":"at_least",
  "min_matches":2,
  "learn_scope":"all",
  "leader_scope":"all",
  "type_ids":[],
  "type_mode":"any",
  "stat_floors":{},
  "page":1,
  "size":24
}
```

组合和进攻候选共用以下可选条件。learn_scope 取 all、native（level + pool）、level、stone 或 pool。leader_scope 默认 all。type_ids 最多两个不同的 1–18，type_mode 取 any 或 all。stat_min、stat_max 限制总和，stat_floors 接收形如 `{"hp":70,"spd":60}` 的单项下限。设置任何数值限制均排除全零记录。分页同排行。参数冲突或未知编号返回 422。

返回每只精灵的 hits、skills。每个技能含 move_id、name 以及来源数组 sources。来源含 method、level，空数组代表未命中。仅排除查询结果没有包含技能证据。

## 11. 版本化属性分析

以下四个接口都返回 snapshot 和 rule。缺少已核验完整版本时返回 200，rule 为 null，message 说明原因，数据数组为空。可用版本包含 id、version_label、source_ref、source_sha256、verified_at。正式服务没有切换到候选版本的请求参数。

- GET `/api/types/matrix` 返回 324 个 cells，字段为 attack_type_id、defense_type_id 和 multiplier。
- GET `/api/types/effectiveness?attack_type_id=2&defense_type_id=5&second_type_id=6`，第二防守属性可省略，两个防守属性不能相同。返回 defense_type_ids 和一项 effects，含 primary、secondary、multiplier 和 group。
- GET `/api/sprites/3451/matchups` 自动使用精灵属性，返回各攻击属性的 18 项 effects。
- POST `/api/analysis/counters`，例如 `{"target_id":3451,"attack_type_id":2,"learn_scope":"native"}`。target_id 必填，attack_type_id 可选，可附加 §10 公共条件。每只候选包含 best_multiplier、skill_count、skills。技能证据含 move_id、name、type_id、category、multiplier、power、condition、sources。power 为空时显示条件威力。

### 11.1 独立的课设快照

GET `/api/types/snapshot` 不接收版本选择参数。成功时返回 snapshot（提交和日期）、source（固定版本的原文件链接）、cells（324 项）。每项只含 attack_type_id、defense_type_id、relation，三个取值分别为 weak（攻击克制防守）、resist（防守抵抗攻击）、neutral（中性）。例如火攻草守返回 `{"attack_type_id":3,"defense_type_id":2,"relation":"weak"}`。

只读取固定 pending 快照。记录缺失、状态变化、摘要不符、缺格或格子变动都返回 409。该接口不输出倍率或合成结果，不影响 §11 的四个核验接口。
