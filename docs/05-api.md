# 接口契约（P7 · v1）

> 服务：FastAPI · 同步 SQLAlchemy 2.x · PyMySQL · 端口 8000（本地）
> 契约状态：P7 冻结；业务接口暂返回 **501**，P8–P10 按本文件实现，前端 P11 按本文件对接。
> 统一错误体：`{"code": "...", "message": "...", "detail": ...}`；成功响应直接返回数据（分页接口返回 `{items,total,page,size}`）。

| # | 方法 | 路径 | 状态 |
|---|---|---|---|
| 0 | GET | `/health` | ✅ 已实现 |
| 1 | GET | `/api/meta/types` | ✅ 已实现 |
| 2 | GET | `/api/sprites` | ✅ P8 已实现（属性分层排序） |
| 3 | GET | `/api/sprites/{id}` | ✅ P9 已实现（固定 3 次查询） |
| 4 | GET | `/api/moves` | ✅ P9 已实现 |
| 5 | GET | `/api/moves/{id}/learners` | ✅ P9 已实现（EXISTS 半连接） |
| 6 | POST | `/api/egg/solve` | ✅ P10 已实现（三蛋回归通过） |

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
| `implemented` | bool | 否 | `true` 只看已实装（613 条）；不传=全部 1065 |
| `page` / `size` | int | 否 | 默认 1 / 20，`size ≤ 100` |

响应（P8 实测，选火+草：total=235，tier 分布 5/112/118）：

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
{"weight_kg": 19.618, "size_cm": 33}
```

- `weight_kg > 0`、`size_cm > 0`，否则 **422**；
- 候选只取 `v_egg_range_qc.quality='ok'` 的区间（D-018 B 口径，180 条可用）。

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
