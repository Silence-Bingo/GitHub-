# GitFast 竞品分析报告

> 调研日期：2026-07-22
> 调研目标：分析 GitHub 加速工具（Steam++/Watt Toolkit、dev-sidecar、FastGithub）的实现方案、优缺点、用户量
> 调研方法：GitHub API 数据采集 + 源码结构分析 + README/文档阅读

---

## 1. Steam++（Watt Toolkit）

### 基本信息

| 项目 | 详情 |
|------|------|
| **GitHub 仓库** | https://github.com/BeyondDimension/SteamTools |
| **Star 数** | 26,238 ⭐ |
| **Fork 数** | 1,666 |
| **许可证** | GPL-3.0 |
| **编程语言** | C# / .NET |
| **官网** | https://steampp.net |
| **贡献者** | 19+（核心：AigioL 2338次提交, rmbadmin 1813次提交） |
| **项目创建** | 2020-12-15 |

### 技术原理

Watt Toolkit 的网络加速采用**本地反向代理**方案，核心依赖：

- **YARP.ReverseProxy**（微软开源反向代理库）：在本地搭建反向代理服务器，将游戏/开发者网站流量通过代理转发
- **Titanium-Web-Proxy**：HTTP/HTTPS 流量拦截与代理
- **DnsClient.NET**：DNS 解析优化，加速域名解析
- **FastGithub**：集成的 GitHub 加速模块（源自 dotnetcore/FastGithub 项目）
- **JS 脚本注入**：通过加速服务拦截网络请求，将 JS 脚本注入网页中

**工作方式**：不依赖修改系统 hosts 文件或 DNS 配置，而是在本地启动反向代理服务器，浏览器通过代理访问 GitHub 等网站。

### 核心功能

| 功能 | 平台支持 | 说明 |
|------|----------|------|
| **网络加速** | Win / macOS / Linux / Android | GitHub、Steam、Epic 等网站加速 |
| **账号切换** | Win / macOS / Linux | 多平台账号快速切换 |
| **库存游戏管理** | Win / macOS / Linux | 游戏库管理、成就解锁等 |
| **本地令牌** | Win / macOS / Linux / Android | Steam/Google TOTP/HOTP 令牌 |
| **游戏工具** | Windows | 无边框窗口化等 |

### 支持平台

- **Windows**: Win 10 1809+ / Win 11
- **macOS**: 10.15+
- **Linux**: Ubuntu 20.04+, Debian 11+, Fedora 37+, Deepin(UOS) 20+
- **Android**: 5.0+（API 21）
- **iOS**: 开发中（尚未发布）

### 用户基数估算

- **GitHub Stars**: 26,238（Steam 工具类项目中排名靠前）
- **GitHub 下载量**：最近 30 个版本累计下载约 **371 万次**
- **最高单版本下载**：v2.8.6 达 81.5 万次
- **分发渠道**：GitHub + Steam 商店（App ID: 2425030）+ Microsoft Store + Gitee + AUR
- **社区**：QQ 群 960746023，B站 UP 主"软妹币玩家"
- **活跃用户估算**：保守估计数十万至百万级别

### 活跃开发状态

- **最新正式版本**: v3.1.0（2026-03-11）
- **代码最后推送**: 2026-07-17（仍有维护）
- **状态**: 仍在维护，但近期提交频率有所放缓（近4周仅1次提交）

### 优势（Pros）

- ✅ 完全开源（GPL-3.0），代码透明可信
- ✅ 跨平台：覆盖 Windows/macOS/Linux/Android
- ✅ 功能丰富：不止加速器，集成 Steam 账号管理、令牌、库存管理等
- ✅ 无需修改系统配置：本地反向代理方案，不影响系统 hosts/DNS
- ✅ 社区活跃：26K+ Stars，持续更新
- ✅ 多渠道分发：GitHub + Steam + Microsoft Store + Gitee + AUR
- ✅ 插件化架构（3.0 版本）：支持自定义插件，可扩展性强

### 劣势（Cons）

- ❌ GitHub 加速不是主要卖点：产品定位是 Steam 工具箱，GitHub 加速只是附带功能
- ❌ GPL-3.0 许可证限制：商业集成受限
- ❌ 依赖本地代理：需要手动开启/关闭，不如系统级方案便捷
- ❌ iOS 版本尚未发布
- ❌ Issues 较多：1144 个开放 Issue，维护压力大
- ❌ 近期提交频率降低：开发节奏有所放缓

