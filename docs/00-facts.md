# 已核实事实（facts, not guesses）

> **本文件只记录跑过命令、看到输出的东西。**
> 二手转述（从文档读到的、别人告诉你的）一律标「待验证」并附验证命令。
> 写「不确定」比写错强一百倍：一条错误的字段名，会让后面整条导入链返工。
>
> 核实环境：Windows x64，2026-10-25；**2026-10-26 用 `tools/probe_p3.py` 复核了数据侧全部数字（见 §3 的 D17–D30）**。
> 上游数据：commit `4f685ac`，`public/data` 下 `BinData`(745 json + 18 md) / `pets`(1065) / `tables`(12)。

---

## 1. 环境（已实测）

| # | 事实 | 证据 |
|---|---|---|
| E1 | Git 2.56.0.windows.2 | `git --version` |
| E2 | Python 3.12.10（`py -3.12`） | `py -3.12 -c "import sys;print(sys.version)"` |
| E3 | Node v24.22.1 / npm 11.19.1 | `node -v; npm -v` |
| E4 | MySQL Server 8.4.9（Community, GPL） | `mysqld --version` |
| E5 | 安装目录 `C:\Program Files\MySQL\MySQL Server 8.4\bin` | 路径存在 |
| E6 | 服务 `MySQL84`，Running / Automatic | `Get-Service MySQL84` |
| E7 | 数据目录 `C:\ProgramData\MySQL\MySQL Server 8.4\Data`，配置 `...\my.ini` | 初始化后 `Test-Path ...\Data\mysql` 为 True |
| E8 | 端口 3306 生效 | `my.ini` 中 `port=3306`，客户端不指定端口可连 |
| E9 | 严格模式已开 | `@@sql_mode` 含 `ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,...` |
| E10 | 库 `roco` / `roco_test` 已建 | `SHOW DATABASES`（`roco` 账号可见） |
| E11 | 账号 `roco@localhost` 对两库有全部权限 | `SHOW DATABASES` / `CURRENT_USER()` |
| E12 | 无 MySQL Installer；实例由 `mysqld --initialize-insecure` + `--install` 建立 | 搜索 `MySQLInstaller*.exe` 无结果 |
| E13 | PowerShell：LocalMachine=`AllSigned`，CurrentUser=`RemoteSigned` | `Get-ExecutionPolicy -List`。跑 `.ps1` 需 `-ExecutionPolicy Bypass`（文件带 MOTW 时 RemoteSigned 也会拦） |

## 2. 本机初始化记录（可复现）

```ini
; C:\ProgramData\MySQL\MySQL Server 8.4\my.ini
[mysqld]
basedir=C:/Program Files/MySQL/MySQL Server 8.4
datadir=C:/ProgramData/MySQL/MySQL Server 8.4/Data
port=3306
character-set-server=utf8mb4
collation-server=utf8mb4_0900_ai_ci

[client]
port=3306
default-character-set=utf8mb4
```

```powershell
$base = 'C:\Program Files\MySQL\MySQL Server 8.4'
$root = 'C:\ProgramData\MySQL\MySQL Server 8.4'
& "$base\bin\mysqld.exe" --defaults-file="$root\my.ini" --initialize-insecure   # 仅当 Data 不存在/为空
& "$base\bin\mysqld.exe" --install MySQL84 --defaults-file="$root\my.ini"
Start-Service MySQL84
```

`--initialize-insecure` 只能在 `Data` 为空时执行；`--defaults-file` 必须紧跟程序名。

## 3. 数据侧（已实测，2026-10-25）

