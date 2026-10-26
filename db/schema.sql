-- ============================================================
-- 洛克王国：世界 · 精灵数据平台 —— 建表唯一真源
-- 依据：docs/02-data-dictionary.md（P3 数据字典）、docs/03-ER.md
-- 目标：MySQL 8.0.16+（本机 8.4.9）；InnoDB；utf8mb4_0900_ai_ci
-- 特性：可重复执行（DROP 前置）；CHECK、生成列、视图、索引
-- 约定：表名单数；id 直接使用源 id；金额/重量一律 DECIMAL，禁用 FLOAT
-- 行数（导入后）：sprite 1065 / family 508 / evolution 470 / type 20
--                 move 530 / sprite_move 20112 / egg_sample 300–500
-- ============================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP VIEW  IF EXISTS v_egg_stats;
DROP VIEW  IF EXISTS v_medal_threshold;
DROP TABLE IF EXISTS egg_sample;
DROP TABLE IF EXISTS sprite_move;
DROP TABLE IF EXISTS evolution;
DROP TABLE IF EXISTS move;
DROP TABLE IF EXISTS sprite;
DROP TABLE IF EXISTS family;
DROP TABLE IF EXISTS type;

SET FOREIGN_KEY_CHECKS = 1;

-- ------------------------------------------------------------
-- 1. type 属性（20 行 = types.json 19 条 + 补充的 20/未知）
-- ------------------------------------------------------------
CREATE TABLE type (
  id            TINYINT UNSIGNED NOT NULL COMMENT '属性 id，取 types.json 编号（1–19）；20 为补充的“未知”',
  name          VARCHAR(16)      NOT NULL COMMENT '中文名（types.json → localized.zh）',
  name_en       VARCHAR(16)      NOT NULL COMMENT '英文名（types.json → name）',
  sort_order    TINYINT UNSIGNED NOT NULL COMMENT '展示顺序，唯一；来自 db/seed/type_order.sql（D-007）',
  is_filterable TINYINT(1)       NOT NULL DEFAULT 1 COMMENT '1=出现在属性筛选；19 首领 / 20 未知为 0',
  PRIMARY KEY (id),
  UNIQUE KEY uk_type_sort (sort_order),
  CONSTRAINT chk_type_filterable CHECK (is_filterable IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='属性字典：19 种元素属性 + 1 个“未知”占位（保外键完整）';

-- ------------------------------------------------------------
-- 2. family 家族（508 行，由 pets.evolution_tree 并查集推导）
-- ------------------------------------------------------------
CREATE TABLE family (
  id   INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '家族 id（自增；根精灵用 MIN(sprite.id) 推导，不额外存列，避免循环外键）',
  name VARCHAR(32)  NOT NULL COMMENT '家族名：家族内最小 sprite.id 的 display_name + “家族”',
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='家族：同一进化树连通分量，508 个（297 个单成员，最大 19）';

-- ------------------------------------------------------------
-- 3. sprite 精灵（1065 行；地域形态 / 首领形态都是独立行）
-- ------------------------------------------------------------
CREATE TABLE sprite (
  id              INT UNSIGNED     NOT NULL COMMENT '精灵 id，直接取源 id（3001/10000/13000167），不自增',
  name            VARCHAR(32)      NOT NULL COMMENT '英文 slug（pets.name），不唯一',
  base_name       VARCHAR(32)      NOT NULL COMMENT '中文基础名（pets.localized.zh.name）',
  form_name       VARCHAR(32)      NULL     COMMENT '形态名（PETBASE.form 原样）；普通形态 NULL；“首领形态”保留字面值',
  display_name    VARCHAR(64)      NOT NULL COMMENT '显示名：基础名（形态）；首领形态不拼后缀（D-015）',
  family_id       INT UNSIGNED     NOT NULL COMMENT '所属家族（family.id）',
  attr1_id        TINYINT UNSIGNED NOT NULL COMMENT '第一属性（types.json 编号），禁止用 PETBASE.unit_type',
  attr2_id        TINYINT UNSIGNED NULL     COMMENT '第二属性，可空（432/1065 非空）',
  hp              SMALLINT UNSIGNED NOT NULL COMMENT '种族值：生命（pets.base_hp）',
  phy_atk         SMALLINT UNSIGNED NOT NULL COMMENT '种族值：物攻（base_phy_atk）',
  phy_def         SMALLINT UNSIGNED NOT NULL COMMENT '种族值：物防（base_phy_def）',
  mag_atk         SMALLINT UNSIGNED NOT NULL COMMENT '种族值：魔攻（base_mag_atk）',
  mag_def         SMALLINT UNSIGNED NOT NULL COMMENT '种族值：魔防（base_mag_def）',
  spd             SMALLINT UNSIGNED NOT NULL COMMENT '种族值：速度（base_spd）',
  body_weight_min DECIMAL(7,3)     NOT NULL COMMENT '成体体重下限 kg（PETBASE.weight_low ÷1000）',
  body_weight_max DECIMAL(7,3)     NOT NULL COMMENT '成体体重上限 kg（PETBASE.weight_high ÷1000）',
  body_height_min DECIMAL(6,1)     NOT NULL COMMENT '成体身高下限 cm（PETBASE.height_low）',
  body_height_max DECIMAL(6,1)     NOT NULL COMMENT '成体身高上限 cm（PETBASE.height_high）',
  handbook_no     SMALLINT UNSIGNED NULL    COMMENT '图鉴编号（PETBASE.pictorial_book_id），可空且非唯一',
  is_leader_form  TINYINT(1)       NOT NULL DEFAULT 0 COMMENT '是否首领形态（pets.is_leader_form）',
  implemented     TINYINT(1)       NOT NULL DEFAULT 1 COMMENT '是否已实装（pets.implemented）；0 共 452 条',
  PRIMARY KEY (id),
  KEY idx_sprite_family    (family_id),
  KEY idx_sprite_attr1     (attr1_id),
  KEY idx_sprite_attr2     (attr2_id),
  KEY idx_sprite_display   (display_name),
  KEY idx_sprite_handbook  (handbook_no),
  CONSTRAINT fk_sprite_family FOREIGN KEY (family_id) REFERENCES family (id),
  CONSTRAINT fk_sprite_attr1  FOREIGN KEY (attr1_id)  REFERENCES type (id),
  CONSTRAINT fk_sprite_attr2  FOREIGN KEY (attr2_id)  REFERENCES type (id),
  CONSTRAINT chk_sprite_attr   CHECK (attr1_id <> attr2_id),
  CONSTRAINT chk_sprite_weight CHECK (body_weight_min <= body_weight_max),
  CONSTRAINT chk_sprite_height CHECK (body_height_min <= body_height_max),
  CONSTRAINT chk_sprite_leader CHECK (is_leader_form IN (0, 1)),
  CONSTRAINT chk_sprite_impl   CHECK (implemented IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='精灵：地域/首领形态为独立行；成体区间服务奖牌阈值（不是蛋重）';

-- ------------------------------------------------------------
-- 4. move 技能（530 行；来自 pets 内嵌技能对象）
-- ------------------------------------------------------------
CREATE TABLE move (
  id          INT UNSIGNED     NOT NULL COMMENT '技能 id（pets.move_pool/move_stones 内嵌对象的 id）',
  name        VARCHAR(32)      NOT NULL COMMENT '技能中文名',
  type_id     TINYINT UNSIGNED NOT NULL COMMENT '技能属性（move_type.id，与 type.id 同空间）',
  category    ENUM('physical','magic','status','defense') NOT NULL COMMENT '分类：物攻/魔攻/变化/防御',
  cost        TINYINT UNSIGNED NOT NULL COMMENT '耗能（energy_cost）',
  power       SMALLINT UNSIGNED NULL     COMMENT '威力；变化/防御类为 NULL（211 条）',
  effect_desc VARCHAR(255)     NOT NULL COMMENT '效果描述（localized.zh.description）',
  PRIMARY KEY (id),
  KEY idx_move_name (name),
  KEY idx_move_type (type_id),
  CONSTRAINT fk_move_type FOREIGN KEY (type_id) REFERENCES type (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='技能：530 个可学习技能；SKILL_CONF 只作交叉校验，不入库';

-- ------------------------------------------------------------
-- 5. evolution 进化关系（470 行，自引用邻接表）
-- ------------------------------------------------------------
CREATE TABLE evolution (
  from_sprite_id  INT UNSIGNED NOT NULL COMMENT '进化前（pets.evolves_from_id）',
  to_sprite_id    INT UNSIGNED NOT NULL COMMENT '进化后',
  evolve_condition VARCHAR(255) NULL    COMMENT '条件文本（evolution_conditions 用“；”连接）；127 条为空',
  PRIMARY KEY (from_sprite_id, to_sprite_id),
  KEY idx_evo_to (to_sprite_id),
  CONSTRAINT fk_evo_from FOREIGN KEY (from_sprite_id) REFERENCES sprite (id),
  CONSTRAINT fk_evo_to   FOREIGN KEY (to_sprite_id)   REFERENCES sprite (id),
  CONSTRAINT chk_evo_self CHECK (from_sprite_id <> to_sprite_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='进化关系：边取 evolves_from_id，不要用 stages 相邻层做笛卡尔积';

-- ------------------------------------------------------------
-- 6. sprite_move 学习面（20112 行 = 8211 level + 9035 stone + 2866 pool）
-- ------------------------------------------------------------
CREATE TABLE sprite_move (
  sprite_id    INT UNSIGNED     NOT NULL COMMENT '精灵（sprite.id）',
  move_id      INT UNSIGNED     NOT NULL COMMENT '技能（move.id）',
  learn_method ENUM('level','stone','pool') NOT NULL COMMENT 'level=升级；stone=技能石；pool=有技能池但源数据无等级',
  learn_level  SMALLINT UNSIGNED NULL     COMMENT '升级学习等级；stone/pool 为 NULL',
  PRIMARY KEY (sprite_id, move_id, learn_method),
  KEY idx_sm_sprite_method (sprite_id, learn_method),
  KEY idx_sm_move_method   (move_id, learn_method),
  CONSTRAINT fk_sm_sprite FOREIGN KEY (sprite_id) REFERENCES sprite (id),
  CONSTRAINT fk_sm_move   FOREIGN KEY (move_id)   REFERENCES move (id),
  CONSTRAINT chk_sm_level CHECK (
    (learn_method = 'level' AND learn_level IS NOT NULL)
    OR (learn_method IN ('stone','pool') AND learn_level IS NULL)
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='技能学习面：多对多中间表；三种学习口径';

-- ------------------------------------------------------------
-- 7. egg_sample 蛋样本（自建，首批 300–500 行）
-- ------------------------------------------------------------
CREATE TABLE egg_sample (
  id               BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '样本 id',
  weight           DECIMAL(6,3)    NOT NULL COMMENT '蛋重 kg（页面录入；官方区间 0.001–280）',
  size             DECIMAL(5,1)    NOT NULL COMMENT '蛋尺寸 cm（官方区间 1–110）',
  hatched_sprite_id INT UNSIGNED   NOT NULL COMMENT '孵出的精灵（sprite.id），候选映射只认这一列',
  recorded_at      DATE            NOT NULL COMMENT '记录日期',
  source           ENUM('manual','upload') NOT NULL DEFAULT 'manual' COMMENT '来源：手工录入 / 玩家上传',
  weight_bin       DECIMAL(6,3) GENERATED ALWAYS AS (FLOOR(weight / 0.25) * 0.25) STORED
                   COMMENT '重量分箱（0.25 kg 步长，STORED 生成列）',
  size_bin         DECIMAL(5,1) GENERATED ALWAYS AS (FLOOR(size / 0.5) * 0.5) STORED
                   COMMENT '尺寸分箱（0.5 cm 步长，STORED 生成列）',
  PRIMARY KEY (id),
  KEY idx_egg_bin    (weight_bin, size_bin),
  KEY idx_egg_sprite (hatched_sprite_id),
  CONSTRAINT fk_egg_sprite FOREIGN KEY (hatched_sprite_id) REFERENCES sprite (id),
  CONSTRAINT chk_egg_weight CHECK (weight > 0),
  CONSTRAINT chk_egg_size   CHECK (size > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='蛋样本：自建数据；分箱列由生成列自动算，程序不重算';

-- ------------------------------------------------------------
-- 8. 视图
-- ------------------------------------------------------------
-- 8.1 奖牌阈值：本族成体体重区间的前/后 2%（区间来自 PETBASE，不是蛋重）
CREATE VIEW v_medal_threshold AS
SELECT
  s.id                                            AS sprite_id,
  s.display_name                                  AS display_name,
  s.body_weight_min                               AS body_weight_min,
  s.body_weight_max                               AS body_weight_max,
  ROUND(s.body_weight_max
        - 0.02 * (s.body_weight_max - s.body_weight_min), 3) AS big_min,
  ROUND(s.body_weight_min
        + 0.02 * (s.body_weight_max - s.body_weight_min), 3) AS small_max
FROM sprite s
WHERE s.body_weight_max > s.body_weight_min;

-- 8.2 蛋分箱统计：按 (weight_bin, size_bin, 精灵) 计数与占比
CREATE VIEW v_egg_stats AS
SELECT
  t.weight_bin,
  t.size_bin,
  t.hatched_sprite_id,
  t.cnt,
  ROUND(t.cnt / s.total, 3) AS ratio
FROM (
  SELECT weight_bin, size_bin, hatched_sprite_id, COUNT(*) AS cnt
  FROM egg_sample
  GROUP BY weight_bin, size_bin, hatched_sprite_id
) t
JOIN (
  SELECT weight_bin, size_bin, COUNT(*) AS total
  FROM egg_sample
  GROUP BY weight_bin, size_bin
) s
  ON s.weight_bin = t.weight_bin
 AND s.size_bin  = t.size_bin;
