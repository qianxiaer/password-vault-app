"""
PasswordVault PyInstaller 自动编译打包脚本
将整套应用程序编译为独立的 Windows 单文件可执行程序 (PasswordVault.exe)
内嵌官方专属高清晰 Windows 图标 (app.ico)
"""

import os
import sys
import subprocess
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAIN_SCRIPT = os.path.join(BASE_DIR, "main.py")
DIST_DIR = os.path.join(BASE_DIR, "dist")
BUILD_DIR = os.path.join(BASE_DIR, "build")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
ICON_FILE = os.path.join(ASSETS_DIR, "app.ico")


def build():
    print("=" * 60)
    print("开始编译 PasswordVault 独立 EXE 可执行文件 (带专属超清图标)...")
    print(f"主入口路径: {MAIN_SCRIPT}")
    print(f"图标路径: {ICON_FILE}")
    print("=" * 60)

    # 构造 PyInstaller 打包参数
    # --noconsole: 无黑色 CMD 终端窗口，纯净原生桌面程序
    # --onefile: 打包为单文件 EXE
    # --icon: 嵌入 Windows PE 图标资源
    # --add-data: 打包资源文件
    # --clean: 清理缓存
    cmd = [
        sys.executable,
        "-m", "PyInstaller",
        "--noconsole",
        "--onefile",
        "--name", "PasswordVault",
        "--icon", ICON_FILE,
        "--add-data", f"{ASSETS_DIR};assets",
        "--clean",
        "--workpath", BUILD_DIR,
        "--distpath", DIST_DIR,
        MAIN_SCRIPT
    ]

    print("执行命令:", " ".join(cmd))
    res = subprocess.run(cmd, cwd=BASE_DIR)

    if res.returncode == 0:
        exe_path = os.path.join(DIST_DIR, "PasswordVault.exe")
        if os.path.exists(exe_path):
            size_mb = os.path.getsize(exe_path) / (1024 * 1024)
            print("=" * 60)
            print("[SUCCESS] Build succeeded! Executable located at:")
            print(f"   {exe_path}")
            print(f"   Size: {size_mb:.2f} MB")
            print("=" * 60)
            return True
        else:
            print("[ERROR] Build failed: PasswordVault.exe not found in dist")
            return False
    else:
        print(f"[ERROR] PyInstaller failed with exit code: {res.returncode}")
        return False


if __name__ == "__main__":
    success = build()
    sys.exit(0 if success else 1)