---

## 2. dev-sidecar

### 基本信息

| 项目 | 详情 |
|------|------|
| **GitHub 仓库** | https://github.com/docmirror/dev-sidecar |
| **Star 数** | 23,272 ⭐ |
| **Fork 数** | 2,856 |
| **主语言** | JavaScript (Electron) |
| **开源协议** | MPL-2.0 (Mozilla Public License 2.0) |
| **作者** | Greper (docmirror 组织) |
| **创建时间** | 2020-09-29 |
| **最新推送** | 2026-07-13 |
| **最新版本** | v2.2.0 (2026-07-02) |
| **贡献者数** | ~180+ |

### 技术原理

dev-sidecar 采用**多层组合**方案实现 GitHub 加速，命名取自 Service Mesh 的 Sidecar 模式：

**核心技术栈：**

- **本地 HTTPS 代理**：在本地启动代理服务器，拦截 HTTPS 请求
- **MITM (中间人代理)**：内置 mitmproxy 模块，对 HTTPS 请求进行解密和重定向
- **DNS 优选**：根据网络状况智能解析最佳域名 IP 地址，解决 DNS 污染问题
- **SNI 修改**：通过修改 TLS SNI（Server Name Indication）字段实现 GitHub 直连加速
- **hosts 修改**：通过 shell 脚本修改系统 hosts 文件
- **系统代理修改**：自动修改系统代理设置

**工作流程：**

1. 启动本地代理服务器，监听本地端口
2. 修改系统代理设置，将流量导向本地代理
3. 安装本地生成的根证书（用于 MITM 解密 HTTPS）
4. 对 GitHub 等目标域名的请求进行拦截
5. 通过 SNI 修改直连 GitHub，或代理到加速镜像站
6. DNS 模块对目标域名进行 IP 测速，选择最优 IP

**项目架构（pnpm monorepo）：**

```
packages/
├── core/        # 核心加速逻辑（代理、DNS、配置管理）
├── gui/         # Electron 桌面应用（Vue.js 前端）
├── cli/         # 命令行版本
├── mitmproxy/   # MITM 代理模块
└── aur/         # Arch Linux AUR 包
```

### 核心功能

| 功能 | 说明 |
|------|------|
| **DNS 优选** | 智能解析最佳域名 IP，自动 IP 测速选择响应最快的节点 |
| **请求拦截与代理** | 拦截无法访问的网站，代理到加速镜像站，支持多镜像站备份 |
| **GitHub 加速** | 直连加速（SNI 修改）、Release/Source/ZIP 下载、git clone、头像、raw/blame 等 |
| **Stack Overflow 加速** | 将 ajax.google.com 代理到加速 CDN，reCAPTCHA 验证码加速 |
| **npm 加速** | npm 代理支持，官方与淘宝 npm registry 一键切换 |

**运行模式：**

| 模式 | 拦截 | 增强 | 远程配置 | DNS优选 | 证书 | 安全性 |
|------|------|------|----------|---------|------|--------|
| 安全模式 | ✗ | ✗ | ✗ | ✓ | 不需要 | 最高 |
| 默认模式 | ✓ | ✓ | ✓ | ✓ | 需要安装 | 中等 |

### 支持平台

| 平台 | 安装方式 |
|------|----------|
| **Windows** | .exe 安装包（universal） |
| **macOS** | .dmg 安装包（universal） |
| **Linux (Debian)** | .deb 安装包 |
| **Linux (其他)** | .AppImage（未充分测试） |
| **Linux (Arch)** | AUR 包 |
| **CLI** | 命令行版本（独立 package） |

### 用户基数估算

- **Star 数 23,272**：在中国 GitHub 加速工具中属于头部项目
- **Fork 数 2,856**：表明有大量二次开发和定制需求
- **贡献者 180+**：开源社区参与度较高
- **Gitee 同步被封**：说明项目影响力大到被审查
- **估算活跃用户**：基于 Star/Fork 比和中国开发者基数，估计活跃用户在 **10-50 万**级别

### 活跃开发状态

| 指标 | 状态 |
|------|------|
| 最新 Release | v2.2.0 (2026-07-02) |
| 最新 Push | 2026-07-13 |
| Release 频率 | 近期密集（2026年4-7月发布 v2.0.1 → v2.2.0） |
| Open Issues | 40 |
| 项目状态 | **活跃维护中**，近期有密集更新 |

