# GitFast - GitHub 加速器 ⚡

> 一键加速 GitHub 访问，告别卡顿

## 功能

- 🚀 **一键加速** — 点击按钮即可加速 GitHub 全家桶
- ⏹ **一键停止** — 随时停止，自动恢复 hosts 文件
- 🔍 **智能测速** — 自动测试多个 CDN 节点，选择最快的 IP
- 💾 **安全备份** — 修改前自动备份 hosts，支持一键还原
- 🧹 **自动清理** — 退出时自动清除加速记录

## 加速的域名

- github.com
- github.global.ssl.fastly.net
- assets-cdn.github.com
- raw.githubusercontent.com
- gist.githubusercontent.com
- github.githubassets.com
- 等 13 个核心域名

## 系统要求

- Windows 10/11
- 管理员权限（修改 hosts 文件需要）

## 开发

```bash
# 安装依赖
pip install -r requirements.txt

# 运行（需要管理员权限）
python run.py
```

## 打包

```bash
# 打包为 exe
python build.py

# 输出: dist/GitFast.exe
```

## 技术原理

通过获取 GitHub 相关域名的最优 CDN IP 地址，写入 Windows hosts 文件实现加速。

```
hosts 文件路径: C:\Windows\System32\drivers\etc\hosts
```

## 安全机制

1. **修改前备份** — 自动备份原始 hosts 到 `%APPDATA%/GitFast/`
2. **标记隔离** — 所有添加的内容用标记包裹，不会影响其他条目
3. **一键还原** — 可随时从备份还原
4. **退出清理** — 关闭时可选自动停止加速

## 文件说明

```
gitfast/
├── __init__.py    # 版本信息
├── core.py        # 核心引擎（IP获取、测速、hosts管理）
├── gui.py         # PyQt6 界面
└── main.py        # 入口（含管理员权限检查）
run.py             # 启动入口
build.py           # 打包脚本
requirements.txt   # 依赖
```

## License

MIT
