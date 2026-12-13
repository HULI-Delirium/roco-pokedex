# 数据维护手册（人工补丁与版本同步）

> 面向"上游快照之外的修正"：进化条件、种族值、学习面、新增精灵。
> 原则：**数据库是派生物，可随时重建；人工数据只写在 `data/overrides/*.csv`**。

## 1. 数据分级（写进答辩）

| 级别 | 来源 | 落点 | 可追溯方式 |
|---|---|---|---|
| L1 上游 | `aoe-top/rocom.aoe.top@4f685ac` | `data/upstream` + `data/selected` 快照 | `docs/selected-sha256.csv` |
| L2 整理规则 | 本项目（如进化去材料、显示名拼接） | `tools/import_all.py` | `DECISIONS` D-015 / D-021 |
| L3 人工补丁 | 游戏内实测 / BWIKI / 官方公告 | `data/overrides/*.csv` | 每行 `source` + `recorded_at` |

## 2. 日常修正：改 CSV，不改库

1. 先查库确认目标 id：
   ```sql
   SELECT id, display_name FROM sprite WHERE display_name = '多菇丁';
   SELECT e.to_sprite_id, s.display_name, e.evolve_condition
   FROM evolution e JOIN sprite s ON s.id = e.to_sprite_id WHERE s.display_name = '多菇丁';
   ```
2. 在 `data/overrides/` 对应文件里加一行（示例见 `data/overrides/README.md`）。
3. 重跑导入：
   ```powershell
   py -3.12 -X utf8 tools/import_all.py
   py -3.12 -X utf8 tools/dbcheck.py
   ```
4. 覆盖层行数会打印在导入输出里；失败则整批回滚，库里保持上一次成功状态。

## 3. 四类常见操作

### 3.0 批量改写措辞（正则规则）
- `evolution_rule.csv`：`pattern,replacement`，对整列 `evolve_condition` 做 `REGEXP_REPLACE`，先于单条覆盖执行。
- 例：把"需激活第 X 条进化分支"统一改成"突破 X 次"：
  ```csv
  需激活第 ([0-9]+) 条进化分支,突破 $1 次,游戏内实测,2026-10-30
  ```
- 回溯引用用 `$1`；规则只对匹配的行生效，没匹配的行不动。

### 3.1 补充/修正进化条件
- `evolution_override.csv`：`mode=replace`（整条换）、`append`（追加）、`insert`（新增边）。
- 例：多菇丁（3379）正式服要求"等级 + 大世界下雨"：
  ```csv
  3378,3379,replace,等级达到 36 级；大世界下雨时,游戏内实测,2026-10-30
  ```
- 注意：当前上游快照没有天气类条件（全库仅 1 条含"雨"是技能名），这类补丁只能人工补。

### 3.2 同步版本更新的种族值 / 属性
- `sprite_patch.csv`，只填要改的列；`display_name` 会自动重算（若改了 `base_name`）。
- 身体的 `body_*` 同时是奖牌分母，改完记得看详情页的"大块头/小不点"阈值。
- **首领形态按前代分支命名**：同一基础名的首领形态若有多个前代分支（钻石蜗 6 只、棋契陛下 8 只，种族值各不相同），在 `sprite_patch.csv` 里补 `display_name`，格式 `基础名（前代 form_name）`；前代基础名不同时用 `基础名（前代 base_name·form_name）`（如 `棋契陛下（棋骑士·白子）`）；`source` 写"用户核对"或"按进化前排序推断"。例：`5001` → `钻石蜗（西瓜碧玺的样子）`。
- 分支边同样可能挤在同一父节点下（晶石蜗 3308 → 6 只钻石蜗、棋骑士 3551 → 8 只棋契陛下），用 `evolution_override.csv` 的 `mode=delete` 删旧边、`mode=insert`（`condition` 留空 → NULL）补正确父边；配对按「前代同 base_name 的形态、id 升序」或「同家族同深度」，导入后必查每个首领形态恰好 1 条父边。

### 3.3 同步技能学习面
- `sprite_move_patch.csv`：`add` / `remove`；`learn_method` 三选一（level/stone/pool）。
- `level` 必须带 `learn_level`，`stone`/`pool` 必须留空——CHECK 会拒绝不合法组合。

### 3.4 删除占位/重复精灵
- `sprite_delete.csv`：`sprite_id,force,source,recorded_at`；默认只删 `stat_total=0`，`force=1` 才删有数据的。
- 连带清 `sprite_move` / `evolution`（双向）/ `sprite_egg_range` / `egg_case`。
- 注意：**同名最终形态可能是不同实体**（不同分支进化的种族值不同），不要按名字合并，只删 0 数据占位。

### 3.5 新增精灵
1. 若带新技能 → `move_new.csv`；
2. `sprite_new.csv` 一行（`family_name` 不存在会自动建家族）；
3. 学习面 → `sprite_move_patch.csv`；
4. 蛋区间（如可孵） → `egg_range_patch.csv`；
5. 头像 → `frontend/public/portraits/<slug>.webp`（缺图自动回退）；
6. 重跑导入 + `dbcheck` + 前端刷新。

