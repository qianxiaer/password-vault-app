"""
应用日志与崩溃兜底
将未捕获异常写入本地日志文件，避免打包成 EXE 后静默退出、无从排查。
"""

import os
import sys
import logging
import traceback
import faulthandler
from logging.handlers import RotatingFileHandler

APP_DIR_NAME = "PasswordVault"


def get_log_dir() -> str:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    log_dir = os.path.join(base, APP_DIR_NAME, "logs")
    try:
        os.makedirs(log_dir, exist_ok=True)
    except Exception:
        log_dir = os.path.expanduser("~")
    return log_dir


def setup_logging() -> str:
    """初始化滚动日志与解释器级崩溃转储，返回日志文件路径"""
    log_dir = get_log_dir()
    log_path = os.path.join(log_dir, "app.log")

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    already = any(isinstance(h, RotatingFileHandler) for h in root.handlers)
    if not already:
        try:
            handler = RotatingFileHandler(
                log_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
            )
            handler.setFormatter(
                logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
            )
            root.addHandler(handler)
        except Exception:
            pass

    # 硬崩溃（段错误 / abort）也能在 crash.log 留下 C 层调用栈
    try:
        crash_stream = open(os.path.join(log_dir, "crash.log"), "a", encoding="utf-8")
        faulthandler.enable(crash_stream)
    except Exception:
        pass

    logging.getLogger("app").info("=== 应用启动 ===")
    return log_path


def install_excepthook(on_error=None):
    """接管未捕获异常：先落日志，再交给界面提示"""
    logger = logging.getLogger("unhandled")

    def hook(exc_type, exc_value, exc_tb):
        text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        logger.critical("未捕获异常:\n%s", text)
        if on_error is not None:
            try:
                on_error(text)
            except Exception:
                pass

    sys.excepthook = hook
    return hook
