-- ============================================================
-- 属性固定顺序（D-007 唯一真源）
-- 顺序前 5 位按需求文档“水、火、草、地、萌”，其余按 types.json 原序；
-- 19 首领（图鉴分类）、20 未知（占位）排在最后且不参与筛选。
-- 执行前提：db/schema.sql 刚建完表（type 为空）。
-- 幂等：数据不变时重复执行无副作用；若要改顺序，见文末说明。
-- ============================================================
SET NAMES utf8mb4;

INSERT INTO type (id, name, name_en, sort_order, is_filterable) VALUES
  (4,  '水',   'Water',      1,  1),
  (3,  '火',   'Fire',       2,  1),
  (2,  '草',   'Grass',      3,  1),
  (6,  '地',   'Ground',     4,  1),
  (14, '萌',   'Cute',       5,  1),
  (1,  '普通', 'Normal',     6,  1),
  (5,  '光',   'Light',      7,  1),
  (7,  '冰',   'Ice',        8,  1),
  (8,  '龙',   'Dragon',     9,  1),
  (9,  '电',   'Electric',  10,  1),
  (10, '毒',   'Poison',    11,  1),
  (11, '虫',   'Bug',       12,  1),
  (12, '武',   'Fighting',  13,  1),
  (13, '翼',   'Flying',    14,  1),
  (15, '幽',   'Ghost',     15,  1),
  (16, '恶',   'Dark',      16,  1),
  (17, '机械', 'Mechanical',17,  1),
  (18, '幻',   'Illusion',  18,  1),
  (19, '首领', 'Leader',    98,  0),
  (20, '未知', 'Unknown',   99,  0)
AS new
ON DUPLICATE KEY UPDATE
  name          = new.name,
  name_en       = new.name_en,
  sort_order    = new.sort_order,
  is_filterable = new.is_filterable;

-- 校验：应为 20 行、20 个不同 sort_order、18 行可筛选
SELECT COUNT(*) AS rows_cnt,
       COUNT(DISTINCT sort_order) AS sort_cnt,
       SUM(is_filterable) AS filterable_cnt
FROM type;

-- 说明：若将来要改动顺序（例如把“地”提到第 3），直接改本文件后重跑可能触发
-- uk_type_sort 的唯一冲突（逐行更新期间会短暂撞号）。做法：先
--   UPDATE type SET sort_order = sort_order + 100;
-- 再执行本文件即可（两步都在事务里）。