### 优势（Pros）

- ✅ 功能全面：覆盖 GitHub 浏览、clone、下载、push 等全流程加速
- ✅ 多种加速方式组合：DNS优选 + SNI修改 + MITM代理 + 镜像站，冗余性强
- ✅ 桌面应用友好：Electron GUI，一键安装使用，门槛低
- ✅ 持续维护：6 年持续更新，最新版本 v2.2.0 发布于 2026 年 7 月
- ✅ 社区活跃：23K+ Star，180+ 贡献者
- ✅ 支持平台广：Windows / macOS / Linux 全覆盖
- ✅ 安全模式可选：不想装证书的用户可以用 DNS 模式
- ✅ npm 加速：对前端开发者额外有用
- ✅ 内置油猴脚本：集成 XIU2 的 UserScript，增强浏览器体验

### 劣势（Cons）

- ❌ 需要安装根证书：MITM 模式需要安装本地 CA 证书，有安全顾虑
- ❌ 系统代理冲突：会修改系统代理，与其他代理软件（如 VPN）冲突
- ❌ 依赖 Electron：桌面应用体积较大，资源占用较高
- ❌ 仅限桌面端：没有移动端方案（CLI 版本存在但功能有限）
- ❌ 非系统级方案：需要每次手动启动，不如 hosts 或 DNS 方案持久
- ❌ Gitee 同步被封：面临审查风险，长期稳定性存疑
- ❌ 镜像站不稳定：部分加速镜像站可能随时失效

---

## 3. FastGithub

### 基本信息

