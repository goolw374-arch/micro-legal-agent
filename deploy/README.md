# 部署：QMuse 前端 + VPS 后端

> 目标：QMuse 托管 `web/`，VPS 跑 FastAPI + OCR，前端通过 HTTPS 调后端。

---

## 0. 需要准备

- 一台国内 VPS（Ubuntu 22.04/24.04，2C2G 起）；
- 一个域名（建议 `api.你的域名.com`）；
- QMuse 账号（`qmuse login`）；
- DeepSeek API Key。

---

## 1. VPS 后端

### 1.1 目录

```bash
sudo mkdir -p /opt/anjuqian
sudo chown -R $USER:$USER /opt/anjuqian
# 把项目拷到 /opt/anjuqian（rsync / scp / git 均可）
```

### 1.2 Python 环境

```bash
cd /opt/anjuqian
python3.12 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install fastapi 'uvicorn[standard]' python-multipart pypdf
```

### 1.3 OCR 环境（Linux）

```bash
cd /opt/anjuqian
python3.12 -m venv .venv-ocr
.venv-ocr/bin/pip install rapidocr onnxruntime
```

> Windows 本地是 `.venv-ocr/Scripts/python.exe`；Linux 是 `.venv-ocr/bin/python`。
> 后端会按操作系统自动选；也可以用 `OCR_PYTHON=/path/to/python` 覆盖。

### 1.3.1 语义向量（可选，但推荐）

```bash
# 后端 venv 里加 fastembed
.venv/bin/pip install fastembed

# 生成/拷贝 1560×512 的法条向量
# 服务器能访问 hf-mirror 时：
HF_ENDPOINT=https://hf-mirror.com HF_HUB_DISABLE_XET=1 \
  .venv/bin/python scripts/build_law_vectors.py

# 或者本地生成后把 data/laws/embeddings/ 一起拷到服务器
```

`.env` 里加：

```ini
HF_ENDPOINT=https://hf-mirror.com
HF_HUB_DISABLE_XET=1
```

> 没装 fastembed / 没生成向量也不会崩：自动退回 TF-IDF/BM25。
> 后端用 `.venv/bin/uvicorn` 启动即可；OCR 仍用 `.venv-ocr` 子进程。

### 1.4 生产 `.env`

在 `/opt/anjuqian/.env`：

```ini
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=sk-...
LLM_MODEL=deepseek-chat
LLM_TEMPERATURE=0
LLM_TIMEOUT=60
LLM_MAX_RETRIES=2
OCR_ENGINE=rapidocr
ALLOWED_ORIGINS=https://<qmuse-应用域名>
APP_ENV=prod
APP_BASE_URL=https://api.你的域名.com
```

> `ALLOWED_ORIGINS` 填 QMuse 控制台显示的公网域名；多个用逗号分隔。
> 开发期可以保留 `*`，上线必须改。

### 1.5 systemd

```bash
sudo cp deploy/anjuqian.service /etc/systemd/system/anjuqian.service
sudo systemctl daemon-reload
sudo systemctl enable --now anjuqian
sudo systemctl status anjuqian
```

### 1.6 Nginx + HTTPS

```bash
sudo cp deploy/nginx.conf /etc/nginx/sites-available/anjuqian
sudo ln -s /etc/nginx/sites-available/anjuqian /etc/nginx/sites-enabled/anjuqian
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d api.你的域名.com
```

### 1.7 冒烟测试

```bash
curl https://api.你的域名.com/api/health
curl -F "file=@/opt/anjuqian/data/samples/private/contracts/c001_gz_1page/page_01.jpg" \
  https://api.你的域名.com/api/ocr
```

---

## 2. 前端：构建 + QMuse 导入

### 2.1 本地构建

```powershell
cd web
npm install
npm run build
```

### 2.2 登录 QMuse

```powershell
qmuse login
qmuse space list
qmuse space use <spaceId>
```

### 2.3 导入

```powershell
qmuse import ./web `
  --cloud-mode EXTERNAL `
  --public-config '{\"VITE_API_BASE\":\"https://api.你的域名.com\"}'
```

> `--public-config` 会注入前端公开配置，不要放 Key。
> QMuse 会按 `.gitignore` 排除 `node_modules`、`dist`、`.env*`。
> 首次导入会创建应用；之后在同一目录执行 `qmuse import .` 更新。

### 2.4 发布

```powershell
qmuse version list --app-id <appId>
qmuse deploy --version <versionId> --app-id <appId>
```

---

## 3. 验收清单

- [ ] `https://api.../api/health` 返回 `{"ok": true}`
- [ ] `/api/ocr` 上传图片返回文字
- [ ] `/api/review` 返回 score/findings
- [ ] QMuse 页面能打开
- [ ] QMuse 页面能上传图片、OCR、审查
- [ ] CORS 没报错（浏览器 Console）
- [ ] `.env` 不在 Git / 导入包里
- [ ] 姓名/电话/身份证不进报告

---

## 4. 常见问题

| 问题 | 处理 |
|---|---|
| `/api/ocr` 503 | VPS 没建 `.venv-ocr` 或没装 rapidocr |
| CORS 报错 | `ALLOWED_ORIGINS` 没加 QMuse 域名 |
| 前端请求 404 | `VITE_API_BASE` 没注入，或后端没起 |
| 上传 413 | Nginx `client_max_body_size` 调大 |
| OCR 很慢 | 首次加载模型；2C2G 约 5–15 秒/页 |
| PDF 422 | 扫描件没有文本层，先转 jpg/png |
