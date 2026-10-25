# 决策记录（轻量 ADR）

> 每条写四件事：**结论 / 理由 / 放弃的备选及原因 / 影响面**。
> 只记「会改变实现」的决定，不记日常琐事。
> 被推翻的决策不要删，标「已废止」并指向新的那条——答辩时「为什么没选另一个」是高频道问题。

---

## D-001 技术栈锁定

- **结论**：MySQL 8.x + Python 3.12 + FastAPI + SQLAlchemy 2.x（同步）+ PyMySQL + Vue 3 + Vite + pytest。
- **理由**：课设评分权重在数据库层；FastAPI 自动出 `/docs`，答辩演示省事；Vue 3 + Vite 起项目快。
- **放弃**：Django（ORM 把 SQL 全包住，看不到手写查询，与评分点冲突）；PostgreSQL（课程要求 MySQL）；TypeScript（对 1–2 人 6 周的项目是纯负担）。
- **影响**：P7 之后不再讨论框架选型。
- 2026-10-25 · 生效

## D-002 MySQL 用「手工初始化 + Windows 服务」，不走 MySQL Installer

- **结论**：`mysqld --initialize-insecure` 初始化 + `--install MySQL84` 注册服务，配置写 `C:\ProgramData\MySQL\MySQL Server 8.4\my.ini`。
- **理由**：本机根本没装 Installer（实测），但 8.4.9 的二进制已就位；手工三步可复现、可写进文档、不需要 GUI 点击。
- **放弃**：winget 安装 Installer 再图形配置——依赖人肉点选，换台机器就复现不出来，也不适合写进答辩材料。
- **影响**：改配置要改 `my.ini` 后 `Restart-Service MySQL84`；`basedir/datadir` 已固定在上述路径，迁移时两个路径一起动。
- 2026-10-25 · 生效

## D-003 双库：`roco`（演示）+ `roco_test`（测试）

- **结论**：两个 schema，同一账号 `roco@localhost` 均有全部权限。
- **理由**：pytest 和导入重跑可以随意清表，不污染演示数据，省掉「先备份再试」的来回。
- **放弃**：单库 + 事务回滚——跨进程的测试脚本不在一个事务里，回滚不了。
- **影响**：所有连接串分两个变量（`ROCO_DB_URL` / `ROCO_DB_TEST_URL`）；pytest 只许连 `roco_test`。
- 2026-10-25 · 生效

## D-004 密码只从 `.env` 读，禁止出现在命令行和脚本里

- **结论**：`.env` 存真实密码且不进 git；只提交 `.env.example`。脚本用 `pydantic-settings` 读取。
- **理由**：本次环境配置中密码已进过 PowerShell 命令历史（`-p`/`--password=` 会落 PSReadLine 历史文件）。一旦抄进脚本或 README，就会跟着仓库走。
- **放弃**：把密码写进 `db/schema.sql` 注释——最容易被复制粘贴带出去。
- **影响**：P7 的 `config.py` 一律从环境变量取；缺变量就启动失败，不许有默认密码兜底。
- 2026-10-25 · 生效

## D-005 `docs/源/` 保留中文目录名与文件名

- **结论**：目录用 `docs/源/`，两份原始文档保留中文名（`工程方案.md`、`项目介绍.docx`）。
- **理由**：词包 P0–P12 全部按 `docs/源/工程方案.md` 这个路径引用，改名会让后续所有 prompt 失效。
- **放弃**：改成 ASCII（`docs/source/design.md`）——路径更干净，但会打断已有词包。
- **影响**：`bootstrap.ps1` 用码点拼中文路径，保持脚本纯 ASCII，避免 PowerShell 5.1 把 BOM-less UTF-8 当 ANSI 解码。
- 2026-10-25 · 生效

## D-006 数据目录三分：`raw` / `work` / `selected`

- **结论**：`data/raw/`（上游原始，只读）、`data/work/`（清洗中间产物）、`data/selected/`（实际用到的文件快照 + sha256 + 抓取日期）。
- **理由**：上游仓库会更新。答辩时被问「数据为什么和昨天不一样」是灾难；快照 5 分钟的成本能省一整晚排查。
- **放弃**：直接引用 `data/upstream/`——它是可变的工作副本，不是证据。
- **影响**：`raw/`、`upstream/` 不进 git；`selected/` 的清单表格进 `docs/01-data-inventory.md`。
- 2026-10-25 · 生效

## D-007 属性 `sort_order` 自建

- **结论**：19 条属性的固定顺序（水火草地萌…）由 `db/seed/type_order.sql` 定义，作为唯一来源。
- **理由**：源数据只有属性集合，没有顺序；而「组内按固定顺序排」是产品规则，也是分层排序的实现依赖。
- **放弃**：按属性名字典序 / 按 id 升序——两者都与参考产品展示顺序不符，且无法解释。
- **影响**：`sprite` 分层排序的第三排序键直接取 `type.sort_order`；改顺序只改这一个文件。
- 2026-10-25 · 生效