| 项目 | 详情 |
|------|------|
| **原仓库** | `dotnetcore/FastGithub`（已删除/不可访问） |
| **当前主要仓库** | [creazyboyone/FastGithub](https://github.com/creazyboyone/FastGithub) |
| **Stars** | **1,281** ⭐ |
| **Forks** | 324 |
| **Open Issues** | 18（含14个 open） |
| **编程语言** | C#（基于 .NET） |
| **许可证** | MIT |
| **最新 Release** | v2.1.5（2025-06-24 发布） |
| **最后代码推送** | 2025-08-01（最后一次实质更新） |
| **仓库创建时间** | 2023-12-18（fork 自原 dotnetcore 仓库） |

**注意**：原作者 `dotnetcore` 仓库已不存在（404），creazyboyone 是基于原仓库最后版本的 fork/备份。

### 相关衍生项目

| 仓库 | Stars | 描述 |
|------|-------|------|
| shiftwinting/FastGithub | 479 | DNS 服务变体，forks 高达 2,208 |
| RC1844/FastGithub | 588 | 油猴脚本版本（镜像跳转） |
| Shoukaku39/FastGithub-Plus | 21 | 扩展版，新增 AO3/Discord/Pixiv 支持 |

### 技术原理

FastGithub 是一个**本地中间人代理（MITM Proxy）**，技术架构包含以下核心模块：

**DNS 解析加速：**

- 集成 **dnscrypt-proxy**（DNS加密代理），监听 `127.0.0.1:53`
- 使用 DNSCrypt / DoH 协议进行 DNS 查询，绕过运营商 DNS 污染
- 多 DNS 服务器轮询：内置 `8.8.8.8`、`119.29.29.29`、`114.114.114.114`
- 对解析到的 IP 进行 **TCP 连通性测速**，选择最快 IP
- DNS 结果缓存 10 分钟，IP 连通性缓存 5 分钟

**HTTP/HTTPS/TCP 拦截代理：**

- 本地 HTTP 代理端口：**38457**（`http://127.0.0.1:38457`）
- 基于 Kestrel Web 服务器实现
- 拦截模块分类：
  - `HttpInterceptor` — HTTP 流量拦截
  - `HttpsInterceptor` — HTTPS 流量拦截
  - `GitInterceptor` — Git 协议专用拦截
  - `SshInterceptor` — SSH 协议拦截
- 对每个域名生成自签名 CA 证书（存于 `cacert/` 目录）

**TLS 配置：**

- 支持 TLS SNI（Server Name Indication）自定义配置
- 可配置是否发送 SNI、SNI 模式（域名/IP/随机值）
- 可忽略证书域名不匹配

**流量分析：**

- `FlowAnalyzer` 实时统计读写速率
- 5 秒滑动窗口计算带宽

**CDN 替换：**

- Google CDN 资源替换功能，解决国外网站 JS/CSS 无法加载问题

### 核心功能

- ✅ GitHub 网页访问加速
- ✅ 用户头像加载修复
- ✅ Releases 上传/下载加速
- ✅ git clone / pull / push 加速
- ✅ Git/SSH/HTTPS 协议全面拦截
- ✅ IP 测速选优
- ✅ DNS 污染绕过
- ✅ Google CDN 资源替换
- ✅ 自签名证书自动管理
- ✅ Docker Compose 部署支持
- ✅ systemd 服务（Linux）/ Windows 服务

### 支持平台

| 平台 | 支持方式 |
|------|----------|
| Windows x64 | GUI (FastGithub.UI.exe) 或命令行服务 |
| Linux x64 | 终端运行或 systemd 服务 |
| macOS x64 | 命令行运行 |
| Docker | docker-compose 一键部署 |

### 用户基数估算

- **GitHub Stars**：1,281（forks: 324）
- **原仓库影响力**：dotnetcore/FastGithub 历史上是国内最知名的 GitHub 加速工具之一
- **总影响力估算**：原仓库 + 所有 fork/变体合计 **2,500+ stars**
- **中国开发者社区**：在掘金、CSDN、知乎等平台有大量教程和讨论
- **衍生项目丰富**：有多个油猴脚本、DNS 服务等变体

### 活跃开发状态

| 指标 | 状态 |
|------|------|
| 最后 Release | v2.1.5（2025-06-24） |
| 最后代码推送 | 2025-08-01 |
| 最后 Issue 活动 | 2026-07-16（Issue #22） |
| Open Issues | 18 个 |
| 活跃度评估 | **⚠️ 低活跃** — 近一年无代码更新，仅有 Issue 讨论 |
| 风险 | 原仓库已删除，当前维护者 fork 后也停止更新 |

### 优势（Pros）

- ✅ 全面协议支持：HTTP/HTTPS/Git/SSH 四种协议全覆盖
- ✅ 智能 DNS 解析：dnscrypt-proxy + IP 测速选优，不是简单 hosts 文件
- ✅ 跨平台：Windows/Linux/macOS/Docker 全平台支持
- ✅ 一键部署：Windows 有 GUI，Linux 有 systemd 服务
- ✅ 开源 MIT：代码完全开源，可自由使用、修改和分发
- ✅ 免费：无任何收费功能
- ✅ 技术深度最高：DNS 加密 + IP 测速 + MITM 代理 + SNI 定制

### 劣势（Cons）

- ❌ MITM 证书风险：需要安装并完全信任自签名 CA 证书，存在安全隐患
- ❌ 原仓库已删除：dotnetcore 仓库 404，只能依赖 fork 维护
- ❌ 维护停滞：最后实质更新 2025-08-01，已近一年未更新
- ❌ 安全警告：Issue #18 报告杀毒软件误报 Trojan.Generic
- ❌ 不支持 Windows 7：明确不支持已停止支持的系统
- ❌ 非翻墙工具：官方声明不具备翻墙功能
- ❌ 需要手动配置代理：Linux/macOS 用户需要手动设置系统代理
- ❌ 无自动启动按钮：Issue #22 反馈界面缺少启动/停止按钮

---

## 综合对比

### 核心指标对比

| 维度 | Steam++ (Watt Toolkit) | dev-sidecar | FastGithub |
|------|------------------------|-------------|------------|
| **GitHub Stars** | 26,238 ⭐ | 23,272 ⭐ | 1,281 ⭐ |
| **Fork 数** | 1,666 | 2,856 | 324 |
| **许可证** | GPL-3.0 | MPL-2.0 | MIT |
| **编程语言** | C# / .NET | JavaScript (Electron) | C# / .NET |
| **创建时间** | 2020-12-15 | 2020-09-29 | 2023-12-18 (fork) |
| **最新版本** | v3.1.0 (2026-03) | v2.2.0 (2026-07) | v2.1.5 (2025-06) |
| **维护状态** | 维护中（放缓） | 活跃维护 | ⚠️ 停滞 |

### 技术方案对比

| 维度 | Steam++ (Watt Toolkit) | dev-sidecar | FastGithub |
|------|------------------------|-------------|------------|
| **加速方式** | 本地反向代理 (YARP) | MITM + DNS优选 + SNI + hosts | MITM + dnscrypt-proxy + IP测速 |
| **是否修改 hosts** | ✗ 不修改 | ✓ 可选修改 | ✗ 不修改 |
| **是否修改系统代理** | ✗ 不修改 | ✓ 修改 | ✓ 需手动设置 |
| **是否需要安装证书** | ✗ 不需要 | ✓ 默认模式需要 | ✓ 需要 |
| **DNS 优化** | DnsClient.NET | 内置 DNS 优选 | dnscrypt-proxy（DNS加密） |
| **IP 测速** | ✗ | ✓ | ✓ TCP 连通性测速 |
| **SNI 定制** | ✗ | ✓ | ✓ |

### 功能覆盖对比

| 功能 | Steam++ (Watt Toolkit) | dev-sidecar | FastGithub |
|------|------------------------|-------------|------------|
| GitHub 网页浏览 | ✓ | ✓ | ✓ |
| Git clone/push | ✓ | ✓ | ✓ |
| Release 下载 | ✓ | ✓ | ✓ |
| GitHub 头像 | ✓ | ✓ | ✓ |
| raw/blame 文件 | ✓ | ✓ | ✗ |
| Stack Overflow | ✗ | ✓ | ✗ |
| npm 加速 | ✗ | ✓ | ✗ |
| Steam 加速 | ✓ 主要功能 | ✗ | ✗ |
| Docker 部署 | ✗ | ✗ | ✓ |
| CLI 命令行 | ✗ | ✓ | ✓ |

### 平台支持对比

| 平台 | Steam++ (Watt Toolkit) | dev-sidecar | FastGithub |
|------|------------------------|-------------|------------|
| **Windows** | ✓ | ✓ | ✓ (x64) |
| **macOS** | ✓ | ✓ | ✓ (x64) |
| **Linux** | ✓ | ✓ (deb/AppImage/AUR) | ✓ (x64) |
| **Android** | ✓ | ✗ | ✗ |
| **iOS** | 开发中 | ✗ | ✗ |
| **Docker** | ✗ | ✗ | ✓ |

### 安全性与用户体验对比

| 维度 | Steam++ (Watt Toolkit) | dev-sidecar | FastGithub |
|------|------------------------|-------------|------------|
| **安装门槛** | 低（一键安装） | 低（一键安装） | 中（需手动配置） |
| **需要管理员权限** | 部分功能需要 | 安装证书需要 | 部分功能需要 |
| **系统影响** | 低（独立代理） | 中（修改代理+证书） | 中（修改DNS+代理） |
| **与其他代理兼容** | ✓ 好 | ✗ 可能冲突 | ✗ 可能冲突 |
| **杀毒误报** | 无 | 无 | 有（Trojan.Generic） |
| **隐私风险** | 低 | 中（MITM） | 中（MITM） |

---

## 4. 对 GitFast 的启示

### GitFast 当前方案分析

GitFast 采用**纯 hosts 修改 + IP 测速**方案：
- 从 GitHub520 等项目获取最新的快速 IP
- TCP 连接测速选出最优 IP
- 写入 Windows hosts 文件实现加速
- PyQt6 桌面 GUI，一键操作

### 与竞品的差异化定位

| 对比维度 | GitFast | 竞品方案 |
|----------|---------|----------|
| **技术复杂度** | 低（hosts修改） | 高（反向代理/MITM） |
| **系统影响** | 最小（仅hosts） | 较大（代理/证书/DNS） |
| **安全性** | 最高 | 中等（MITM风险） |
| **跨平台** | 仅 Windows | Win/macOS/Linux/Android |
| **功能丰富度** | 单一 | 多功能 |
| **维护成本** | 低 | 高 |

### 潜在改进方向

1. **跨平台支持**：当前仅 Windows，可考虑扩展到 macOS/Linux
2. **IP 数据源**：可增加更多 IP 源（如 FastGithub 的 dnscrypt-proxy）
3. **DNS 优化**：在 hosts 基础上增加 DNS 优选功能
4. **自动更新**：定时自动更新 hosts IP，无需用户手动操作
5. **轻量级定位**：保持"仅修改 hosts"的极简方案，避免引入 MITM 复杂性

---

*调研时间：2026-07-22*
*数据来源：GitHub API + 源码分析 + README/文档阅读*
*调研执行：并行调研（3个子任务同时进行）*
