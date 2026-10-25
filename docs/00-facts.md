# 已核实事实（facts, not guesses）

> **本文件只记录跑过命令、看到输出的东西。**
> 二手转述（从文档读到的、别人告诉你的）一律进第 3 节，标「待复验」并附验证命令。
> 写「不确定」比写错强一百倍：一条错误的字段名，会让后面整条导入链返工。
>
> 核实环境：Windows x64，2026-10-25。文件更新时必须同步改「核实日期」。

---

## 1. 环境（已实测）

| # | 事实 | 证据（命令 → 输出） |
|---|---|---|
| E1 | Git 2.56.0.windows.2 | `git --version` → `git version 2.56.0.windows.2` |
| E2 | Python 3.12.10（`py -3.12` 可用） | `py -3.12 -c "import sys;print(sys.version)"` → `3.12.10 (tags/v3.12.10...) [MSC v.1943 64 bit]` |
| E3 | Node v24.22.1，npm 11.19.1 | `node -v; npm -v` → `v24.22.1` / `11.19.1` |
| E4 | MySQL Server 8.4.9（Community, GPL），客户端与服务端同目录 | `mysql --version` / `mysqld --version` → `Ver 8.4.9 for Win64 on x86_64` |
| E5 | 安装目录 | `C:\Program Files\MySQL\MySQL Server 8.4\bin` |
| E6 | 服务名 `MySQL84`，Running，Automatic（开机自启） | `Get-Service MySQL84` → `Running / Automatic` |
| E7 | 数据目录与配置文件 | `C:\ProgramData\MySQL\MySQL Server 8.4\Data`、`...\my.ini`（初始化后 `Test-Path ...\Data\mysql` 为 True） |
| E8 | 端口 3306 生效 | `my.ini` 中 `port=3306`；`mysql -u ...` 未指定端口即可连通 |
| E9 | 严格模式已开启 | `SELECT VERSION(), @@sql_mode\G` → `ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION` |
| E10 | 库 `roco`、`roco_test` 已建 | `SHOW DATABASES` 以 `roco` 账号登录可见两者 |
| E11 | 业务账号 `roco@localhost` 对两库有全部权限 | `mysql -u roco -p -e "SHOW DATABASES"` 返回 `roco` / `roco_test` |
| E12 | 本机**没有** MySQL Installer（非 GUI 安装路径） | 搜索 `MySQLInstaller*.exe` 无结果；实例由 `mysqld --initialize-insecure` + `--install` 建立 |
| E13 | PowerShell 执行策略：LocalMachine=`AllSigned`，CurrentUser=`RemoteSigned` | `Get-ExecutionPolicy -List`。含义：`npm` 可用；但**其他用户或管理员会话仍是 AllSigned**，未签名 `.ps1` 会被拦 |

> E9 的两个关键字是硬约束：`STRICT_TRANS_TABLES` 决定脏数据报错而不是静默截断，
> `ONLY_FULL_GROUP_BY` 决定聚合查询的写法。任何一个缺失，本项目的 `CHECK`、生成列、
> `DECIMAL` 行为都会与设计假设不一致。

---

## 2. 本机初始化记录（可复现）

本机未走 MySQL Installer，实例是手工建的。换机器重装时照抄这三步即可：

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

> 注意：`--initialize-insecure` 只能在 `Data` 为空时执行，否则报错并要求清空目录（等于删库）。
> `--defaults-file` 必须紧跟程序名，位置错了会被忽略，`my.ini` 里的 datadir 就不生效。

---

## 3. 数据侧事实（**待复验**，勿直接采信）

以下来自上游勘察与《工程方案 v1.1》，本机**尚未跑过任何盘点命令**（`data/upstream/` 为空）。
在它们进入第 1 节之前，任何导入脚本都不得以此为依据。

| # | 说法 | 验证命令 |
|---|---|---|
| D1 | BinData 文件外层是 `{"RocoDataRows": {...}, "LocalizationStrings": {...}}`，数据在 `RocoDataRows` 内，以 `model_id` 为键 | `py -3.12 tools/inspect_json.py data/upstream/public/data/BinData/PET_EGG_CONF.json` |
| D2 | `PET_EGG_CONF` 约 1623 条 | 同上，看「条目数」 |
| D3 | `PET_EGG_CONF` 的 `weight_low/high` 单位是**克**（喵喵 1267–1840） | 同上，抽样 `weight_low` 值并与「千克」假设做合理性比对 |
| D4 | `height_low/high` 单位是 cm，且语义是「蛋尺寸」而非精灵身高 | 取 2–3 条反例交叉验证（治愈兔 25–34） |
| D5 | 蛋配置同名多条（「春团」「雪绒鸟（首领血脉）」等），须按 `pet_id` 区分 | 按 name 分组计数，找 count>1 |
| D6 | `types.json` 中文名在 `localized.zh`，`name` 是英文，共 19 条 | `inspect_json.py .../types.json` |
| D7 | `PET_CONF` ~6575、`PETBASE_CONF` ~1015、`SKILL_CONF` ~1378、`LEVEL_SKILL_CONF` ~881 | 逐个 `inspect_json.py` |
| D8 | 属性固定顺序（水火草地萌…）源数据中不存在，必须自建 `type.sort_order` | 在 `TYPE_DICTIONARY` / `ATTRIBUTE_CONF` 里找顺序字段，找不到即确认需自建 |
| D9 | `PetSkillIndex.json` 的 skill id 与 `SKILL_CONF` 主键可直连 | 取 1 个 skill id 在两侧同时查找 |

**这些不是「已知陷阱」，是「待办事项」。** 跑完 P2（数据盘点）后，把验证通过的条目搬进第 1 节并补证据，删除此表的对应行。

---

## 4. 冲突处理

命令输出与本文件冲突时，**以命令输出为准**：

1. 改本文件；
2. 在 `docs/DECISIONS.md` 记一条「为什么推翻」；
3. 如果影响到已写的文档（ER、字典），同步更新并说明改了哪几节。

不许出现「文档里这么写的」当作理由——文档也会错。
