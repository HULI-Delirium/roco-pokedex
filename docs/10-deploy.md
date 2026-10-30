# 10 · 发布与部署

> 目标：一个域名、一个端口、一个进程同时提供网页和 API。
> 前端构建产物由 FastAPI 托管（`backend/app/main.py` 末尾的 SPA 回退），
> 不再需要 Nginx 单独放静态文件，也不会有 CORS 问题。

## 1. 本机生产模式（验证发布形态）

```bash
cd frontend && npm ci && npm run build      # 产物 frontend/dist（已被 .gitignore）
cd ..
py -3.12 -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

打开 `http://127.0.0.1:8000`：

| 路径 | 期望 |
|---|---|
| `/` | 图鉴首页 |
| `/sprites/3014` | 详情页（history 路由直接刷新也正常） |
| `/api/sprites?limit=1` | JSON |
| `/api/nope` | 404 + JSON 错误体（不会被 SPA 回退吞掉） |
| `/health` | `{"status":"ok","db":"ok",...}` |

已实测截图：`docs/screens/08-prod-home.png`。

注意：

- `frontend/dist` 不存在时，FastAPI 仍然只提供 API，前端 404 —— 先 build 再起服务。
- 局域网演示把 `--host 0.0.0.0`，别人访问 `http://<你的内网IP>:8000`；Windows 防火墙要放行 8000。
- 发布前把 `.env` 的 `ROCO_ENV` 改成 `prod`，数据库密码换成强密码。

## 1b. 局域网演示（当前采用）

不买服务器/域名，让同一 Wi-Fi 下的手机、平板、别的电脑直接打开。

### 一键启动

双击仓库根目录的 **`start_web.bat`**。窗口里会依次打印：

1. Python 3.12 与后端依赖（缺了自动 `pip install`）
2. 数据库连接 + `sprite=1057 visible=605` 行数
3. `frontend/dist` 是否存在、是否比 `frontend/src` 旧（需要时自动 `npm run build`）
4. 端口 8000 是否被占用（同服务在跑就直接复用；别的进程则提示）
5. 本机/局域网地址、自动刷新 `docs/lan-qr.png`、打开浏览器、前台启动 uvicorn

给 bat 传参即可调试：

```bat
start_web.bat -Port 8001      :: 换端口
start_web.bat -Restart        :: 强制重启旧进程
start_web.bat -NoBrowser      :: 不自动开浏览器
start_web.bat -SkipBuild      :: 跳过源码时间戳检查
```

真正的逻辑在 `tools/serve_lan.ps1`（可读、可改）；关闭窗口或 Ctrl+C 即停止，日志就是窗口输出。

手动等价命令：

```powershell
cd frontend ; npm run build ; cd ..
py -3.12 -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

### 手机访问

1. 手机与电脑连**同一个 Wi-Fi**（访客网络/AP 隔离会互相看不见）。
2. 电脑上 `ipconfig` 找「IPv4 地址」，例如 `10.135.131.163`。
3. 手机浏览器打开 `http://10.135.131.163:8000`，或扫 `docs/lan-qr.png`。

当前二维码对应的就是 `http://10.135.131.163:8000`；IP 变了重新生成：

```powershell
py -3.12 -c "import segno; segno.make('http://新IP:8000').save('docs/lan-qr.png', scale=12, border=3)"
```

### 打不开时（按顺序排查）

| 检查 | 做法 |
|---|---|
| 服务在跑 | 电脑浏览器开 `http://127.0.0.1:8000` |
| 手机和电脑同网段 | 手机 Wi-Fi 详情里看 IP 前三段是否一致 |
| Windows 防火墙 | **管理员** PowerShell 执行下面命令，或首次启动时在弹窗点“允许访问” |
| 网络位置 | 设置 → 网络 → 属性，改成「专用网络」；「公用网络」默认禁止入站 |

```powershell
New-NetFirewallRule -DisplayName "Roco 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private
```

### 这个模式的边界

- 电脑关机/休眠、脚本窗口关掉，网页就停。
- 路由器 DHCP 可能换 IP；想固定就在路由器里给这台电脑做「地址保留」。
- 只能在局域网内访问，外网打不开；要公网再走第 2 节。
- 没有 HTTPS；局域网演示够用，公网必须配证书。

## 2. 公网部署（推荐：轻量云服务器 + Caddy）

### 2.1 机器与系统

- 1 核 2G 起（Ubuntu 24.04），2 核 2G 更稳；课程演示 1C1G 也能跑。
- 安全组/防火墙只开 **22 / 80 / 443**；MySQL 只监听 `127.0.0.1`，不要对公网开 3306。

### 2.2 一次性安装

```bash
sudo apt update && sudo apt install -y python3.12 python3.12-venv mysql-server git caddy
sudo mysql -e "CREATE DATABASE roco CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
sudo mysql -e "CREATE USER 'roco'@'127.0.0.1' IDENTIFIED BY '换成强密码'; GRANT ALL ON roco.* TO 'roco'@'127.0.0.1';"
```

### 2.3 传代码与数据

```bash
sudo mkdir -p /opt/roco-pokedex && sudo chown $USER /opt/roco-pokedex
git clone <你的仓库> /opt/roco-pokedex     # 或 rsync/scp
cd /opt/roco-pokedex
```

**数据有两条路**：

