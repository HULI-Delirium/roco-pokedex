# 已核实事实（facts, not guesses）

> **本文件只记录跑过命令、看到输出的东西。**
> 二手转述（从文档读到的、别人告诉你的）一律标「待验证」并附验证命令。
> 写「不确定」比写错强一百倍：一条错误的字段名，会让后面整条导入链返工。
>
> 核实环境：Windows x64，2026-10-25。更新时必须同步改日期。
> 上游数据：commit `4f685ac`，`public/data` 下 `BinData`(745) / `pets`(1065) / `tables`(12)。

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
| D9 | `PETBASE_CONF.form` 承载形态中文名（`火山附近的样子`/`首领形态`）；`pets/*.json.form` 恒为 `"default"` | `PETBASE` id 3288 / 4005；`pets/3288.json` |
| D10 | `pets/{id}.json` 含 `main_type`/`sub_type`（id 即 `types.json` 编号）、`base_*`×6 种族值、`is_leader_form`、`leader_potential`、`evolution_tree`、`move_pool`、`move_stones`、`implemented` | `pets/3288.json` |
| D11 | `PETBASE_CONF.unit_type` 用**另一套**属性编号：草=3、火=4、水=5、光=6、地=8、冰=9（7 未锚定） | 喵喵`[3]`=草、丢丢草地`[3]`、丢丢火山`[3,4]`、丢丢沙地`[3,8]`、丢丢雪山`[3,9]`、圣水守护`[5]`=水、迪莫`[6]`=光 |
| D12 | `TYPE_DICTIONARY` 22 条，`type_name` 大面积空串，名/图标/短名互相错位，**不可作映射源** | id 3：`type_name:"地"`、`short_name:"冰系"`、`evo_bg_path:"evo_cao"` |
| D13 | `PetSkillIndex.json` 是 `{entries:[{pet_id, move_pool_ids, move_stone_ids}], skills:[{id,name,move_category,type_label}]}`，**不含学习等级** | 字段路径输出 |
| D14 | 规模：`PET_CONF` 6708、`LEVEL_SKILL_CONF` 884、`SKILL_CONF` 1510、`PET_EVOLUTION_CONF` 309、`PET_HANDBOOK` 347、`PET_INFO_CONF` 1440、`PET_BLOOD_CONF` 24 | 盘点「条目数」 |
| D15 | `tables/` 与 `BinData/` 同名文件**不等价**（`tables/PETBASE_CONF` 1065 条 vs `BinData` 约 2000 条），且 `tables` 缺 `PET_CONF`、`LEVEL_SKILL_CONF` | 条目数对比 |
| D16 | `LEVEL_SKILL_CONF` 含 `level[]`（`level_point`→技能 id）、`machine_skill_group[]`（技能石 id+名）、`blood_skill_*`（18 种血脉技能）、`legendary_skill` | 字段路径输出 |

## 4. 待验证（勿采信，附验证方法）

| # | 待验证 | 验证方法 |
|---|---|---|
| V1 | `height_low/high` 单位与语义：是 cm 且指「蛋尺寸」而非精灵身高 | 取 3–5 条交叉比对（治愈兔 25–34 等），并与 `PET_INFO_CONF.height_percent` 对照 |
| V2 | 技能 id 两套：`PetSkillIndex.skills[].id` 形如 `7180120`，`SKILL_CONF` 主键形如 `200000`，能否直连 | 取 1 个 id 在 `SKILL_CONF`、`moves.json` 两侧同时查找，贴结果 |
| V3 | `unit_type` 中 7、10–20 的取值（目前只锚定 3/4/5/6/8/9） | 再取 5 只属性已知的精灵反推，直到 20 个 id 全锚定 |
| V4 | `PET_CONF` 6708 条 → `base_id` 与 1065 只精灵的关系（实例 id？） | 统计 `base_id` 去重数，与 `pets` 数量对比 |
| V5 | `types.json` 的 id 序是否等于游戏内属性展示序 | 与产品界面截图逐项对照 |

## 5. 冲突处理

命令输出与本文件冲突时，**以命令输出为准**：

1. 改本文件；
2. 在 `docs/DECISIONS.md` 记一条「为什么推翻」；
3. 影响到的文档（ER、字典）同步更新并说明改了哪几节。

不许拿「文档里这么写的」当理由——文档也会错。本次盘点至少推翻了 5 条旧结论，见 `01-data-inventory.md` §5。