| # | 事实 | 证据 |
|---|---|---|
| D1 | BinData 全部含外包装 `{"RocoDataRows": {...}, "LocalizationStrings": {}}`，`LocalizationStrings` **全部为空**（0 条） | 盘点输出「LocalizationStrings=0 条」；`PET_EGG_CONF` 首尾行 |
| D2 | BinData 共 **745** 个 json（文档写 676 ❌） | 目录计数 |
| D3 | `pets/` 1065 个 per-pet 文件；`Pets.json` 1065 条；`tables/` 12 个文件；`BinData/` 745 个 | 目录计数 |
| D4 | `PET_EGG_CONF` 1623 条；喵喵 `weight_low/high`=1267/1840，`height_low/high`=23/31 | 盘点 + 首条记录 |
| D5 | `weight_*` 单位是**克**（1267 g = 1.267 kg 合理；若为 kg 则单只猫 1.2 吨） | 同上 |
| D6 | `PET_EGG_CONF` 同名多条：「春团」有 **14** 条 | 全文匹配 |
| D7 | `types.json` 19 条，`name` 英文 + `localized.zh` 中文，另带 `vulnerable_to`/`resistant_to` | 全文读取 |
| D8 | `types.json` 第 19 条是 `Leader / 首领`，克制数组为空——**是图鉴分类，不是元素属性** | 同上 + `PETBASE_CONF` 中 76 条 `form:"首领形态"` 且属性不变 |
| D9 | `PETBASE_CONF.form` 承载形态中文名（`火山附近的样子`/`首领形态`）；`pets/*.json.form` **不可当形态名**（533 条是 `"default"`，其余是基础名，如 3001=`喵喵`）——10-26 更正原文"恒为 default" | `PETBASE` id 3288 / 4005；`pets/3288.json`；`tools/probe_p3.py QA` |
| D10 | `pets/{id}.json` 含 `main_type`/`sub_type`（id 即 `types.json` 编号）、`base_*`×6 种族值、`is_leader_form`、`leader_potential`、`evolution_tree`、`move_pool`、`move_stones`、`implemented` | `pets/3288.json` |
| D11 | `PETBASE_CONF.unit_type` 用**另一套**属性编号：草=3、火=4、水=5、光=6、地=8、冰=9（7 未锚定） | 喵喵`[3]`=草、丢丢草地`[3]`、丢丢火山`[3,4]`、丢丢沙地`[3,8]`、丢丢雪山`[3,9]`、圣水守护`[5]`=水、迪莫`[6]`=光 |
| D12 | `TYPE_DICTIONARY` 22 条，`type_name` 大面积空串，名/图标/短名互相错位，**不可作映射源** | id 3：`type_name:"地"`、`short_name:"冰系"`、`evo_bg_path:"evo_cao"` |
| D13 | `PetSkillIndex.json` 是 `{entries:[{pet_id, move_pool_ids, move_stone_ids}], skills:[{id,name,move_category,type_label}]}`，**不含学习等级** | 字段路径输出 |
| D14 | 规模：`PET_CONF` 6708、`LEVEL_SKILL_CONF` 884、`SKILL_CONF` 1510、`PET_EVOLUTION_CONF` 309、`PET_HANDBOOK` 347、`PET_INFO_CONF` 1440、`PET_BLOOD_CONF` 24 | 盘点「条目数」 |
| D15 | ❌ **已推翻（10-26，见 D18）** 旧结论："`tables/` 与 `BinData/` 同名文件不等价（约 2000 条）"。实测两者逐条相同 | 条目数对比 |
| D16 | `LEVEL_SKILL_CONF` 含 `level[]`（`level_point`→技能 id）、`machine_skill_group[]`（技能石 id+名）、`blood_skill_*`（18 种血脉技能）、`legendary_skill` | 字段路径输出 |

### 3.1 2026-10-26 复核（P3，证据 = `py -3.12 -X utf8 tools/probe_p3.py`）

