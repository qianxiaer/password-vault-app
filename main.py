"""
密码管理软件主入口
"""

import sys
import os
import logging

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

from src.applog import setup_logging, install_excepthook, get_log_dir
from src.database import Database
from src.crypto import CryptoManager
from src.styles import DARK_THEME_QSS, get_asset_path
from src.ui_dialogs import MasterKeyDialog
from src.main_window import MainWindow

logger = logging.getLogger("app")


def get_app_icon() -> QIcon:
    """获取内嵌专属高质感应用图标"""
    ico_path = get_asset_path("app.ico")
    if os.path.exists(ico_path):
        return QIcon(ico_path)
    return QIcon()


def _report_fatal_error(traceback_text: str):
    """未捕获异常时给出可见提示，而不是让窗口凭空消失"""
    try:
        from PyQt6.QtWidgets import QMessageBox
        last_line = [ln for ln in traceback_text.strip().splitlines() if ln.strip()]
        summary = last_line[-1].strip() if last_line else "未知错误"
        QMessageBox.critical(
            None,
            "程序遇到错误",
            "程序遇到一个未预期的错误，已记录到日志文件：\n"
            f"{os.path.join(get_log_dir(), 'app.log')}\n\n"
            f"{summary[:400]}",
        )
    except Exception:
        pass


def main():
    setup_logging()
    install_excepthook(_report_fatal_error)

    # 启用高 DPI 支持
    app = QApplication(sys.argv)
    app.setApplicationName("PasswordVault")
    app.setStyleSheet(DARK_THEME_QSS)

    app_icon = get_app_icon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)

    # 初始化本地 SQLite 数据库
    db = Database()
    logger.info("数据库路径: %s", db.db_path)

    # 检查是否已有主密码
    is_init = db.is_vault_initialized()

    if not is_init:
        # 首次使用，引导设置主密码
        dlg = MasterKeyDialog(is_first_time=True)
        if not app_icon.isNull():
            dlg.setWindowIcon(app_icon)
        if dlg.exec() != MasterKeyDialog.DialogCode.Accepted:
            sys.exit(0)

        master_pwd = dlg.master_password
        salt = CryptoManager.generate_salt()
        master_key = CryptoManager.derive_key(master_pwd, salt)
        verifier_ciphertext, verifier_iv = CryptoManager.create_verifier(master_key)

        # 写入数据库元信息
        db.initialize_vault(salt, verifier_ciphertext, verifier_iv)
    else:
        # 已有主密码，引导输入解锁
        meta = db.get_vault_meta()
        salt = meta["master_salt"]
        verifier_ciphertext = meta["verifier_ciphertext"]
        verifier_iv = meta["verifier_iv"]

        dlg = MasterKeyDialog(is_first_time=False)
        if not app_icon.isNull():
            dlg.setWindowIcon(app_icon)
        while True:
            if dlg.exec() != MasterKeyDialog.DialogCode.Accepted:
                sys.exit(0)

            master_pwd = dlg.master_password
            derived_key = CryptoManager.derive_key(master_pwd, salt)
            if CryptoManager.verify_master_password(derived_key, verifier_ciphertext, verifier_iv):
                master_key = derived_key
                break
            else:
                dlg.show_error("主密码不正确，请重新输入")

    # 打开主窗口
    window = MainWindow(db, master_key)
    if not app_icon.isNull():
        window.setWindowIcon(app_icon)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
