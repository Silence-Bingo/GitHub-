"""GitFast 入口"""
import sys
import ctypes
import os


def is_admin():
    """检查是否以管理员权限运行"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def run_as_admin():
    """请求以管理员权限重新启动"""
    try:
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, " ".join(sys.argv), None, 1
        )
    except Exception:
        pass


def main():
    # Windows 管理员权限检查
    if sys.platform == "win32" and not is_admin():
        # 尝试提权重启
        try:
            run_as_admin()
            sys.exit(0)
        except Exception:
            print("❌ 需要管理员权限运行 GitFast")
            print("请右键点击 GitFast.exe → 以管理员身份运行")
            input("按回车键退出...")
            sys.exit(1)

    from gitfast.gui import run_gui
    run_gui()


if __name__ == "__main__":
    main()
