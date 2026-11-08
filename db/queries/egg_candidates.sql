-- ============================================================
-- 随机蛋候选（D-026）：双区间命中 + 距中点排序，不做概率
-- 参数：:w 蛋重 kg，:h 蛋尺寸 cm，:lim 返回上限
--
-- 模型（工程方案 v1.4 §4.5）：
--   随机蛋（无父母信息）：蛋重/蛋尺寸是在物种区间内随机生成的
--   候选   = 蛋重 ∈ [weight_min, weight_max] 且 蛋尺寸 ∈ [height_min, height_max]
--   排序   = 区间面积（wspan×hspan）越小越靠前：区间越窄，候选越“具体”；
--            面积相同再比两维到区间中点的归一化距离
--            （2026-11-08 回测：面积序 top-1 10/18、top-3 13/18，优于中点序 8/11）
--   不输出概率；“最可能”只是排序第一，不是统计学概率
--   成体体重/身高只给物种区间，不能由蛋推断个体大小/奖牌
-- ============================================================
WITH hit AS (
    SELECT
        r.sprite_id,
        s.display_name,
        s.attr1_id,
        s.attr2_id,
        s.body_weight_min,
        s.body_weight_max,
        s.body_height_min,
        s.body_height_max,
        r.weight_min,
        r.weight_max,
        r.height_min,
        r.height_max,
        CASE WHEN s.body_weight_min > 0 AND s.body_weight_max > 0
                  AND ABS(r.weight_min / s.body_weight_min - 0.35) <= 0.0035
                  AND ABS(r.weight_max / s.body_weight_max - 0.40) <= 0.004
             THEN 'ok' ELSE 'suspect' END                     AS quality,
        (r.weight_max - r.weight_min) * (r.height_max - r.height_min) AS egg_area,
        ABS(:w - (r.weight_min + r.weight_max) / 2)
            / ((r.weight_max - r.weight_min) / 2)
      + ABS(:h - (r.height_min + r.height_max) / 2)
            / ((r.height_max - r.height_min) / 2)          AS mid_dist,
        ROW_NUMBER() OVER (
            PARTITION BY r.sprite_id
            ORDER BY
                (r.weight_max - r.weight_min) * (r.height_max - r.height_min),
                ABS(:w - (r.weight_min + r.weight_max) / 2)
                    / ((r.weight_max - r.weight_min) / 2)
              + ABS(:h - (r.height_min + r.height_max) / 2)
                    / ((r.height_max - r.height_min) / 2)
        ) AS rn
    FROM sprite_egg_range r
    JOIN sprite s ON s.id = r.sprite_id
    WHERE s.implemented = 1                       -- D-020：未实装不进产品
      AND s.random_egg_ok = 1                       -- D-027：特化形态不进随机蛋候选
      AND (r.weight_max - r.weight_min) > 0
      AND (r.height_max - r.height_min) > 0
      AND :w BETWEEN r.weight_min AND r.weight_max
      AND :h BETWEEN r.height_min AND r.height_max
)
SELECT
    hit.sprite_id,
    hit.display_name,
    hit.attr1_id,
    hit.attr2_id,
    t1.name AS attr1_name,
    t2.name AS attr2_name,
    hit.weight_min,
    hit.weight_max,
    hit.height_min,
    hit.height_max,
    hit.body_weight_min,
    hit.body_weight_max,
    hit.body_height_min,
    hit.body_height_max,
    hit.quality,
    hit.egg_area,
    ROUND(hit.mid_dist, 4)      AS mid_dist
FROM hit
LEFT JOIN type t1 ON t1.id = hit.attr1_id
LEFT JOIN type t2 ON t2.id = hit.attr2_id
WHERE hit.rn = 1
ORDER BY hit.egg_area, hit.mid_dist, hit.sprite_id
LIMIT :lim
