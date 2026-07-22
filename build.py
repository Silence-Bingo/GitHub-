"""
GitFast 打包脚本
用法: python build.py
生成: dist/GitFast.exe
"""
import subprocess
import sys
import os

def build():
    print("🔨 开始打包 GitFast...")

    # PyInstaller 参数
    args = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",                    # 单文件
        "--windowed",                   # 无控制台窗口
        "--name", "GitFast",            # 输出文件名
        "--clean",                      # 清理缓存
        "--noconfirm",                  # 不询问覆盖
        # Windows 图标（如果有）
        # "--icon", "assets/icon.ico",
        # 入口文件
        "run.py",
    ]

    print(f"执行: {' '.join(args)}")
    result = subprocess.run(args, cwd=os.path.dirname(os.path.abspath(__file__)))

    if result.returncode == 0:
        print("\n✅ 打包成功！")
        print("📦 输出文件: dist/GitFast.exe")
        print("\n使用方法:")
        print("  1. 右键 GitFast.exe → 以管理员身份运行")
        print("  2. 点击「开始加速」")
    else:
        print("\n❌ 打包失败，请检查错误信息")
        sys.exit(1)


if __name__ == "__main__":
    build()
