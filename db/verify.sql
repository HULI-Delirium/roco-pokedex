-- ============================================================
-- 自检 SQL（可重复执行；空库/满库都能跑）
-- 用法：mysql -u roco roco_test -t < db/verify.sql
-- 读法：第 2 节 violations、第 3 节 orphans 必须全为 0
-- 中文只在注释里，输出别名保持 ASCII（对齐好看、便于贴进文档）
-- ============================================================
SET NAMES utf8mb4;

SELECT '1. row counts' AS section;

SELECT 'type'        AS tbl, COUNT(*) AS rows_cnt FROM type
UNION ALL SELECT 'family',      COUNT(*) FROM family
UNION ALL SELECT 'sprite',      COUNT(*) FROM sprite
UNION ALL SELECT 'move',        COUNT(*) FROM move
UNION ALL SELECT 'evolution',   COUNT(*) FROM evolution
UNION ALL SELECT 'sprite_move', COUNT(*) FROM sprite_move
UNION ALL SELECT 'egg_sample',  COUNT(*) FROM egg_sample;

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
SELECT 'A4 generated col != formula', COUNT(*)
FROM egg_sample
WHERE weight_bin <> FLOOR(weight / 0.25) * 0.25
   OR size_bin   <> FLOOR(size   / 0.5 ) * 0.5
UNION ALL
SELECT 'A5 learn_method/level mismatch', COUNT(*)
FROM sprite_move
WHERE (learn_method = 'level' AND learn_level IS NULL)
   OR (learn_method IN ('stone','pool') AND learn_level IS NOT NULL)
UNION ALL
SELECT 'A6 type rows != 20', ABS(COUNT(*) - 20)
FROM type;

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
SELECT 'FK egg_sample.hatched_sprite_id', COUNT(*)
FROM egg_sample e LEFT JOIN sprite s ON s.id = e.hatched_sprite_id WHERE s.id IS NULL;

SELECT '4. seed' AS section;

SELECT COUNT(*) AS type_rows,
       COUNT(DISTINCT sort_order) AS distinct_sort,
       SUM(is_filterable) AS filterable_rows
FROM type;

-- 5. 中文抽样（导入后才有结果；空库返回 0 行属正常）
SELECT id, display_name, attr1_id, attr2_id
FROM sprite
WHERE display_name LIKE '%治愈兔%'
ORDER BY id
LIMIT 3;
