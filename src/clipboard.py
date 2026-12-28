"""
剪贴板安全守卫
敏感内容（密码/账号）复制到系统剪贴板后，在超时时间到达时自动清除，
且仅在剪贴板内容仍为本次复制的内容时才清除，避免误删用户后来复制的内容。
"""

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

#: 敏感内容在剪贴板中的最长驻留时间（毫秒）
CLIPBOARD_CLEAR_TIMEOUT_MS = 45_000


def copy_secret(text: str, timeout_ms: int = CLIPBOARD_CLEAR_TIMEOUT_MS) -> int:
    """
    将敏感文本写入剪贴板，并启动自动清除倒计时。

    返回实际生效的倒计时毫秒数（0 表示未复制）。
    """
    app = QApplication.instance()
    if app is None or not text:
        return 0

    app.clipboard().setText(text)

    timer = getattr(app, "_clipboard_guard_timer", None)
    if timer is None:
        timer = QTimer(app)
        timer.setSingleShot(True)
        setattr(app, "_clipboard_guard_timer", timer)

    try:
        timer.timeout.disconnect()
    except TypeError:
        pass
    timer.timeout.connect(clear_secret)

    setattr(app, "_clipboard_guard_text", text)
    timeout_ms = max(1000, int(timeout_ms))
    timer.start(timeout_ms)
    return timeout_ms


def clear_secret() -> bool:
    """
    立即清除受保护的剪贴板内容。仅当剪贴板内容仍与最近一次复制的内容一致时才清空。
    返回是否真的执行了清除。
    """
    app = QApplication.instance()
    if app is None:
        return False

    pending = getattr(app, "_clipboard_guard_text", None)
    if not pending:
        return False

    clipboard = app.clipboard()
    cleared = False
    if clipboard.text() == pending:
        clipboard.setText("")
        cleared = True

    setattr(app, "_clipboard_guard_text", None)
    timer = getattr(app, "_clipboard_guard_timer", None)
    if timer is not None and timer.isActive():
        timer.stop()
    return cleared
