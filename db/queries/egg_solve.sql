-- ============================================================
-- 蛋反解（P10 核心 SQL，单条完成 t 计算、候选排序、模型概率归一）
-- 参数：:w 蛋重 kg，:h 蛋尺寸 cm（都是 DECIMAL），:sid 已知物种 id 或 NULL（明牌蛋）
--
-- 模型（工程方案 v1.3 §4.5）：
--   t = (w - weight_min) / (weight_max - weight_min)          ∈ [0,1]
--   h_pred = height_min + t * (height_max - height_min)       尺寸是派生量
--   res = |h - h_pred|                                        弱确认（尺寸取整）
--   tolerance = min(0.5 + 0.005 * hspan/wspan, 1.0)
--   成体重 = body_min + t * (body_max - body_min)
--   奖牌   = t >= 0.98 big | t <= 0.02 small | NULL
--   prob_model = (1/wspan) / Σ(1/wspan)   （均匀假设下的后验）
--
-- 只用 v_egg_range_qc.quality = 'ok' 的 180 条（D-018 B 口径）；
-- 同一精灵多区间命中时按残差取一条（ROW_NUMBER）。
-- ============================================================
WITH raw AS (
    SELECT
        r.id                    AS range_id,
        r.sprite_id,
        r.variant_id,
        s.display_name,
        r.weight_min,
        r.weight_max,
        r.height_min,
        r.height_max,
        s.body_weight_min,
        s.body_weight_max,
        s.body_height_min,
        s.body_height_max,
        (r.weight_max - r.weight_min) AS wspan,
        (r.height_max - r.height_min) AS hspan
    FROM sprite_egg_range r
    JOIN sprite s ON s.id = r.sprite_id
    WHERE (r.weight_max - r.weight_min) > 0
      AND s.implemented = 1            -- 未实装暂不进入候选（D-020）
      AND :w BETWEEN r.weight_min AND r.weight_max
      AND (:sid IS NULL OR r.sprite_id = :sid)   -- 明牌蛋：指定已知物种（D-026）
      -- 质量门槛与 v_egg_range_qc 同一口径（0.35/0.40 ±1%），此处内联以免视图物化挡住区间索引；
      -- 指定物种时跳过门槛，避免“已知物种却查不到”
      AND (:sid IS NOT NULL OR (
            s.body_weight_min > 0 AND s.body_weight_max > 0
        AND ABS(r.weight_min / s.body_weight_min - 0.35) <= 0.0035
        AND ABS(r.weight_max / s.body_weight_max - 0.40) <= 0.004))
),
calc AS (
    SELECT
        raw.*,
        (:w - weight_min) / wspan                                   AS t,
        ABS(:h - (height_min + (:w - weight_min) / wspan * hspan))  AS res,
        body_weight_min + (:w - weight_min) / wspan
            * (body_weight_max - body_weight_min)                   AS pred_body_weight,
        body_height_min + (:w - weight_min) / wspan
            * (body_height_max - body_height_min)                   AS pred_body_height,
        LEAST(0.5 + 0.005 * hspan / wspan, 1.0)                     AS tolerance
    FROM raw
),
ranked AS (
    SELECT calc.*,
           ROW_NUMBER() OVER (PARTITION BY sprite_id ORDER BY res, t DESC) AS rn
    FROM calc
),
kept AS (
    SELECT * FROM ranked WHERE rn = 1
),
probs AS (
    SELECT kept.*,
           (1 / wspan) / SUM(1 / wspan) OVER () AS prob_model
    FROM kept
)
SELECT
    sprite_id,
    display_name,
    ROUND(t, 5)                     AS t,
    ROUND(t * 100, 2)               AS t_pct,
    weight_min,
    weight_max,
    height_min,
    height_max,
    ROUND(pred_body_weight, 3)      AS predicted_body_weight,
    ROUND(pred_body_height, 1)      AS predicted_body_height,
    ROUND(res, 3)                   AS residual_cm,
    ROUND(tolerance, 3)             AS tolerance_cm,
    (res <= tolerance)              AS size_ok,
    CASE WHEN t >= 0.98 THEN 'big'
         WHEN t <= 0.02 THEN 'small' END AS medal,
    ROUND(prob_model, 4)            AS prob_model
FROM probs
ORDER BY residual_cm, t DESC, sprite_id