## 4. 上游版本整体更新

上游仓库会更新（当前 `4f685ac`，2026-05-25）：

```powershell
cd data\upstream
git pull --ff-only
git log -1 --format="%h %ci"          # 记下新 commit
cd ..\..

# 1) 更新快照（D-006）
Copy-Item data\upstream\public\data\BinData\*.json data\selected\ -Force
Get-FileHash data\selected\*.json -Algorithm SHA256 |
  Select-Object @{n='file';e={Split-Path $_.Path -Leaf}},Hash |
  Export-Csv docs\selected-sha256.csv -NoTypeInformation -Encoding utf8

# 2) 重建 + 自检
py -3.12 -X utf8 tools\import_all.py
py -3.12 -X utf8 tools\dbcheck.py
py -3.12 -X utf8 -m pytest backend/tests -q
```

更新后要做三件事：

1. **核对覆盖层是否仍适用**：上游可能已把某条人工修正吸收（重复追加会变"条件；条件"），或改了 id。逐条看 `data/overrides/*.csv`，确认后删除已吸收的行。
2. **更新数字**：导入报告、数据字典的行数、`README` 里的 1065/613、`docs/01-data-inventory.md` 的 commit。
3. **刷新截图**：`docs/screens/` 里的四页 + 「选第 3 个属性」。

## 5. 校验清单（每次改完）

- [ ] `import_all.py` 打印的覆盖层行数符合预期（不是 0）
- [ ] `dbcheck.py`：9 条断言、7 条外键全 0，三蛋回归仍 big
- [ ] `pytest backend/tests -q` 全绿
- [ ] 详情页/列表页抽查目标精灵
- [ ] 若行数变了，同步 `docs/import-report.md` 与 `docs/06-test-plan.md` 的三方对账

## 6. 不要做的事

- 不要 `UPDATE sprite SET ...` 手工改库——下次导入就没了；
- 不要改 `data/upstream`（它是上游工作副本）；
- 不要在 CSV 里编造数据：没有来源就留空并在 `source` 写"待核实"，不要写"官方"。

## 7. 已有库升级与规则版本维护

首次初始化仅在确认全新空库时使用完整 db/schema.sql 和原有 type_order 种子、导入流程。在已经使用的数据库中，禁止执行带 DROP 的建表脚本或全量重导。开发库与测试库均使用下列增量流程。无 --apply 只列出计划。

```powershell
foreach ($db in 'roco_test','roco') {
    .\.venv\Scripts\python.exe -X utf8 tools/upgrade_analysis.py --db $db
    if ($LASTEXITCODE -ne 0) { throw "检查失败 $db" }
    .\.venv\Scripts\python.exe -X utf8 tools/upgrade_analysis.py --db $db --apply
    if ($LASTEXITCODE -ne 0) { throw "升级失败 $db" }
}
.\.venv\Scripts\python.exe -X utf8 tools/import_type_rules.py --db roco
.\.venv\Scripts\python.exe -X utf8 tools/dbcheck.py --db roco
```

upgrade_analysis 仅从 db/schema.sql 读取白名单的 CREATE 语句，核对已有对象的类别和列名顺序。不会替换任何已有对象。MySQL DDL 会隐式提交，失败后应检查已创建对象，修复原因后重跑。测试库保持空业务表，测试脚本自行创建事务内数据。

候选导入锁定 4f685ac 的 SHA-256，仅向新版本写入 324 条有向关系，按攻击和防守逐格对账。重复运行保留现有状态。完整性或哈希异常时回滚。当前只导入 pending，开发库没有可用倍率。

### 核验与发布边界

1. 收集与目标正式服对应的版本号、游戏内表或可复核实测来源，核对单属性 324 格、六类合成情况及特殊技能 ID。社区资料见 [事实 §6.3](00-facts.md)。
2. 如果来源变化，建立新版本标签和摘要。按新证据校验新的候选数据，保留历史版本。不要把旧快照的日期写成正式服核验日期。
3. 先在隔离库验证所有 3,078 种组合和主副互换，再检查候选证据。只有经团队确认的版本才可在同一事务中停用旧版本并写入新版本来源、核验日期与 verified 状态。唯一索引阻止两个版本同时生效。正式服务无发布接口，本次没有启用候选版本。
4. 若检测到缺格、日期异常或无已核验版本，接口返回空分析和说明。校验通过前保持关闭。

5. 定性星盘的快照固定为 4f685ac。若更新课设数据，先核对源文件摘要、名字和 ID 映射、全部 324 格，再同步调整导入脚本、快照 SQL、来源链接、日期和有序关系摘要。关系摘要以攻击 ID、守方 ID 升序，将克制、中性、抵抗分别编码为字符 2、1、0，直接拼接后计算 SHA-256。正式倍率仍按上述步骤独立核验。