| # | 事实 | 证据（脚本小节） |
|---|---|---|
| D17 | **精灵主源是 `pets/{id}.json`**：属性、6 项种族值、进化树、`move_pool`/`move_stones`（内嵌完整技能对象：名称/描述/属性/分类/耗能/威力）、`breeding`、`implemented` 全在其中；`Pets.json` 1065 条是它的字段子集 | `C` |
| D18 | **`tables/` 不是裁剪版**：12 个文件与 `BinData/` 同名文件内容完全相同（`content_equal=True`；PETBASE 1065、PET_EGG 1623、SKILL 1510…），只是精选镜像，缺 `PET_CONF`/`LEVEL_SKILL_CONF`。**推翻 D15 的半句** | `QT` |
| D19 | **`PETBASE_CONF.weight_low/high`（克）是成体体重区间**：喵喵 3620–4600 g / 53–75 cm；**`PET_EGG_CONF` 的 1267–1840 g / 23–31 cm 是蛋重/蛋尺寸**。奖牌阈值的分母必须取 `PETBASE` | `QF`（蛋重 vs 成体体重三行对照） |
| D20 | **`PET_EGG_CONF` 与 sprite 无可靠外键**：`pets.breeding.pet_id` 命中 298/1623，但只有 46/298 的蛋名与精灵名一致；`pet_id//1000 == sprite.id` 仅 187/298；按名匹配 808/1623 行、覆盖 167/1065 只精灵 | `QF` |
| D21 | `LEVEL_SKILL_CONF` 884 条（820 命中 sprite）；`level[]` 8211 条 ⊆ `move_pool`（530）、`machine_skill_group[]` 9035 条 ⊆ `move_stones`（402）；**223 只有 `move_pool` 无 `LEVEL_SKILL`**（其中已实装 60） | `QC` |
| D22 | 技能 id 同一空间：`pets` 内嵌技能 530 个，**530/530 命中 `SKILL_CONF`**；`SKILL_CONF` 1510 = `2xxxxx` 383 + `7xxxxxx` 1127；`moves.json` 475 条、id 1–3643，与 `SKILL_CONF` **交集 0**，不可用 | `QG` |
| D23 | `PET_CONF` 6708 行 → **798 个 `base_id`**（2 行缺 `base_id`），全部 ⊆ `PETBASE`；`PETBASE` 有 267 个 id 未被引用。它是怪物实例清单，不是精灵详情 | `QD` |
| D24 | 图鉴号：`pictorial_book_id` 非空 554/1065、去重仅 375（同族形态共用，11 号 13 条）；`petfree_sort` 非空 821 但只有 9 个取值（排序桶）；`PET_HANDBOOK` 347 条覆盖 505 只 | `QE` |
| D25 | 家族：`pets.evolution_tree` 并查集 **508 个家族**（297 个单成员，最大 19）；`PET_EVOLUTION_CONF` 309 条链只覆盖 663/1065，形态并链口径与 `pets` 不一致 | `QB` |
| D26 | `implemented=False` **452** 只（含随机精灵/礼盒/木桶等非精灵占位），其中 8 条 `main_type.id=20`（`Unknown/未知`）；`sub_type` 非空 432；`is_leader_form=True` 165 | `QH` |
| D27 | 技能分类只有 4 个值：`Physical Attack`(185)/`Magic Attack`(139)/`Status`(158)/`Defense`(48)；`power` 空 211 条（变化/防御类）；描述最长 68 字 | QI 小节 |
| D28 | 进化边取 `evolves_from_id` 470 条（全部能在 sprite 找到），其中 127 条无进化条件文本 | QI 小节 |
| D29 | 赛季：`SEASON_CONF` 2 条（S1/S2）；`SEASON_TIPS_NEW_PET_CONF` 1 条、`new_pet` 仅 8 个 id → **"按实装赛季筛选"不可做** | `QH` |
| D30 | `ATTRIBUTE_CONF` 86 条的字段是 `attribute/attribute_name/attribute_icon/attr_ui_type`，值是"生命/攻击…"（数值属性），**不是元素属性**，也没有 `id` 字段 | QI 小节 |

### 3.2 外部交叉验证（BWIKI，2026-10-26，非本地数据）

| # | 事实 | 证据 |
|---|---|---|
| D31 | BWIKI 精灵图鉴编号 001–010 与 `PETBASE.pictorial_book_id` **逐条一致**（迪莫1/喵喵2/喵呜3/魔力猫4/火花5/焰火6/火神7/水蓝蓝8/波波拉9/水灵10）；首领形态与本体共用编号 | `https://wiki.biligame.com/nrc/精灵图鉴`（页面更新 2026-09-09，收录 633 种形态） |
| D32 | BWIKI 的卡片结构是「名字 + 形态标签」（`圣光迪莫` + `首领形态`），`form='首领形态'` 是分类标签而非名字后缀 | 同上 |
| D33 | ⚠ 计数差：wiki 收录 **633** 种形态，本地 `implemented=True` **613** 只，差 20。可能上游快照（commit `4f685ac`）旧于 wiki，或 `implemented` 标志滞后 | 同上；P12 对账时按编号集合比对 |

### 3.3 蛋反解（2026-10-27，证据 = `py -3.12 -X utf8 tools/probe_egg_range.py`）

