# 上传到 GitHub 操作步骤

## 一、要上传哪些（已在本地配置好，共 35 个文件、83 KB）

### 必须上传：程序本体

| 文件 | 作用 |
| --- | --- |
| `app.py` | Flask 主程序：路由、数据库、上传、登录 |
| `wsgi.py` | 生产环境入口（Cloudflare/服务器用） |
| `export_static.py` | 导出静态站到 `dist/` |
| `preview.py` | 静态站本地预览（模拟干净 URL） |
| `requirements.txt` / `requirements-server.txt` | 依赖清单（本地 / Linux 服务器） |
| `templates/` 下 20 个 HTML | 前台 10 个（含登录页）+ 后台 10 个页面模板 |
| `static/css/style.css` | 全站样式 |
| `static/js/filter.js` | 静态版的筛选逻辑 |
| `static/uploads/.gitkeep` | 只占位，保证目录结构存在 |

### 必须上传：文档与脚本

| 文件 | 作用 |
| --- | --- |
| `README.md` | 启动、操作、备份说明 |
| `部署说明.md` | Cloudflare Pages 上线流程 |
| `域名申请清单.md` | eu.org 域名申请逐字段说明 |
| `.gitignore` | 排除清单（关键） |
| `启动.bat` / `发布到Cloudflare.bat` | 一键启动 / 一键发布 |

### 绝对不要上传（`.gitignore` 已自动排除）

| 路径 | 原因 |
| --- | --- |
| `config.json` | 含 `secret_key` 和**管理员密码哈希**，传上去等于把后台钥匙公开 |
| `data/site.db` | 同一个密码哈希 + 全部活动数据；数据库属于"运行时数据" |
| `static/uploads/` 里的文件 | 学生名册、结项材料等，可能含个人信息，属隐私数据 |
| `dist/` | 发布产物，随时可由 `export_static.py` 重新生成 |
| `*.zip` / `预览截图/` / `*.log` | 打包文件、截图、日志，与代码无关且体积大 |

> 数据库不上传不等于丢数据：数据始终在本地 `data/site.db`，每周备份一次即可。
> 换电脑时把 `data/`、`static/uploads/`、`config.json` 三样单独拷过去。

---

## 二、本地已经做完了

我已经在这台机器上执行完毕：

```
git init                      # 建立本地仓库
git add -A                    # 按 .gitignore 暂存 35 个文件
git commit -m "初始化：社会实践与志愿者部网站…"
```

现在只差"推到 GitHub"这一步。

---

## 三、方式 A：网页建仓 + 命令行（推荐）

### 1. 建空仓库

1. 登录 `github.com` → 右上角 **+** → **New repository**
2. **Repository name**：`neuqzc-sheshibu-site`
3. Description：`资源与材料学院 社会实践与志愿者部官网（Flask + 静态导出）`
4. 选 **Public**（免费版 Cloudflare Pages 直接可用；选 Private 也行，授权时要勾选该仓库）
5. **不要**勾 `Add a README file`、`.gitignore`、`license`（仓库必须是空的，否则推送会冲突）
6. 点 **Create repository**，复制页面上的仓库地址

### 2. 关联并推送

在 PowerShell 里执行（把 `<你的用户名>` 换成 GitHub 用户名）：

```powershell
cd "C:\Users\Administrator\Doubao\chats\2026-12-11\new-chat-1\社会实践与志愿者部网站"
git remote add origin https://github.com/<你的用户名>/neuqzc-sheshibu-site.git
git branch -M main
git push -u origin main
```

### 3. 认证：用 Token，不是密码

GitHub 早已不支持账号密码推送，密码框要填 **Personal Access Token**：

1. GitHub 右上角头像 → **Settings** → 左侧最底 **Developer settings**
2. **Personal access tokens** → **Tokens (classic)** → **Generate new token (classic)**
3. Note 填 `zyz-site`，Expiration 选 90 days
4. 勾选 **`repo`**（整块勾上）
5. **Generate token** → 复制 `ghp_` 开头的那串（只显示一次，先粘到记事本）
6. 回到终端，用户名填 GitHub 用户名，密码粘贴 token

---

## 四、方式 B：GitHub Desktop（不想敲命令）

1. 下载安装 `desktop.github.com`
2. 登录 GitHub 账号
3. **File → Add local repository** → 选 `社会实践与志愿者部网站` 文件夹
4. 右上角 **Publish repository** → 取消勾 `Keep this code private`（想公开的话）→ Publish

图形化界面会自己处理认证，不需要 token。

---

## 五、方式 C：SSH（配一次，以后免密）

```powershell
ssh-keygen -t ed25519 -C "你的邮箱"     # 一路回车
Get-Content $env:USERPROFILE\.ssh\id_ed25519.pub | Set-Clipboard
```

把复制的内容粘贴到 GitHub → **Settings → SSH and GPG keys → New SSH key**，然后：

```powershell
git remote add origin git@github.com:<你的用户名>/neuqzc-sheshibu-site.git
git push -u origin main
```

---

## 六、常见报错怎么处理

| 报错 | 原因 | 解决 |
| --- | --- | --- |
| `Authentication failed` | 密码框填了账号密码 | 改用 Personal Access Token |
| `remote origin already exists` | 之前加过地址 | `git remote set-url origin 新地址` |
| `rejected ... fetch first` | 远端有提交（建仓时勾了 README） | `git pull --rebase origin main` 后重新 push |
| 文件名显示 `\346\226\207...` | Git 默认转义中文 | `git config --global core.quotepath false`（已设好） |
| `file is 105.00 MB; exceeds GitHub's limit` | 单文件超 100 MB | 别把视频、整届材料压缩包放仓库，走网盘外链 |

---

## 七、以后每次改完代码

```powershell
git add -A
git commit -m "更新：新增 3 条志愿活动记录"
git push
```

---

## 八、可选：让 Cloudflare Pages 跟着 GitHub 自动发布

想让"一 push 就上线"，就把静态产物也提交上去：

1. 打开 `.gitignore`，删掉 `dist/` 这一行
2. `python export_static.py` → `git add -A` → `git commit -m "发布静态站"` → `git push`
3. Cloudflare Pages → 该项目 → **Settings → Build & deployments**：
   - Framework preset：`None`
   - Build command：**留空**
   - Build output directory：`dist`
4. 之后每次 push，Cloudflare 自动重新部署

不想这么折腾就保持现状：GitHub 只存代码，发布仍用拖拽 zip。
