-- ============================================================
-- 自检 SQL（v1.3，可重复执行；空库/满库都能跑）
-- 用法：mysql -u roco roco_test -t -e "source <本文件>"
-- 读法：第 2 节 violations、第 3 节 orphans 必须全为 0
-- 中文只在注释里，输出别名保持 ASCII（对齐好看、便于贴进文档）
-- ============================================================
SET NAMES utf8mb4;

SELECT '1. row counts' AS section;

SELECT 'type'           AS tbl, COUNT(*) AS rows_cnt FROM type
UNION ALL SELECT 'family',           COUNT(*) FROM family
UNION ALL SELECT 'sprite',           COUNT(*) FROM sprite
UNION ALL SELECT 'move',             COUNT(*) FROM move
UNION ALL SELECT 'evolution',        COUNT(*) FROM evolution
UNION ALL SELECT 'sprite_move',      COUNT(*) FROM sprite_move
UNION ALL SELECT 'sprite_egg_range', COUNT(*) FROM sprite_egg_range
UNION ALL SELECT 'egg_case',         COUNT(*) FROM egg_case;

SELECT '2. checks (violations must be 0)' AS section;

SELECT 'A1 attr1_id = attr2_id' AS chk, COUNT(*) AS violations
FROM sprite WHERE attr2_id IS NOT NULL AND attr1_id = attr2_id
UNION ALL
SELECT 'A2 weight/height min > max', COUNT(*)
FROM sprite WHERE body_weight_min > body_weight_max OR body_height_min > body_height_max
UNION ALL
SELECT 'A3 medal interval invalid', COUNT(*)
FROM v_medal_threshold
WHERE NOT (small_max < big_min
           AND small_max >= body_weight_min
           AND big_min   <= body_weight_max)
UNION ALL
SELECT 'A4 stat_total != 6 stats', COUNT(*)
FROM sprite WHERE stat_total <> hp + phy_atk + phy_def + mag_atk + mag_def + spd
UNION ALL
SELECT 'A5 learn_method/level mismatch', COUNT(*)
FROM sprite_move
WHERE (learn_method = 'level' AND learn_level IS NULL)
   OR (learn_method IN ('stone','pool') AND learn_level IS NOT NULL)
UNION ALL
SELECT 'A6 type rows != 20', ABS(COUNT(*) - 20)
FROM type
UNION ALL
SELECT 'A9 evolution has material cost', COUNT(*)
FROM evolution WHERE evolve_condition LIKE '%消耗%' OR evolve_condition LIKE '%需准备%材料%'
UNION ALL
SELECT 'A7 egg range min > max', COUNT(*)
FROM sprite_egg_range WHERE weight_min > weight_max OR height_min > height_max
UNION ALL
SELECT 'A8 egg medal interval invalid', COUNT(*)
FROM v_egg_medal
WHERE NOT (small_max_kg < big_min_kg
           AND small_max_kg >= weight_min
           AND big_min_kg   <= weight_max);

SELECT '3. foreign key orphans (must be 0)' AS section;

SELECT 'FK sprite.family_id' AS chk, COUNT(*) AS orphans
FROM sprite s LEFT JOIN family f ON f.id = s.family_id WHERE f.id IS NULL
UNION ALL
SELECT 'FK sprite.attr1_id', COUNT(*)
FROM sprite s LEFT JOIN type t ON t.id = s.attr1_id WHERE t.id IS NULL
UNION ALL
SELECT 'FK sprite.attr2_id', COUNT(*)
FROM sprite s LEFT JOIN type t ON t.id = s.attr2_id
WHERE s.attr2_id IS NOT NULL AND t.id IS NULL
UNION ALL
SELECT 'FK evolution.from/to', COUNT(*)
FROM evolution e
LEFT JOIN sprite a ON a.id = e.from_sprite_id
LEFT JOIN sprite b ON b.id = e.to_sprite_id
WHERE a.id IS NULL OR b.id IS NULL
UNION ALL
SELECT 'FK sprite_move.sprite/move', COUNT(*)
FROM sprite_move sm
LEFT JOIN sprite s ON s.id = sm.sprite_id
LEFT JOIN move   m ON m.id = sm.move_id
WHERE s.id IS NULL OR m.id IS NULL
UNION ALL
SELECT 'FK sprite_egg_range.sprite_id', COUNT(*)
FROM sprite_egg_range r LEFT JOIN sprite s ON s.id = r.sprite_id WHERE s.id IS NULL
UNION ALL
SELECT 'FK egg_case.hatched_sprite_id', COUNT(*)
FROM egg_case c LEFT JOIN sprite s ON s.id = c.hatched_sprite_id WHERE s.id IS NULL;

SELECT '4. seed' AS section;

SELECT COUNT(*) AS type_rows,
       COUNT(DISTINCT sort_order) AS distinct_sort,
       SUM(is_filterable) AS filterable_rows
FROM type;

-- 5. 中文抽样（导入后才有结果；空库返回 0 行属正常）
SELECT id, display_name, attr1_id, attr2_id, stat_total
FROM sprite
WHERE display_name LIKE '%治愈兔%'
ORDER BY id
LIMIT 3;

-- 统计视图与基础关系对账
SELECT 'valid stats' AS test, ABS(CAST((SELECT COUNT(*) FROM v_sprite_stat_valid) AS SIGNED)
 - (SELECT COUNT(*) FROM sprite WHERE implemented=1 AND stat_total>0)) AS violations
UNION ALL
SELECT 'type members', COUNT(*) FROM (
  SELECT sprite_id, type_id FROM v_sprite_type_member GROUP BY sprite_id, type_id HAVING COUNT(*)<>1
) AS duplicates;

SELECT 'matrix incomplete' AS test, COUNT(*) AS violations FROM (
  SELECT r.id FROM type_rule_set r LEFT JOIN type_matchup m ON m.rule_set_id=r.id
  GROUP BY r.id HAVING COUNT(m.attack_type_id)<>324
) AS broken
UNION ALL
SELECT 'invalid element', COUNT(*) FROM type_matchup m
LEFT JOIN type a ON m.attack_type_id=a.id LEFT JOIN type d ON m.defense_type_id=d.id
WHERE COALESCE(a.is_filterable,0)<>1 OR COALESCE(d.is_filterable,0)<>1;