| # | 事实 | 证据 |
|---|---|---|
| D34 | **蛋区间在 `pets/{id}.json → breeding.variants[]`**：有 variants 的精灵 **298/1065**、原始区间 **3690 条**。归属规则：id 前缀（`DIV 1000` 或 `DIV 10000` 等于 sprite.id）+ 比值（`weight_min/body_min ≈ 0.350`、`weight_max/body_max ≈ 0.400`，±1%）。实测：前缀命中 609 条 / 219 只；比值命中 1430 条；**交集 517 条 / 180 只 = 60.4%**；去重后每只恰好 1 条 → **180 行** | `tools/probe_egg_range.py` §1/§2 |
| D35 | **比值不是普适的**：前缀命中的 219 条区间里，min 比值 p50=0.350、max 比值 p50=0.400，但有 **22 条明显坏值**（比值 <0.2，如 3009 恶魔狼 `1..10 g`）、约 17 条"接近但不精确"（如 3002 的 max 比值 0.809） | 同上 §3 |
| D36 | **三枚实蛋（阿米亚特 3014）复算成立**：蛋区间 13.475–19.680 kg / 24–33 cm，成体 38.5–49.2 kg / 57–79 cm → t = 98.340% / 99.001% / 99.968%，预测成体重 49.022 / 49.093 / 49.197 kg（实测 49.02 / 49.09 / 49.20，差 ≤0.003），奖牌全部 big | 同上 §4；与 2026-10-27 实蛋截图一致 |
| D38 | 进化条件共 3898 条、106 种；其中「消耗 …」1114 条（29%）、「需准备…材料」84 条（2.2%），按 D-021 过滤；源数据**没有天气/下雨条件**（全库仅 1 条含「雨」，是技能名「流星火雨」） | 一次性统计 + `SELECT COUNT(\*) FROM evolution WHERE evolve_condition LIKE '%消耗%'` = 0 |
| D37 | **尺寸在区间顶部无分辨率**：三枚蛋的 `h_pred` = 32.85 / 32.91 / 33.00 cm（显示全为 33），成体高 78.63 / 78.78 / 78.99 cm（显示全为 79）→ 尺寸只能做 ±0.6 cm 弱确认，不能承担判别 | 同上 §4（计算）+ 实蛋截图（显示值） |

| D39 | 同名最终形态是**不同实体**：棋契陛下 9 条、钻石蜗 7 条等，种族值因进化分支不同而不同；其中各 1 条 `stat_total=0` 为占位（奇梦咪 3 条），已按 D-024 删除 | `SELECT display_name, COUNT(*), SUM(stat_total=0) FROM sprite GROUP BY display_name` |

## 4. 待验证（勿采信，附验证方法）

| # | 待验证 | 验证方法 | 状态（2026-10-26） |
|---|---|---|---|
| V1 | `height_low/high` 单位与语义：是 cm 且指「蛋尺寸」而非精灵身高 | 取 3–5 条交叉比对（治愈兔 25–34 等），并与 `PET_INFO_CONF.height_percent` 对照 | ✅ 已裁：cm，且是蛋尺寸；成体身高在 `PETBASE.height_*`（D19） |
| V2 | 技能 id 两套：`PetSkillIndex.skills[].id` 形如 `7180120`，`SKILL_CONF` 主键形如 `200000`，能否直连 | 取 1 个 id 在 `SKILL_CONF`、`moves.json` 两侧同时查找，贴结果 | ✅ 已裁：同一空间，530/530 命中 `SKILL_CONF`；`moves.json` 才是另一套（D22） |
| V3 | `unit_type` 中 7、10–20 的取值（目前只锚定 3/4/5/6/8/9） | 再取 5 只属性已知的精灵反推，直到 20 个 id 全锚定 | ⬜ 不影响本轮（主源用 `types.json` 编号，不用 `unit_type`） |
| V4 | `PET_CONF` 6708 条 → `base_id` 与 1065 只精灵的关系（实例 id？） | 统计 `base_id` 去重数，与 `pets` 数量对比 | ✅ 已裁：798 个 `base_id`，怪物实例，不入库（D23） |
| V5 | `types.json` 的 id 序是否等于游戏内属性展示序 | 与产品界面截图逐项对照 | ✅ 已关闭：用户 2026-10-26 确认"顺序不重要，只要固定"，D-007 自建顺序即准 |

## 5. 冲突处理

命令输出与本文件冲突时，**以命令输出为准**：

1. 改本文件；
2. 在 `docs/DECISIONS.md` 记一条「为什么推翻」；
3. 影响到的文档（ER、字典）同步更新并说明改了哪几节。

不许拿「文档里这么写的」当理由——文档也会错。本次盘点至少推翻了 5 条旧结论，见 `01-data-inventory.md` §5。

## 6. 第二阶段首个里程碑基线（2026-12-13）

### 6.1 环境与对账

本机分支 `feat/major-update`，基础提交 `8a97006`，保留工作区内原有绘本改动。MySQL 8.4.13，课设上游 `4f685ac`（2026-05-25）。在根目录执行 `.\.venv\Scripts\python.exe -X utf8 tools/check_analysis_baseline.py --explain`。脚本使用应用配置连接数据库，打印库名，在只读事务中核对固定快照。

| 范围 | 实测 |
|---|---|
| 全库 | 20 个属性、508 个家族、1,057 只精灵、530 个技能、19,991 条学习关系、463 条进化边、219 条蛋区间、3 个蛋案例 |
| 已实装 | 605 只，203 个家族，287 只双属性。532 只非首领、53 只总和非零的首领、20 只全零 |
| 六项最大值 | 生命 290、物攻 200、物防 183、魔攻 192、魔防 183、速度 150。39 只至少一项超过 150 |
| 学习面 | 17,394 条，按精灵和技能 ID 去重剩 17,369 对 |
| 两端已实装的进化边 | 369 条，69 条缺条件文本，0 条跨家族 |

