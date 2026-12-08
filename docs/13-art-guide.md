# 美术与头像优化指南

> 面向：负责头像、插画、UI 视觉的组员。
> 不需要数据库、不需要 Python；只要浏览器 + 图片工具。
> 规则冲突时以用户当轮指令和 `AGENTS.md` 为准。

## 1. 现在有什么

| 资产 | 位置 | 数量 / 规格 |
|---|---|---|
| 精灵头像 | `frontend/public/portraits/*.webp` | 621 张，256×256，WebP，RGBA，约 7.4 MB |
| 头像清单 | `frontend/public/portraits/manifest.json` | `{count, slugs[]}`，前端/脚本共用 |
| 头像源图 | `data/upstream/public/assets/webp/friends/JL_<slug>.webp`（不进 git） | 上游原图 |
| 属性色 | `frontend/src/typeColors.js` | 18 种属性各一色 |
| 设计 token | `frontend/src/style.css` 的 `:root` | 背景/面板/描边/强调/大块头/小不点等 |
| 页面截图 | `docs/screens/*.png` | 当前视觉基线 |

已实装精灵 605 只，绝大多数有头像；个别缺失时前端自动回退成「首字 + 属性色块」（`components/Portrait.vue`），
所以**缺图不会白屏**，但会明显拉低观感，优先补齐。

## 2. 硬性规格

| 项 | 要求 |
|---|---|
| 格式 | `.webp`（不要 png/jpg 改后缀） |
| 尺寸 | 最长边 ≤ 256 px；正方形 256×256 最佳 |
| 通道 | RGBA，背景透明；不要加白底/黑底方块 |
| 质量 | WebP quality ≈ 80；单张建议 < 80 KB |
| 构图 | 角色居中、四周留 8–12% 安全边，避免贴边被圆角裁切 |
| 文件名 | 只能是小写英文 slug，**与 `sprite.name` 完全一致** |

批量压缩参考（有 Python 时）：

```powershell
py -3.12 -X utf8 tools/fetch_portraits.py
```

它会把上游 `JL_<slug>.webp` 转成 256 px、q80，并重写 `manifest.json`；已存在且更新的文件会跳过。

## 3. 命名规则（最容易错的地方）

头像 URL 由前端直接拼：`/portraits/${slug}.webp`，`slug` 就是精灵的英文名。

| 情况 | 规则 | 例子 |
|---|---|---|
| 基础形态 | 直接用英文名 | `amiyate.webp`（阿米亚特） |
| 地区/季节形态 | `基础名_形态` | `diudu_shamo.webp`（丢丢·沙漠）、`dongyuque_chun.webp`（冬羽雀·春天） |
| 首领形态 | `基础名_shouling` | `huoshen_shouling.webp`（火神·首领） |
| 异色 | `基础名_yise` | `amiyate_yise.webp` |
| 多段后缀 | 按数据里的实际 slug，不要自创 | `jingshiwo_yidi1.webp` … `_yidi5` |

**不要改名、不要改大小写、不要加中文**：前端按数据库里的 `sprite.name` 找图，改名等于 404。
不确定某只精灵的 slug：在站点详情页看 URL（`/sprites/<id>`），或查 `manifest.json`，或问数据组。

## 4. 改一张已有头像

1. 替换 `frontend/public/portraits/<slug>.webp`（同名覆盖）。
2. 开发模式（`npm run dev`）刷新即可看到；生产模式需要重新 `npm run build`。
3. 自检：

```powershell
py -3.12 -X utf8 tools/check_portraits.py
```

4. 提交：

```powershell
git add frontend/public/portraits/<slug>.webp
git commit -m "art 重绘 <精灵名> 头像"
```

## 5. 新增一张头像

前提：这只精灵/形态已经在数据库里（有 `sprite.name`），否则前端根本不会请求这张图。

1. 拿到或画好 256×256 透明底图。
2. 按 §3 命名，放进 `frontend/public/portraits/`。
3. 把 slug 加进 `manifest.json` 的 `slugs` 数组并更新 `count`（或重跑 `tools/fetch_portraits.py` 自动重建）。
4. 在预览页确认能加载（见 §6），再提交。

如果是**新精灵/新形态**，需要数据组先加 `sprite` 行（`data/overrides/sprite_new.csv` 或导入逻辑），
美术侧只负责图，两边在同一个 PR 里对齐 slug。

## 6. 不装数据库也能预览

仓库自带一个零依赖的头像墙页面：

```powershell
py -3.12 -m http.server 8080 --directory frontend/public/portraits
```

打开 `http://127.0.0.1:8080/preview.html`：网格展示全部头像，可按 slug 过滤，标出加载失败的文件。
它只读 `manifest.json` 和同目录图片，不需要后端、不需要 MySQL。

## 7. UI 视觉规范（改样式时看）

设计 token（`frontend/src/style.css`）：

| 变量 | 用途 | 当前值 |
|---|---|---|
| `--bg` | 页面底色 | `#0e1120` |
| `--panel` / `--panel-2` | 卡片 / 次级块 | `#171b2e` / `#1f2440` |
| `--line` | 描边、分隔线 | `#2a3150` |
| `--text` / `--muted` | 主文字 / 次要文字 | `#e9ecf8` / `#98a0bd` |
| `--accent` | 链接、主按钮 | `#6ea8fe` |
| `--big` / `--small` | 大块头 / 小不点 | `#ffd166` / `#7bdff2` |
| `--ok` / `--warn` | 成功 / 警告 | `#63d297` / `#ff8a65` |
| `--radius` / `--max` | 圆角 / 内容最大宽 | `12px` / `1240px` |

约定：

- 属性色只在「属性 chip / 类型点」上用，不要拿属性色做大面积背景。
- 正文对比度至少 4.5:1；`--muted` 只用于次要说明。
- 卡片圆角、内边距、边界层次跟现有页面一致；新增页面先复用 `.panel`、`.chip`、`.badge`。
- 中文字体栈已固定为 `"Segoe UI", "Microsoft YaHei", system-ui`，不要引入 Web Font（离线演示会掉字体）。
- 动画克制：只做 hover/展开过渡，不做自动轮播。

## 8. 验收清单（提交前逐条过）

- [ ] 文件是 `.webp`，RGBA，最长边 ≤ 256
- [ ] 文件名与 slug 完全一致（小写、下划线、无空格）
- [ ] 透明背景，无白边/黑边/残影
- [ ] 单张 < 80 KB，整包增量 < 1 MB
- [ ] `tools/check_portraits.py` 退出码 0
- [ ] `preview.html` 里能看到，且没有 404
- [ ] 生产模式重新 build 后页面正常（若改了 `src/`）
- [ ] 没有把上游原图、PSD、临时文件提交进 git

## 9. 版权与公开范围

- 头像/插画素材版权归**腾讯**，本项目仅用于《数据库系统原理》课程设计。
- 课程结束前仓库建议保持 **private**；不要公开部署、不要商用、不要二次分发素材包。
- 自己重绘的图可以在 PR 里注明「原创」，但仍需避免直接描摹官方素材用于公开传播。

---

有疑问先看 `docs/12-team-onboarding.md` 的常见问题；仍解决不了就在群里 @ 维护者，附上文件名和报错截图。
