-- ============================================================
-- 洛克王国：世界 · 精灵数据平台 —— 建表唯一真源
-- 依据：docs/02-data-dictionary.md（P3 数据字典）、docs/03-ER.md
-- 目标：MySQL 8.0.16+（本机 8.4.9）；InnoDB；utf8mb4_0900_ai_ci
-- 特性：可重复执行（DROP 前置）；CHECK、生成列、视图、索引
-- 约定：表名单数；id 直接使用源 id；金额/重量一律 DECIMAL，禁用 FLOAT
-- 行数（导入后）：sprite 1065 / family 508 / evolution 470 / type 20
--                 move 530 / sprite_move 20112 / sprite_egg_range ~180 / egg_case 3
-- v1.3：蛋模型改为单潜变量反解（工程方案 C11）；新增 sprite_egg_range / egg_case /
--       stat_total 生成列 / v_egg_medal / v_skill_breadth；删除 egg_sample / v_egg_stats
-- ============================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP VIEW IF EXISTS v_sprite_type_member;
DROP VIEW IF EXISTS v_sprite_stat_valid;
DROP VIEW  IF EXISTS v_skill_breadth;
DROP VIEW  IF EXISTS v_egg_range_qc;
DROP VIEW  IF EXISTS v_egg_medal;
DROP VIEW  IF EXISTS v_medal_threshold;
DROP VIEW  IF EXISTS v_egg_stats;   -- v1.2 遗留，v1.3 起由 v_egg_medal 取代
DROP TABLE IF EXISTS type_matchup;
DROP TABLE IF EXISTS type_rule_set;
DROP TABLE IF EXISTS egg_case;
DROP TABLE IF EXISTS sprite_egg_range;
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
  name            VARCHAR(64)      NOT NULL COMMENT '英文 slug（pets.name），最长 33 字，不唯一',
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
  stat_total      SMALLINT UNSIGNED GENERATED ALWAYS AS
                  (hp + phy_atk + phy_def + mag_atk + mag_def + spd) STORED
                  COMMENT '种族值总和（STORED 生成列，可排序/筛选；v1.3 新增）',
  body_weight_min DECIMAL(7,3)     NOT NULL COMMENT '成体体重下限 kg（PETBASE.weight_low ÷1000）',
  body_weight_max DECIMAL(7,3)     NOT NULL COMMENT '成体体重上限 kg（PETBASE.weight_high ÷1000）',
  body_height_min DECIMAL(6,1)     NOT NULL COMMENT '成体身高下限 cm（PETBASE.height_low）',
  body_height_max DECIMAL(6,1)     NOT NULL COMMENT '成体身高上限 cm（PETBASE.height_high）',
  handbook_no     SMALLINT UNSIGNED NULL    COMMENT '图鉴编号（PETBASE.pictorial_book_id），可空且非唯一',
  is_leader_form  TINYINT(1)       NOT NULL DEFAULT 0 COMMENT '是否首领形态（pets.is_leader_form）',
  implemented     TINYINT(1)       NOT NULL DEFAULT 1 COMMENT '是否已实装（pets.implemented）；0 共 452 条',
  random_egg_ok   TINYINT(1)       NOT NULL DEFAULT 1 COMMENT '能否从随机蛋孵化（D-027）；0=特化形态，不进蛋候选',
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
  CONSTRAINT chk_sprite_impl   CHECK (implemented IN (0, 1)),
  CONSTRAINT chk_sprite_egg_ok CHECK (random_egg_ok IN (0, 1))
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
  cost        SMALLINT UNSIGNED NOT NULL COMMENT '耗能（energy_cost，实测 0–1000；4 条 GM 技能 >255）',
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
-- 7. sprite_egg_range 蛋区间（v1.3：1 精灵 : N 区间；来自 breeding.variants[]）
-- ------------------------------------------------------------
CREATE TABLE sprite_egg_range (
  id            BIGINT UNSIGNED  NOT NULL AUTO_INCREMENT COMMENT '区间 id',
  sprite_id     INT UNSIGNED     NOT NULL COMMENT '归属精灵（sprite.id），规则见工程方案 §4.6',
  variant_id    INT UNSIGNED     NOT NULL COMMENT '源 variants[].id，唯一',
  weight_min    DECIMAL(7,3)     NOT NULL COMMENT '蛋重下限 kg（weight_low ÷1000）',
  weight_max    DECIMAL(7,3)     NOT NULL COMMENT '蛋重上限 kg（weight_high ÷1000）',
  height_min    DECIMAL(6,1)     NOT NULL COMMENT '蛋尺寸下限 cm（height_low）',
  height_max    DECIMAL(6,1)     NOT NULL COMMENT '蛋尺寸上限 cm（height_high）',
  hatch_seconds INT UNSIGNED     NULL     COMMENT '孵化秒数（hatch_data），可空',
  PRIMARY KEY (id),
  UNIQUE KEY uk_ser_variant (variant_id),
  KEY idx_ser_sprite (sprite_id),
  KEY idx_ser_weight (weight_min, weight_max),
  CONSTRAINT fk_ser_sprite FOREIGN KEY (sprite_id) REFERENCES sprite (id),
  CONSTRAINT chk_ser_weight CHECK (weight_min > 0 AND weight_max >= weight_min),
  CONSTRAINT chk_ser_height CHECK (height_min > 0 AND height_max >= height_min)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='蛋区间：一精灵多区间；蛋反解的唯一数据源（不是 PET_EGG_CONF）';

-- ------------------------------------------------------------
-- 8. egg_case 蛋回归用例（3 条 2026-10-27 实蛋，不是训练集）
-- ------------------------------------------------------------
CREATE TABLE egg_case (
  id                BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '用例 id',
  weight_kg         DECIMAL(7,3)    NOT NULL COMMENT '实测蛋重 kg（如 19.618）',
  size_cm           DECIMAL(6,1)    NOT NULL COMMENT '实测蛋尺寸 cm（如 33.0）',
  hatched_sprite_id INT UNSIGNED    NOT NULL COMMENT '实际孵出的精灵',
  expected_medal    ENUM('big','small','none') NOT NULL COMMENT '期望奖牌',
  note              VARCHAR(64)     NULL     COMMENT '备注（实测日期/截图编号）',
  recorded_at       DATE            NOT NULL COMMENT '记录日期',
  PRIMARY KEY (id),
  KEY idx_case_sprite (hatched_sprite_id),
  CONSTRAINT fk_case_sprite FOREIGN KEY (hatched_sprite_id) REFERENCES sprite (id),
  CONSTRAINT chk_case_weight CHECK (weight_kg > 0),
  CONSTRAINT chk_case_size   CHECK (size_cm > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='蛋反解回归用例：3 条实测，锁死 t/成体重/奖牌；不参与预测';

-- ------------------------------------------------------------
-- 9. 视图
-- ------------------------------------------------------------
-- 9.1 奖牌阈值（成体口径）：详情页展示"本族成体体重前/后 2%"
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

-- 9.2 奖牌阈值（蛋重口径）：蛋页一次比较即可判定，不必在应用层算 t
CREATE VIEW v_egg_medal AS
SELECT
  r.id                                  AS range_id,
  r.sprite_id,
  r.variant_id,
  r.weight_min,
  r.weight_max,
  ROUND(r.weight_min + 0.98 * (r.weight_max - r.weight_min), 3) AS big_min_kg,
  ROUND(r.weight_min + 0.02 * (r.weight_max - r.weight_min), 3) AS small_max_kg
FROM sprite_egg_range r;

-- 9.3 蛋区间质量（B 口径：219 条入库，按 0.35/0.40 比值标 ok/suspect）
CREATE VIEW v_egg_range_qc AS
SELECT
  r.id, r.sprite_id, r.variant_id,
  r.weight_min, r.weight_max, r.height_min, r.height_max,
  ROUND(r.weight_min / s.body_weight_min, 3) AS ratio_min,
  ROUND(r.weight_max / s.body_weight_max, 3) AS ratio_max,
  CASE WHEN ABS(r.weight_min / s.body_weight_min - 0.35) <= 0.0035
        AND ABS(r.weight_max / s.body_weight_max - 0.40) <= 0.004
       THEN 'ok' ELSE 'suspect' END AS quality
FROM sprite_egg_range r
JOIN sprite s ON s.id = r.sprite_id;

-- 9.4 技能广度：可学技能数（HAVING 知识点的落点）
CREATE VIEW v_skill_breadth AS
SELECT sprite_id, COUNT(*) AS cnt
FROM sprite_move
GROUP BY sprite_id;

-- 第二阶段。升级脚本只读取指定名称的 CREATE 语句。
CREATE VIEW v_sprite_stat_valid AS
SELECT id, hp, phy_atk, phy_def, mag_atk, mag_def, spd, stat_total, is_leader_form
FROM sprite
WHERE implemented=1 AND stat_total>0;

CREATE VIEW v_sprite_type_member AS
SELECT id AS sprite_id, attr1_id AS type_id FROM sprite WHERE implemented=1
UNION ALL
SELECT id, attr2_id FROM sprite WHERE implemented=1 AND attr2_id IS NOT NULL;

-- 克制规则独立于精灵快照。唯一函数索引只允许一个已核验版本。
CREATE TABLE type_rule_set (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  version_label VARCHAR(96) NOT NULL,
  source_ref VARCHAR(768) NOT NULL,
  source_sha256 CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  verified_at DATE NULL,
  status ENUM('pending','verified','retired') NOT NULL DEFAULT 'pending',
  dual_weak_multiplier DECIMAL(4,2) NOT NULL,
  dual_resist_multiplier DECIMAL(4,2) NOT NULL,
  mixed_multiplier DECIMAL(4,2) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uk_rule_label (version_label),
  UNIQUE KEY uk_one_verified ((IF(status='verified',1,NULL))),
  CONSTRAINT chk_rule_source CHECK (CHAR_LENGTH(TRIM(source_ref))>0 AND source_sha256 REGEXP '^[a-f0-9]{64}$'),
  CONSTRAINT chk_rule_date CHECK (status<>'verified' OR verified_at IS NOT NULL),
  CONSTRAINT chk_dual_weak CHECK (dual_weak_multiplier>1),
  CONSTRAINT chk_dual_resist CHECK (dual_resist_multiplier>0 AND dual_resist_multiplier<1),
  CONSTRAINT chk_dual_mixed CHECK (mixed_multiplier>0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE type_matchup (
  rule_set_id INT UNSIGNED NOT NULL,
  attack_type_id TINYINT UNSIGNED NOT NULL,
  defense_type_id TINYINT UNSIGNED NOT NULL,
  multiplier DECIMAL(4,2) NOT NULL,
  PRIMARY KEY (rule_set_id,attack_type_id,defense_type_id),
  KEY idx_matchup_defense (rule_set_id,defense_type_id,attack_type_id),
  CONSTRAINT fk_matchup_rule FOREIGN KEY (rule_set_id) REFERENCES type_rule_set(id),
  CONSTRAINT fk_matchup_attack FOREIGN KEY (attack_type_id) REFERENCES type(id),
  CONSTRAINT fk_matchup_defense FOREIGN KEY (defense_type_id) REFERENCES type(id),
  CONSTRAINT chk_element_ids CHECK (attack_type_id BETWEEN 1 AND 18 AND defense_type_id BETWEEN 1 AND 18),
  CONSTRAINT chk_matchup_value CHECK (multiplier IN (0.50,1.00,2.00))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