四项聚合均只选已实装记录。下面是一次本机 `EXPLAIN` 和 `EXPLAIN ANALYZE`，各返回一行汇总。表中 rows 是估算值，耗时为本次根节点结束时间，尚未测接口 P95。全表统计需覆盖大部分精灵，保留现有索引。

| 查询 | 表、type、key、rows、Extra | 毫秒 |
|---|---|---:|
| 精灵统计 | sprite ALL 无 1057 Using where | 0.376 |
| 六项最大值 | sprite ALL 无 1057 Using where | 0.254 |
| 学习面 | s ALL 无 1057 Using where → sm ref idx_sm_sprite_method 24 Using index | 5.21 |
| 进化边 | b ALL 无 1057 Using where → e ref idx_evo_to 1 无 → a eq_ref PRIMARY 1 Using where | 1.06 |

### 6.2 现有接口

从本机 `/openapi.json` 读取，接口共 8 个。研究室样本只调用图鉴列表。

- GET `/health`、`/api/meta/types`、`/api/sprites`、`/api/sprites/{sprite_id}`、`/api/moves`、`/api/moves/{move_id}/learners`。
- POST `/api/egg/candidates`、`/api/egg/solve`。

### 6.3 克制规则证据与边界

- `data/upstream/public/data/types.json` 的 SHA-256 为 `5219075a737a88342ef7bd1deae434d7fbb761a023d40907da61e50924a1806d`。19 项去掉 Leader 后与库内 18 个可筛选属性逐一对应。
- 原始数组从防守方描述。按 `vulnerable_to` 和 `resistant_to` 还原攻击方向，得到 50 格克制、63 格抵抗、211 格中性，合计 324 格。重复、冲突和未知名称均为 0。
- 2026-12-13 复核的社区来源包括 [Loy Showdown 实机记录](https://loyshowdown.com/app/articles/54192c55-0c93-4cd4-926c-027174b807d5) 和 [BWIKI 克制计算器](https://wiki.biligame.com/nrc/克制计算器)。规划时与前者交叉比对单属性 324 格一致。脚本只复核本地快照与映射，不抓取网页。
- 双重克制、双重抵抗、克制与抵抗抵消仍须取得对应正式服版本证据。阶段 0 尚未导入规则。阶段 6 已将候选数据入库，正式服倍率仍未启用。

### 6.4 课设单属性查表（2026-12-13）

- [腾讯官网精灵图鉴](https://rocom.qq.com/main/index.html)和[洛克王国世界在 TapTap 发布的 S1 系别教学](https://www.taptap.cn/moment/786290127683979446)是官方入口。可查的教学页文字提到系别克制，未能从公开材料核实当前版本逐格关系和全部双属性合成规则。教学链接只供学习。
- 星盘使用[课设上游原始快照](https://github.com/aoe-top/rocom.aoe.top/blob/4f685ac567cd6465b5a2aaeb2b9f5a705c0e92b5/public/data/types.json)，数据日期 2026-05-25。324 格由防守方字段还原。数据库版本仍为 pending，正式服倍率、双属性合并和进攻推荐继续关闭。

## 7. 阶段 2–6 实测（2026-12-13）

沿用 §6 的快照，未重建库。两库各有 10 张基础表、6 个视图，ORM 检查 72 列、差异 0。开发库候选矩阵 324 格，状态 pending，正式可用版本数 0。上文八个接口保留，新增九个查询入口，见 [接口说明](05-api.md)。

| 实验 | 对账值 |
|---|---|
| 已实装属性成员关系 | 892 行，605 + 287 |
| 总和、六单项各自完整翻页 | 每个 585 条，默认 532，首领 53，排除 20 只全零首领 |
| 水系合并总和 | 67 只，3660 与 3743 并列 683，5010 为 667 排第二 |
| 进化森林 | 203 个家族、236 个根、21 个多根家族、605 个节点、369 条真实边 |
| 三技能不同命中数 1 / 2 / 3 | 195 / 110 / 61，至少两个 171，追加排除后 73 |
| 隔离测试 | 3,078 种无序防守组合，含顺序交换共 5,832 项。目标 3451 的 474 只候选、2,447 条来源逐条核对 |

复现见 [阶段验收](06-test-plan.md) 与 [SQL 实验](17-analysis-sql.md)。隔离结果只证明课设候选规则的实现和学习关系一致性。
