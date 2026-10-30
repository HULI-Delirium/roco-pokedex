-- ============================================================
-- 属性分层筛选（P8 核心 SQL）
-- 参数（全部命名参数，SQLAlchemy / PyMySQL 均可绑定）：
--   :sel1 / :sel2  属性 id；:sel2 为 NULL 表示"只选一个"（D-008 特例）
--   :kw_like       LIKE 模式（由调用方拼接通配符；NULL 表示不按关键字过滤）
--   :kw_raw        图鉴编号精确匹配（如 '2'）或 NULL
--   :impl          1/0 只看已实装/未实装；NULL 表示不过滤
-- 排序：tier, grp（命中属性在点选序列中的下标）, 组内（另一属性 sort_order）, sprite.id
-- 说明：不做 UNION ALL 拼五段，见 docs/04-normalization.md / 汇报里"为什么不用 UNION ALL"
-- ============================================================
WITH p AS (
    SELECT :sel1 AS s1, :sel2 AS s2
),
scored AS (
    SELECT
        sp.id,
        sp.display_name,
        sp.name,
        sp.attr1_id,
        sp.attr2_id,
        sp.implemented,
        sp.stat_total,
        p.s1,
        p.s2,
        (p.s2 IS NULL) AS is_single,
        IFNULL(sp.attr1_id IN (p.s1, p.s2), 0)
          + IFNULL(sp.attr2_id IN (p.s1, p.s2), 0) AS hit,
        ts1.sort_order AS s1_order,
        -- "另一属性"：命中一个时剩下的那个；命中两个/纯属性/未选属性时为 NULL
        CASE
            WHEN p.s2 IS NULL THEN
                CASE WHEN sp.attr2_id IS NULL THEN NULL
                     WHEN sp.attr1_id = p.s1 THEN sp.attr2_id
                     ELSE sp.attr1_id END
            WHEN IFNULL(sp.attr1_id IN (p.s1, p.s2), 0)
               + IFNULL(sp.attr2_id IN (p.s1, p.s2), 0) = 2 THEN NULL
            WHEN IFNULL(sp.attr1_id IN (p.s1, p.s2), 0) = 1 THEN sp.attr2_id
            ELSE sp.attr1_id
        END AS other_id
    FROM sprite sp
    CROSS JOIN p
    LEFT JOIN type ts1 ON ts1.id = p.s1
    WHERE (p.s1 IS NULL
           OR IFNULL(sp.attr1_id IN (p.s1, p.s2), 0)
            + IFNULL(sp.attr2_id IN (p.s1, p.s2), 0) >= 1)
      AND (:kw_like IS NULL
           OR sp.display_name LIKE :kw_like
           OR sp.name LIKE :kw_like
           OR CAST(sp.handbook_no AS CHAR) = :kw_raw)
      AND (:impl IS NULL OR sp.implemented = :impl)
),
ranked AS (
    SELECT
        scored.*,
        ot.sort_order AS other_order,
        CASE
            WHEN scored.s1 IS NULL THEN 0
            WHEN scored.is_single THEN
                CASE WHEN scored.other_id IS NULL THEN 2
                     WHEN ot.sort_order > scored.s1_order THEN 1
                     ELSE 3 END
            WHEN scored.hit = 2 THEN 1
            WHEN scored.attr2_id IS NULL THEN 2
            ELSE 3
        END AS tier,
        CASE
            WHEN scored.s1 IS NULL THEN 0
            WHEN scored.is_single OR scored.hit = 2 THEN 1
            WHEN scored.attr1_id = scored.s1 OR scored.attr2_id = scored.s1 THEN 1
            ELSE 2
        END AS grp
    FROM scored
    LEFT JOIN type ot ON ot.id = scored.other_id
)
SELECT
    r.id,
    r.name,
    r.display_name,
    r.attr1_id,
    t1.name  AS attr1_name,
    r.attr2_id,
    t2.name  AS attr2_name,
    r.stat_total,
    r.implemented,
    r.tier,
    r.grp
FROM ranked r
JOIN type t1 ON t1.id = r.attr1_id
LEFT JOIN type t2 ON t2.id = r.attr2_id
ORDER BY r.tier, r.grp, IFNULL(r.other_order, 0), r.id
