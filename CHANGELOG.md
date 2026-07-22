# Changelog

All notable changes to GitFast will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/lang/zh-CN/).

---

## [1.0.0] - 2026-07-22

### 首次发布

#### 核心功能

- **一键加速** — 点击按钮即可加速 GitHub 全家桶 13 个核心域名
- **一键停止** — 随时停止加速，自动恢复 hosts 文件
- **智能测速** — asyncio 异步并发测速，自动选择每个域名延迟最低的 CDN 节点
- **安全备份** — 每次修改 hosts 前自动备份，支持一键还原
- **自动清理** — 退出时自动清除加速记录，恢复原始 hosts

#### 加速引擎

- 多源 IP 获取：GitHub520、GitLab 等 4 个在线 IP 数据源
- 24 小时本地 IP 缓存，减少重复网络请求
- asyncio + Semaphore 并发测速（最大 50 并发，3s 超时）
- 内置备用 IP 列表，确保极端情况下仍可加速
- TCP 连接延迟测速，选出每个域名的最优 IP
- 自动刷新 DNS 缓存（ipconfig /flushdns）

#### 加速域名

覆盖 13 个 GitHub 核心域名：
- github.com
- github.global.ssl.fastly.net
- assets-cdn.github.com
- raw.githubusercontent.com
- gist.githubusercontent.com
- cloud.githubusercontent.com
- camo.githubusercontent.com
- favicons.githubusercontent.com
- desktop.githubusercontent.com
- objects.githubusercontent.com
- github.githubassets.com
- raw.github.com
- codeload.github.com

#### 界面

- PyQt6 暗色主题 GUI（Fusion 风格）
- 实时进度显示（IP 获取、测速进度）
- 加速详情展示（域名 → 最优 IP 映射）
- 备份管理对话框
- 关于信息
- 退出确认（加速中退出可选择恢复 hosts）

#### 安全机制

- 修改前自动备份 hosts 文件
- 标记隔离（GitFast 段落独立标记，不影响其他条目）
- 智能清理（仅移除标记内的内容）
- 状态持久化（重启后可恢复加速状态）

#### 打包

- PyInstaller 单文件打包（GitFast.exe）
- 无控制台窗口（--windowed 模式）
- 自动管理员权限请求（UAC 提权）

---

## [1.1.0] - 2026-07-22

### 新增功能

- **IP 定时自动更新** — 加速状态下每隔 N 小时自动刷新 IP 并更新 hosts
- **更新间隔配置** — 在设置界面可选择自动更新间隔（禁用/3/6/12/24 小时）
- **GitHub Actions 自动发布** — 推送 tag 时自动创建 Release 并上传 exe

### 优化

- 完善 GitHub Actions 工作流，添加 Release 自动上传功能
- 优化定时更新时的状态提示

---

[1.1.0]: https://github.com/Silence-Bingo/GitHub-/releases/tag/v1.1.0
[1.0.0]: https://github.com/Silence-Bingo/GitHub-/releases/tag/v1.0.0
