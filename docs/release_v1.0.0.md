# GitFast v1.0.0 — GitHub 加速器 ⚡

> 一键加速 GitHub，告别卡顿。

## 🎉 首次发布

GitFast 是一款轻量级 GitHub 加速工具，通过智能修改 Windows hosts 文件，为 GitHub 全家桶提供极速访问体验。

---

## ✨ 核心功能

### ⚡ 一键加速
点击按钮即可开始加速。程序自动完成 IP 获取 → 测速 → 写入 hosts 的全流程，无需任何手动配置。

### 🔍 智能测速
从 GitHub520、GitLab 等 4 个在线源获取最新 CDN IP，使用 asyncio 异步并发测速（最大 50 并发），自动选择每个域名延迟最低的节点。

### 💾 24h IP 缓存
首次获取的 IP 数据缓存到本地，24 小时内直接使用缓存，减少重复网络请求。

### 🛡️ 安全可靠
- 每次修改前自动备份 hosts 文件
- 所有修改内容用标记隔离，不影响其他条目
- 退出时可选自动恢复原始 hosts

### ⏹ 一键停止
随时停止加速，自动清除加速记录并恢复 hosts 文件。

---

## 🌐 加速域名（13 个）

| 域名 | 用途 |
|------|------|
| `github.com` | 主站 |
| `github.global.ssl.fastly.net` | CDN 加速 |
| `assets-cdn.github.com` | 静态资源 |
| `raw.githubusercontent.com` | 原始文件 |
| `gist.githubusercontent.com` | Gist |
| `cloud.githubusercontent.com` | 云存储 |
| `camo.githubusercontent.com` | 图片代理 |
| `favicons.githubusercontent.com` | 图标 |
| `desktop.githubusercontent.com` | Desktop 资源 |
| `objects.githubusercontent.com` | 对象存储 |
| `github.githubassets.com` | GitHub 资源 |
| `raw.github.com` | 原始文件（备用） |
| `codeload.github.com` | 代码下载 |

---

## 📥 下载

| 文件 | 说明 |
|------|------|
| **GitFast.exe** | Windows 可执行文件（推荐） |

> **使用方法：** 右键 `GitFast.exe` → 以管理员身份运行

---

## 🖥️ 系统要求

- Windows 10 / Windows 11
- 管理员权限（修改 hosts 文件需要）
- 需联网（首次使用时获取 IP 数据）

---

## 🆚 为什么选择 GitFast？

| 对比项 | GitFast | 其他方案 |
|--------|---------|----------|
| 技术方案 | 修改 hosts（最轻量） | 反向代理 / MITM |
| 安装门槛 | 极低（单文件，双击运行） | 需安装证书 / 配置代理 |
| 系统影响 | 最小（仅修改 hosts） | 较大（端口占用 / 代理冲突） |
| 安全性 | 最高（无 MITM） | 中等 |
| 资源占用 | 极低 | 较高（Electron / .NET） |

---

## 🚀 快速开始

1. 下载 `GitFast.exe`
2. 右键 → **以管理员身份运行**
3. 点击 **🚀 开始加速**
4. 等待测速完成，享受极速 GitHub

---

## 📋 更新日志

详见 [CHANGELOG.md](CHANGELOG.md)

---

## 📄 许可证

MIT License

---

*发布时间：2026-07-22*
