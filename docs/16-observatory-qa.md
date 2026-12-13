# 学院观星台与动效验收（2026-12-13）

本记录补充 [测试计划](06-test-plan.md)。本轮包含阶段 0 的快照与数据库核验、阶段 1 的场景与交互。数据和查询计划见 [基线 §6](00-facts.md#6-第二阶段首个里程碑基线2026-12-13)。未运行建表或重导脚本。开发数据库只读，pytest 使用独立测试库。

## 1. 本地复现

在项目根目录运行，要求本地测试库可用，Edge 已安装，开发站 5173、后端 8000 已启动。本机 Playwright 由虚拟环境下的 ui-deps 提供。

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest backend/tests -q
.\.venv\Scripts\python.exe -X utf8 tools/dbcheck.py --db roco
.\.venv\Scripts\python.exe -X utf8 tools/check_orm.py --db roco
.\.venv\Scripts\python.exe -X utf8 tools/check_analysis_baseline.py --explain
npm.cmd --prefix frontend run build
$repo = (Get-Location).Path
$env:PYTHONPATH = Join-Path $repo '.venv\ui-deps'
foreach ($port in 5173,8000) {
    $env:ROCO_BASE = "http://127.0.0.1:$port"
    $env:ROCO_SHOTS = ".venv/phase0/$port"
    .\.venv\Scripts\python.exe -X utf8 tools/ui_observatory.py
}
New-Item -ItemType Directory -Path '.venv\ui-smoke' -Force | Out-Null
Push-Location '.venv\ui-smoke'
try {
    & "$repo\.venv\Scripts\python.exe" -X utf8 "$repo\tools\ui_test.py"
} finally {
    Pop-Location
}
git diff --stat
git status --short --branch --untracked-files=all
```

## 2. 实测与遗留

| 检查 | 结果 |
|---|---|
| pytest | 40 通过，1 条 StarletteDeprecationWarning |
| dbcheck | 9 项约束、7 项孤儿检查均为 0 处异常，三蛋回归 3/3。蛋区间 QC 合格 180、可疑 39 |
| ORM | 8 表 59 列，1 处已有差异。数据库包含 sprite.random_egg_ok，ORM 缺少映射 |
| 分析基线 | 原始属性 SHA-256、18 个映射及 324 个候选关系通过，4 组聚合断言通过 |
| Vite | 生产构建通过。研究室 JS、CSS、插画按需加载 |
| 原 UI 脚本 | 改动前后均 7/9。默认随机蛋返回嘟嘟煲、四条假设，旧断言期望阿米亚特、三条假设 |
| 手动指定蛋 | `/egg?mode=known&sid=3014&w=19.618&h=33` 返回 49.093 kg。姓名输入存在 kw 与 keyword 不一致的风险，曾误选 3001，保留待单独处理 |
| 新 UI 脚本 | 图鉴与研究室各 15 档宽度，含 320、360、390、768、1280、1440、1920。检查 24 张卡、桌面六列、手机两列、手机触控、浏览器返回、开场与重播、风铃和星门、懒加载、无 HTTP 错误 |
| 会话专项 | 曾复现切换减少动效偏好后立即刷新偶发丢失演示状态。将媒体偏好与会话写入分离后，在 8000 端口连续 20 次快速刷新通过 |
| 额外浏览器检查 | 10 个场景各 7 档宽度无页面横向溢出。605 只已实装精灵有 16 只使用缺图徽章。偷袭名单共 121 条 |

## 3. 人工验收路线

1. 打开图鉴，风铃开启时点击研究室，再点初始伙伴。双环应从入口展开，按后退收回，顶部导航始终可点。
2. 点击「演示」，等开场结束，切换到蛋反解和技能页。桌面导航可重播或退出，手机使用金色菜单。切换明牌蛋时仅有局部金光。
3. 关闭风铃，验证环境和星门停止。系统开启减少动态效果时使用独立偏好。切换其他标签页再回来，开场不会自行重播。
4. 研究室三个主题为真实样本预览。四项分析功能分别留给后续阶段，未核实克制倍率保持关闭。