| 方式 | 命令 | 适用 |
|---|---|---|
| A. 服务器重新导入 | 把 `data/upstream/public/` 传上去，再跑 `db/schema.sql`、`db/seed/type_order.sql`、`tools/import_all.py` | 有原始数据、想要可重复构建 |
| B. 本地导出恢复 | 本地 `mysqldump -u roco -p --single-transaction roco > roco.sql`，上传后 `mysql -u roco -p roco < roco.sql` | 最快，服务器不用装 Node 跑导入 |

`data/upstream/` 与 `.env` 都在 `.gitignore` 里，**不会随 git clone 过去**，必须单独传或走方式 B。

### 2.4 装依赖、建库、构建前端

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt

cp .env.example .env && nano .env          # 改密码、ROCO_ENV=prod
mysql -u roco -p roco < db/schema.sql
mysql -u roco -p roco < db/seed/type_order.sql
.venv/bin/python -X utf8 tools/import_all.py      # 方式 B 可跳过
.venv/bin/python -X utf8 tools/dbcheck.py         # 必须全绿

cd frontend && npm ci && npm run build && cd ..
```

### 2.5 常驻进程

```bash
sudo cp deploy/roco.service /etc/systemd/system/
sudo useradd -r -s /usr/sbin/nologin roco 2>/dev/null || true
sudo chown -R roco:roco /opt/roco-pokedex
sudo systemctl daemon-reload && sudo systemctl enable --now roco
systemctl status roco --no-pager
curl -s localhost:8000/health
```

### 2.6 域名 + HTTPS

1. 域名 A 记录：`@` 与 `www` → 服务器公网 IP。
2. `deploy/Caddyfile` 改域名，拷到 `/etc/caddy/Caddyfile`，`sudo systemctl reload caddy`。
3. 首次访问自动签发证书；确认 `https://你的域名/health` 返回 `db: ok`。

不想用 Caddy：`deploy/nginx-roco.conf` + certbot，效果相同。

### 2.7 更新发布

```bash
cd /opt/roco-pokedex
git pull
.venv/bin/python -X utf8 tools/import_all.py     # 只有数据/overrides 变了才需要
cd frontend && npm ci && npm run build && cd ..
sudo systemctl restart roco
curl -s localhost:8000/health
```

## 3. 域名建议

2026-10-30 用 whois 实测（`whois.verisign-grs.com`）：

| 域名 | 状态 | 评价 |
|---|---|---|
| `roco-doogs.com` | 未注册 | 你提的名字，短、好记；但 `doogs` 容易被当成 `dogs` 拼错，也容易被读成“狗” |
| `roco-dex.com` | 未注册 | **推荐**：`dex` = 图鉴，含义直白，不容易拼错 |
| `rocodex.com` | 已注册 | 不能用 |
| `roco-pokedex.com` | 未注册 | 含义最清楚，但偏长 |

推荐组合：

- 主域名 `roco-dex.com`，同时注册 `roco-doogs.com` 做 301（Caddyfile 末尾有注释示例），防止别人抢注/拼错。
- 注册商：Cloudflare Registrar（按成本价、自带 DNS）、NameSilo、阿里云/腾讯云均可；`.com` 参考价 60–90 元/年。
- 想要 `.cn`：需实名认证，且**大陆服务器必须 ICP 备案**（个人备案约 1–3 周）；用香港/海外服务器可跳过备案，但速度略慢。
- 这是非官方粉丝站：页脚建议加“数据来自公开资料，与腾讯/《洛克王国》官方无关，非商业用途”，降低商标风险。

## 4. 上线检查清单

- [ ] `curl https://域名/health` → `db: "ok"`
- [ ] 四页可开：`/`、`/sprites/3014`、`/egg`、`/moves`
- [ ] 直接刷新 `/sprites/3014` 不 404（SPA 回退生效）
- [ ] 头像与 CSS/JS 200，`/portraits/*.webp` 的 Content-Type 是 `image/webp`
- [ ] `/api/nope` 返回 JSON 404，不是首页 HTML
- [ ] `.env` 权限 600，不在 git 里；MySQL 不对公网开放
- [ ] 每天备份：`mysqldump --single-transaction roco | gzip > /backup/roco-$(date +%F).sql.gz`
- [ ] 手机 4G 网络打开一次（验证不是只通内网）

## 5. 常见问题

| 现象 | 原因 / 处理 |
|---|---|
| 首页 404、`/api` 正常 | 没 build，或 `frontend/dist/index.html` 不存在 |
| 刷新详情页 404 | 反向代理没把请求转给 FastAPI；Caddy/Nginx 的 `location /` 要全量转发 |
| 图片裂开、控制台报 MIME | 旧版本缺 `image/webp` 映射；本项目 `main.py` 已 `mimetypes.add_type`，确认部署的是最新代码 |
| 502 Bad Gateway | `systemctl status roco`；看 `journalctl -u roco -n 100` |
| `db: "down"` | `.env` 的 `ROCO_DB_URL` 密码含特殊字符没 URL 编码；或 MySQL 没起 |
| 端口能通但域名打不开 | DNS 未生效 / 安全组没放行 80、443 |
| 中文乱码 | 建库必须是 `utf8mb4`；导入脚本已指定 charset，恢复 dump 时加 `--default-character-set=utf8mb4` |

## 6. 临时分享（没有服务器时）

本机起生产模式后，用隧道工具映射出去（关机即失效，只适合临时演示）：

```bash
# Cloudflare 快速隧道（无需账号，给出随机 https 地址）
cloudflared tunnel --url http://127.0.0.1:8000

# 或 ngrok
ngrok http 8000
```

仅演示用：接口无鉴权、无限流，不要把隧道地址长期公开。
