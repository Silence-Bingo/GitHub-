# GitFast 用户手册

> **版本：1.0.0** | **平台：Windows 10/11** | **许可证：MIT**

---

## 目录

1. [简介](#简介)
2. [系统要求](#系统要求)
3. [安装与运行](#安装与运行)
4. [快速上手](#快速上手)
5. [功能详解](#功能详解)
6. [安全机制](#安全机制)
7. [常见问题](#常见问题)
8. [技术原理](#技术原理)
9. [卸载与清理](#卸载与清理)
10. [反馈与支持](#反馈与支持)

---

## 简介

GitFast 是一款轻量级 GitHub 加速工具，通过智能修改 Windows hosts 文件，为 GitHub 全家桶提供极速访问体验。

**核心特性：**

- ⚡ **一键加速** — 点击按钮即可加速 13 个 GitHub 核心域名
- ⏹ **一键停止** — 随时停止，自动恢复 hosts 文件
- 🔍 **智能测速** — 异步并发测试多个 CDN 节点，自动选择延迟最低的 IP
- 💾 **安全备份** — 修改前自动备份 hosts，支持一键还原
- 🧹 **自动清理** — 退出时自动清除加速记录
- 💾 **IP 缓存** — 24 小时本地缓存，减少重复网络请求

---

## 系统要求

| 项目 | 要求 |
|------|------|
| 操作系统 | Windows 10 / Windows 11 |
| 权限 | **管理员权限**（修改 hosts 文件需要） |
| 网络 | 需联网获取 IP 数据（首次使用） |
| 磁盘空间 | < 50 MB（含缓存和备份） |
| Python（开发模式） | Python 3.8+ |

---

## 安装与运行

### 方式一：运行预编译程序（推荐）

1. 从 [GitHub Releases](https://github.com/user/gitfast/releases) 下载最新版 `GitFast.exe`
2. **右键** `GitFast.exe` → **以管理员身份运行**
3. 程序会自动请求管理员权限（UAC 弹窗）

### 方式二：从源码运行

```bash
# 1. 克隆仓库
git clone https://github.com/user/gitfast.git
cd gitfast

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行（需要管理员权限）
python run.py
```

### 方式三：自行打包

```bash
# 安装依赖（含打包工具）
pip install -r requirements.txt

# 打包
python build.py

# 输出文件：dist/GitFast.exe
```

> **注意：** 管理员权限是必须的，因为程序需要修改 `C:\Windows\System32\drivers\etc\hosts` 文件。未以管理员运行时，程序会自动尝试提权启动。

---

## 快速上手

### 启动加速

1. 以管理员身份启动 GitFast
2. 点击界面中央的 **🚀 开始加速** 按钮
3. 程序会自动执行以下步骤：
   - 备份当前 hosts 文件
   - 从多个在线源获取 GitHub 快速 IP
   - 异步并发测速，选择每个域名延迟最低的 IP
   - 将最优 IP 写入 hosts 文件
   - 刷新 DNS 缓存
4. 完成后界面显示绿色 **● 加速中** 状态

### 停止加速

1. 点击 **⏹ 停止加速** 按钮
2. 程序自动清除 hosts 中的加速记录并刷新 DNS
3. 界面恢复红色 **● 未加速** 状态

### 退出程序

关闭窗口时，如果加速仍在运行，程序会询问：
- **是** — 停止加速并恢复 hosts 后退出
- **否** — 保持加速状态直接退出
- **取消** — 不退出

---

## 功能详解

### 智能测速

GitFast 使用 asyncio 异步并发测速技术：

1. **IP 获取**：从 GitHub520、GitLab 等多个源获取各域名的候选 IP 列表
2. **24 小时缓存**：首次获取后缓存到本地（`%APPDATA%/GitFast/ip_cache.json`），有效期内直接使用缓存
3. **并发测速**：使用 asyncio + Semaphore（最大 50 并发），同时测试所有候选 IP 的 TCP 连接延迟
4. **选优策略**：对每个域名选择延迟最低的 IP，全部超时则使用备用 IP

测速参数：
- 单个连接超时：3 秒
- 最大并发数：50
- 缓存有效期：24 小时

### 加速的域名（共 13 个）

| 域名 | 用途 |
|------|------|
| `github.com` | GitHub 主站 |
| `github.global.ssl.fastly.net` | GitHub CDN |
| `assets-cdn.github.com` | 静态资源 CDN |
| `raw.githubusercontent.com` | 原始文件访问 |
| `gist.githubusercontent.com` | Gist 服务 |
| `cloud.githubusercontent.com` | 云存储 |
| `camo.githubusercontent.com` | 图片代理 |
| `favicons.githubusercontent.com` | 网站图标 |
| `desktop.githubusercontent.com` | Desktop 客户端资源 |
| `objects.githubusercontent.com` | 对象存储 |
| `github.githubassets.com` | GitHub 资源 |
| `raw.github.com` | 原始文件（备用） |
| `codeload.github.com` | 代码下载 |

### 备份管理

- **自动备份**：每次加速前自动备份 hosts 文件到 `%APPDATA%/GitFast/hosts_backup_<时间戳>`
- **查看备份**：点击底部 **📂 备份管理** 查看所有备份
- **一键还原**：选择任意备份文件进行还原

### IP 缓存

- 缓存位置：`%APPDATA%/GitFast/ip_cache.json`
- 有效期：24 小时
- 包含内容：所有域名的候选 IP 列表
- 过期后自动重新联网获取

---

## 安全机制

GitFast 采用多重安全措施保护系统：

### 1. 修改前自动备份

每次修改 hosts 文件前，自动备份原始文件。即使意外中断，也可通过备份管理还原。

### 2. 标记隔离

所有 GitFast 添加的 hosts 条目用专用标记包裹：

```
# >>> GitFast Accelerator START
# GitFast - GitHub Accelerator (自动更新于 2026-07-22 12:00:00)
# 请勿手动修改此区域

20.205.243.166    github.com
151.101.1.69      github.global.ssl.fastly.net
...

# <<< GitFast Accelerator END
```

- 标记保护：不会影响 hosts 文件中的其他条目
- 智能清理：停止加速时只移除标记内的内容
- 防重复：每次写入前先清除旧记录

### 3. 退出清理

关闭程序时可选择自动停止加速并恢复 hosts 文件。

### 4. 状态持久化

加速状态保存在 `%APPDATA%/GitFast/state.json`，重启程序后可自动恢复上次的加速状态。

---

## 常见问题

### Q: 启动时提示"需要管理员权限"怎么办？

**A:** 右键点击 `GitFast.exe` 或 `run.py` → 选择 **"以管理员身份运行"**。程序也会自动尝试通过 UAC 提权。

### Q: 加速后 GitHub 还是打不开？

**A:** 可能原因：
1. 所有候选 IP 都不可用 — 程序会使用备用 IP，但极端情况下可能全部超时
2. DNS 缓存未刷新 — 程序会自动执行 `ipconfig /flushdns`，也可手动刷新
3. 网络环境限制 — 某些网络可能封锁了特定 IP 段

### Q: 可以同时使用其他代理工具吗？

**A:** 可以。GitFast 仅修改 hosts 文件，不占用端口、不修改系统代理设置，与 VPN/代理工具互不冲突。

### Q: hosts 文件被其他工具修改了怎么办？

**A:** 使用备份管理功能（📂 备份管理）还原之前的 hosts 文件，或手动清除 GitFast 添加的标记段落。

### Q: 缓存的 IP 过期了吗？

**A:** IP 缓存有效期 24 小时。过期后程序会自动重新联网获取最新 IP 数据。

### Q: 程序退出后加速还生效吗？

**A:** 取决于退出时的选择。如果选择"保持加速直接退出"，hosts 文件中的记录会保留，加速继续生效。下次启动时程序会自动检测并恢复状态。

### Q: 如何查看当前的加速记录？

**A:** 打开 `C:\Windows\System32\drivers\etc\hosts`，搜索 `GitFast Accelerator START` 即可看到所有添加的条目。

---

## 技术原理

### 工作流程

```
获取 IP 数据源 ──→ 本地 24h 缓存判断
       │                    │
       ▼                    ▼
  联网获取多个源      命中则直接使用
       │
       ▼
  解析 hosts 格式数据
       │
       ▼
  合并内置备用 IP
       │
       ▼
  asyncio 并发测速（50 并发，3s 超时）
       │
       ▼
  选择每个域名延迟最低的 IP
       │
       ▼
  备份 hosts → 写入加速记录 → 刷新 DNS
```

### 技术栈

| 组件 | 技术 |
|------|------|
| GUI | PyQt6（暗色主题） |
| 异步测速 | asyncio + Semaphore |
| IP 数据源 | GitHub520、GitLab 等在线源 |
| 打包 | PyInstaller（单文件） |
| 缓存 | JSON 文件（24h TTL） |

### 项目结构

```
gitfast/
├── __init__.py      # 版本信息
├── core.py          # 核心引擎（IP 获取、测速、hosts 管理）
├── gui.py           # PyQt6 GUI 界面
└── main.py          # 入口（含管理员权限检查）
run.py               # 启动入口
build.py             # 打包脚本
requirements.txt     # 依赖清单
docs/
├── user_guide.md    # 本文档
└── competitive_analysis.md  # 竞品分析
```

---

## 卸载与清理

1. 关闭 GitFast 程序
2. 如果加速仍在运行，程序会自动恢复 hosts 文件
3. 删除 `GitFast.exe`（或源码目录）
4. 可选：删除数据目录 `%APPDATA%/GitFast/`（包含缓存、备份和状态文件）

**手动清理 hosts：**

如果程序异常退出未恢复 hosts，手动打开 `C:\Windows\System32\drivers\etc\hosts`，删除 `# >>> GitFast Accelerator START` 到 `# <<< GitFast Accelerator END` 之间的所有内容。

---

## 反馈与支持

- **GitHub Issues**：[提交问题或建议](https://github.com/user/gitfast/issues)
- **源码仓库**：[GitHub](https://github.com/user/gitfast)

---

*文档版本：1.0.0 | 最后更新：2026-07-22*
