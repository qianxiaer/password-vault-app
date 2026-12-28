"""
PyQt6 密码保险箱主窗口
沉浸式无边框一体化窗口 (Frameless Window) + 经典三栏式 (Three-Pane Master-Detail)
纯矢量硬件加速窗口控制按钮 (高精抗锯齿细线)
彻底消除文本黑块补丁、低饱和莫兰迪商业色系、数量胶囊右对齐、纯净通透卡片体验
"""

import os
import sys
import time
import ctypes
import ctypes.wintypes
import hashlib
from datetime import datetime
from typing import Optional, List, Dict, Any

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFrame,
    QLabel, QLineEdit, QPushButton, QScrollArea, QMessageBox,
    QFileDialog, QApplication, QSizePolicy, QListWidget, QListWidgetItem,
    QStackedWidget
)
from PyQt6.QtCore import Qt, QTimer, QUrl, QPoint, QSize, QEvent, QSettings
from PyQt6.QtGui import (
    QFont, QColor, QDesktopServices, QMouseEvent, QPainter, QPen, QIcon,
    QPixmap, QShortcut, QKeySequence
)

from src.database import Database, validate_vault_file
from src.crypto import CryptoManager
from src.generator import PasswordGenerator
from src.audit import audit_vault
from src.search import matches_search
from src.ui_dialogs import (
    MasterKeyDialog, ItemEditDialog, GeneratorDialog, CategoryManageDialog,
    SecurityAuditDialog
)
from src.styles import get_asset_path
from src.icons import (
    make_icon, make_pixmap, ElidedLabel, PasswordDisplayLabel, StrengthMiniBar
)
from src.clipboard import copy_secret, clear_secret, CLIPBOARD_CLEAR_TIMEOUT_MS

#: 无操作超过该秒数后自动锁定保险箱
IDLE_LOCK_SECONDS = 300
#: 搜索输入防抖（毫秒），避免每敲一个字符就全量解密
SEARCH_DEBOUNCE_MS = 180
#: 密码明文展示的最长时间（毫秒），到时自动恢复掩码
PASSWORD_REVEAL_MS = 30_000
#: 无边框窗口边缘可拖拽缩放的感应宽度（逻辑像素）
RESIZE_BORDER_PX = 6

# Windows 无边框窗口原生缩放所需的窗口消息常量
WM_NCHITTEST = 0x0084
HTLEFT, HTRIGHT, HTTOP, HTBOTTOM = 10, 11, 12, 15
HTTOPLEFT, HTTOPRIGHT, HTBOTTOMLEFT, HTBOTTOMRIGHT = 13, 14, 16, 17


def get_avatar_color(text: str) -> str:
    """根据文本哈希生成低饱和、沉稳雅致的现代莫兰迪商务色彩"""
    colors = [
        "#3b82f6",  # 经典商务蓝
        "#6366f1",  # 沉静靛蓝
        "#0284c7",  # 雾霾蓝
        "#0f766e",  # 暗青松绿
        "#7c3aed",  # 丁香雅紫
        "#475569",  # 石板冷灰
        "#059669",  # 鼠尾草绿
        "#b45309",  # 复古暗琥珀
        "#991b1b",  # 沉稳红棕
        "#2563eb",  # 纯正深蓝
    ]
    if not text:
        return colors[0]
    idx = int(hashlib.md5(text.encode("utf-8")).hexdigest(), 16) % len(colors)
    return colors[idx]


class WindowControlButton(QPushButton):
    """纯矢量硬件加速绘制窗口控制按钮 (min, max, close)，像素级锐利对齐，彻底告别模糊发虚的 Unicode 字符"""
    def __init__(self, btn_type: str, parent=None):
        super().__init__(parent)
        self.btn_type = btn_type  # "min", "max", "close"
        self.setFixedSize(44, 32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.is_maximized_state = False

    def set_maximized(self, maximized: bool):
        self.is_maximized_state = maximized
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        is_hover = self.underMouse()

        if is_hover:
            if self.btn_type == "close":
                painter.fillRect(self.rect(), QColor("#e81123"))
                pen_color = QColor("#ffffff")
            else:
                painter.fillRect(self.rect(), QColor("#1e293b"))
                pen_color = QColor("#ffffff")
        else:
            pen_color = QColor("#94a3b8")

        w, h = self.width(), self.height()
        cx, cy = w // 2, h // 2

        if self.btn_type == "min":
            # 最小化：水平像素对齐 10px 锐利实线，关闭抗锯齿防虚边
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            pen = QPen(pen_color, 1)
            painter.setPen(pen)
            painter.drawLine(cx - 5, cy, cx + 5, cy)

        elif self.btn_type == "max":
            # 最大化/还原：关闭抗锯齿防虚边，确保 1px 矩形极致锐利
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            pen = QPen(pen_color, 1)
            painter.setPen(pen)

            if not self.is_maximized_state:
                # 绘制 10x10 正方形线框
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRect(cx - 5, cy - 5, 9, 9)
            else:
                # 绘制还原状态（两个叠放的 8x8 正方框）
                bg_color = QColor("#1e293b") if is_hover else QColor("#080c14")
                # 1. 后框 (偏右上: cx - 2, cy - 5)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRect(cx - 2, cy - 5, 7, 7)
                # 2. 前框 (偏左下: cx - 5, cy - 2)，用背景色遮挡住后框的左下角，呈现层次感
                painter.setBrush(bg_color)
                painter.drawRect(cx - 5, cy - 2, 7, 7)

        elif self.btn_type == "close":
            # 关闭：斜线需要平滑抗锯齿
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            pen = QPen(pen_color, 1.2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            d = 5
            painter.drawLine(cx - d, cy - d, cx + d, cy + d)
            painter.drawLine(cx + d, cy - d, cx - d, cy + d)


class CustomTitleBar(QFrame):
    """沉浸式一体化自定义标题栏，支持拖拽移动与高精矢量控制"""
    def __init__(self, parent_window):
        super().__init__()
        self.parent_window = parent_window
        self.setObjectName("CustomTitleBar")
        self.setFixedHeight(34)
        self._drag_pos = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 0, 0)
        layout.setSpacing(8)

        # 左侧专属超清图标与标题
        icon_lbl = QLabel()
        icon_path = get_asset_path("app.png")
        if os.path.exists(icon_path):
            pix = QPixmap(icon_path).scaled(18, 18, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            icon_lbl.setPixmap(pix)
        else:
            icon_lbl.setText("🛡️")
            icon_lbl.setStyleSheet("font-size: 14px;")
        layout.addWidget(icon_lbl)

        title_lbl = QLabel("Password Vault - 密码保险箱")
        title_lbl.setObjectName("TitleBarBrand")
        layout.addWidget(title_lbl)

        layout.addStretch()

        # 右侧窗口控制纯矢量三键 (44x32 标准 Fluent 热区)
        self.btn_min = WindowControlButton("min")
        self.btn_min.clicked.connect(self.parent_window.showMinimized)
        layout.addWidget(self.btn_min)

        self.btn_max = WindowControlButton("max")
        self.btn_max.clicked.connect(self._toggle_maximize)
        layout.addWidget(self.btn_max)

        self.btn_close = WindowControlButton("close")
        self.btn_close.clicked.connect(self.parent_window.close)
        layout.addWidget(self.btn_close)

    def _toggle_maximize(self):
        if self.parent_window.isMaximized():
            self.parent_window.showNormal()
            self.btn_max.set_maximized(False)
        else:
            self.parent_window.showMaximized()
            self.btn_max.set_maximized(True)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.parent_window.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            if self.parent_window.isMaximized():
                self.parent_window.showNormal()
                self.btn_max.set_maximized(False)
                # 还原后按标题栏中部重设锚点，避免窗口瞬间跳到屏幕左上角
                self._drag_pos = QPoint(self.parent_window.width() // 2, self.height() // 2)
            self.parent_window.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._toggle_maximize()


class NavItemWidget(QFrame):
    """侧边栏整行一体化导航组件：左侧矢量图标与名称，右侧胶囊计数"""
    def __init__(self, icon_name: str, name: str, count: int, on_click_callback, cat_id: Optional[str] = None):
        super().__init__()
        self.icon_name = icon_name
        self.on_click_callback = on_click_callback
        self.cat_id = cat_id
        self.is_active = False
        self._alert_state = False

        self.setObjectName("NavRowFrame")
        self.setFixedHeight(34)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(16, 16)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_lbl.setPixmap(make_pixmap(self.icon_name, "#7b8fa7", 15))

        self.text_lbl = ElidedLabel(name)
        self.text_lbl.setObjectName("NavRowText")

        self.badge = QLabel(str(count))
        self.badge.setObjectName("CountBadge")
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 8, 0)
        layout.setSpacing(9)
        layout.addWidget(self.icon_lbl, stretch=0)
        layout.addWidget(self.text_lbl, stretch=1)
        layout.addWidget(self.badge, stretch=0)
        self.set_count(count)

    def set_count(self, count: int, alert: bool = False):
        self._alert_state = bool(alert and count > 0)
        self.badge.setText(str(count))
        self.badge.setProperty("zero", "true" if (count == 0 and not alert) else "false")
        self.badge.setProperty("alert", "true" if self._alert_state else "false")
        self.badge.style().unpolish(self.badge)
        self.badge.style().polish(self.badge)
        if not self.is_active:
            icon_color = "#fbbf24" if self._alert_state else "#7b8fa7"
            self.icon_lbl.setPixmap(make_pixmap(self.icon_name, icon_color, 15))

    def set_active(self, active: bool):
        self.is_active = active
        val = "true" if active else "false"
        for w in (self, self.text_lbl, self.badge):
            w.setProperty("active", val)
            w.style().unpolish(w)
            w.style().polish(w)
        if active:
            icon_color = "#a5b4fc"
        else:
            icon_color = "#fbbf24" if self._alert_state else "#7b8fa7"
        self.icon_lbl.setPixmap(make_pixmap(self.icon_name, icon_color, 15))

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton and self.on_click_callback:
            self.on_click_callback()
            event.accept()
            return
        super().mousePressEvent(event)


class ItemListItemWidget(QWidget):
    """中栏列表中单个条目的精美组件（标准高度 66px，低饱和通透）"""
    def __init__(self, title: str, account: str, is_favorite: bool):
        super().__init__()
        self.setFixedHeight(66)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 10, 12, 10)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        # 0. 左侧选中态微光指示条 (3x30)
        self.accent_bar = QFrame()
        self.accent_bar.setFixedSize(3, 30)
        self.accent_bar.setStyleSheet("background-color: transparent; border-radius: 1px;")
        layout.addWidget(self.accent_bar, stretch=0)

        # 1. 低饱和现代莫兰迪头像徽标 (36x36)
        initial = title[:1].upper() if title else "?"
        bg_color = get_avatar_color(title)
        avatar = QLabel(initial)
        avatar.setFixedSize(36, 36)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar_font = QFont("Segoe UI", 12)
        avatar_font.setBold(True)
        avatar.setFont(avatar_font)
        avatar.setStyleSheet(f"""
            background-color: {bg_color};
            color: #ffffff;
            border-radius: 18px;
        """)
        layout.addWidget(avatar)

        # 2. 标题与账号两行信息垂直布局，支持超长自动省略
        text_layout = QVBoxLayout()
        text_layout.setSpacing(3)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        title_lbl = ElidedLabel(title or "未命名")
        title_font = QFont("Segoe UI", 13)
        title_font.setBold(True)
        title_lbl.setFont(title_font)
        title_lbl.setStyleSheet("color: #f8fafc;")
        text_layout.addWidget(title_lbl)

        acc_text = account if account else "未设置账号"
        acc_lbl = ElidedLabel(acc_text)
        acc_lbl.setStyleSheet("color: #7c8da6; font-size: 11px;")
        text_layout.addWidget(acc_lbl)

        layout.addLayout(text_layout, stretch=1)

        # 3. 矢量星标状态
        if is_favorite:
            star_lbl = QLabel()
            star_lbl.setFixedSize(16, 16)
            star_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            star_lbl.setPixmap(make_pixmap("star_filled", "#fbbf24", 13))
            layout.addWidget(star_lbl, stretch=0)

    def set_selected(self, selected: bool):
        color = "#6366f1" if selected else "transparent"
        self.accent_bar.setStyleSheet(f"background-color: {color}; border-radius: 1px;")


class MainWindow(QMainWindow):
    def __init__(self, db: Database, master_key: bytes):
        super().__init__()
        self.db = db
        self.master_key = master_key

        self.current_filter_type = "__all__"
        self.current_filter_id = None
        self.current_search_kw = ""
        self.current_items: List[Dict[str, Any]] = []
        self.selected_item: Optional[Dict[str, Any]] = None
        self.selected_payload: Optional[Dict[str, Any]] = None
        self.is_pwd_visible = False
        self._is_locked = False
        self._category_name_map: Dict[str, str] = {}

        # 搜索防抖定时器：连续输入时只在停顿后刷新一次列表
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self.reload_item_list)

        # 密码明文自动隐藏定时器
        self._pwd_hide_timer = QTimer(self)
        self._pwd_hide_timer.setSingleShot(True)
        self._pwd_hide_timer.setInterval(PASSWORD_REVEAL_MS)
        self._pwd_hide_timer.timeout.connect(self._hide_password_now)

        # 核心：设置为沉浸式无边框窗口 (Frameless)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)

        self.setWindowTitle("Password Vault - 密码保险箱")
        self.resize(1120, 720)
        self.setMinimumSize(940, 580)

        self._build_ui()
        self.refresh_sidebar()
        self._update_nav_styles()
        self.reload_item_list()

        self._restore_geometry()
        self._install_shortcuts()
        self._setup_idle_lock()

    def _build_ui(self):
        # 根容器 (上下结构: 顶部自定义标题栏 + 主体三栏工作区)
        root_widget = QWidget()
        root_widget.setObjectName("RootWindow")
        self.setCentralWidget(root_widget)
        root_layout = QVBoxLayout(root_widget)
        root_layout.setContentsMargins(1, 1, 1, 1)
        root_layout.setSpacing(0)

        # 1. 顶部自定义一体化标题栏
        self.title_bar = CustomTitleBar(self)
        root_layout.addWidget(self.title_bar)

        # 2. 下部主体区域
        body_widget = QWidget()
        main_layout = QHBoxLayout(body_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ==========================================
        # 2.1 左栏: 导航与分类侧边栏 (SidebarPane)
        # ==========================================
        sidebar = QFrame()
        sidebar.setObjectName("SidebarPane")
        sidebar.setFixedWidth(230)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 16, 12, 14)
        sidebar_layout.setSpacing(4)

        # 安全加密状态指示
        status_box = QHBoxLayout()
        status_dot = QLabel("●")
        status_dot.setStyleSheet("color: #10b981; font-size: 10px;")
        status_box.addWidget(status_dot)
        status_txt = QLabel("AES-256 本地加密存储")
        status_txt.setStyleSheet("color: #64748b; font-size: 11px;")
        status_box.addWidget(status_txt)
        status_box.addStretch()
        sidebar_layout.addLayout(status_box)

        sidebar_layout.addSpacing(10)

        # 快速导航分组
        sec_nav = QLabel("密码库导航")
        sec_nav.setObjectName("SectionHeader")
        sec_nav.setStyleSheet("padding-left: 6px; margin-bottom: 2px;")
        sidebar_layout.addWidget(sec_nav)

        self.nav_all_widget = NavItemWidget("all", "全部密码", 0, lambda: self._select_nav("__all__"))
        sidebar_layout.addWidget(self.nav_all_widget)

        self.nav_fav_widget = NavItemWidget("star", "星标收藏", 0, lambda: self._select_nav("__fav__"))
        sidebar_layout.addWidget(self.nav_fav_widget)

        self.nav_uncat_widget = NavItemWidget("inbox", "未分类", 0, lambda: self._select_nav("__uncategorized__"))
        sidebar_layout.addWidget(self.nav_uncat_widget)

        self.nav_audit_widget = NavItemWidget("shield", "安全检查", 0, self._open_security_audit)
        self.nav_audit_widget.setToolTip("检查弱密码、重复使用与空密码")
        sidebar_layout.addWidget(self.nav_audit_widget)

        sidebar_layout.addSpacing(10)

        # 自定义分类头部与管理图标
        cat_hdr = QHBoxLayout()
        cat_title = QLabel("自定义分类")
        cat_title.setObjectName("SectionHeader")
        cat_title.setStyleSheet("padding-left: 6px;")
        cat_hdr.addWidget(cat_title)
        cat_hdr.addStretch()

        btn_manage_cat = QPushButton()
        btn_manage_cat.setObjectName("GhostButton")
        btn_manage_cat.setToolTip("管理分类")
        btn_manage_cat.setIcon(make_icon("settings", "#7c8da6", 14))
        btn_manage_cat.setIconSize(QSize(14, 14))
        btn_manage_cat.setFixedSize(26, 24)
        btn_manage_cat.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_manage_cat.clicked.connect(self._open_category_manager)
        cat_hdr.addWidget(btn_manage_cat)
        sidebar_layout.addLayout(cat_hdr)

        # 自定义分类列表滚动区域
        self.cats_scroll = QScrollArea()
        self.cats_scroll.setWidgetResizable(True)
        self.cats_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.cats_container = QWidget()
        self.cats_layout = QVBoxLayout(self.cats_container)
        self.cats_layout.setContentsMargins(0, 0, 0, 0)
        self.cats_layout.setSpacing(2)
        self.cats_scroll.setWidget(self.cats_container)
        sidebar_layout.addWidget(self.cats_scroll)

        # 新增分类快速按钮
        btn_add_cat = QPushButton(" 新建分类")
        btn_add_cat.setObjectName("SidebarToolButton")
        btn_add_cat.setIcon(make_icon("plus", "#818cf8", 14))
        btn_add_cat.setIconSize(QSize(14, 14))
        btn_add_cat.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add_cat.setStyleSheet("color: #818cf8; font-weight: 600;")
        btn_add_cat.clicked.connect(self._quick_add_category)
        sidebar_layout.addWidget(btn_add_cat)

        sidebar_layout.addSpacing(4)
        divider = QFrame()
        divider.setObjectName("SidebarDivider")
        sidebar_layout.addWidget(divider)
        sidebar_layout.addSpacing(4)

        # 底部工具入口 (统一左对齐 + 矢量图标)
        btn_gen = QPushButton(" 生成强密码")
        btn_gen.setObjectName("SidebarToolButton")
        btn_gen.setIcon(make_icon("bolt", "#94a3b8", 14))
        btn_gen.setIconSize(QSize(14, 14))
        btn_gen.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_gen.setToolTip("打开独立强密码生成器")
        btn_gen.clicked.connect(self._open_generator_dialog)
        sidebar_layout.addWidget(btn_gen)

        btn_open_folder = QPushButton(" 打开存储目录")
        btn_open_folder.setObjectName("SidebarToolButton")
        btn_open_folder.setIcon(make_icon("folder_open", "#94a3b8", 14))
        btn_open_folder.setIconSize(QSize(14, 14))
        btn_open_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open_folder.setToolTip("在资源管理器中查看 SQLite 数据库文件")
        btn_open_folder.clicked.connect(self._open_data_folder)
        sidebar_layout.addWidget(btn_open_folder)

        btn_backup = QPushButton(" 导出数据库备份")
        btn_backup.setObjectName("SidebarToolButton")
        btn_backup.setIcon(make_icon("backup", "#94a3b8", 14))
        btn_backup.setIconSize(QSize(14, 14))
        btn_backup.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_backup.clicked.connect(self._backup_database)
        sidebar_layout.addWidget(btn_backup)

        btn_restore = QPushButton(" 从备份还原")
        btn_restore.setObjectName("SidebarToolButton")
        btn_restore.setIcon(make_icon("refresh", "#94a3b8", 14))
        btn_restore.setIconSize(QSize(14, 14))
        btn_restore.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_restore.setToolTip("用导出的 .db 备份覆盖当前密码库（会先自动备份当前数据）")
        btn_restore.clicked.connect(self._restore_backup)
        sidebar_layout.addWidget(btn_restore)

        btn_lock = QPushButton(" 立即锁定")
        btn_lock.setObjectName("SidebarDangerToolButton")
        btn_lock.setIcon(make_icon("lock", "#f87171", 14))
        btn_lock.setIconSize(QSize(14, 14))
        btn_lock.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_lock.clicked.connect(self._lock_vault)
        sidebar_layout.addWidget(btn_lock)

        main_layout.addWidget(sidebar)

        # ==========================================
        # 2.2 中栏: 密码条目主从列表 (ListPane, 舒展设计)
        # ==========================================
        list_pane = QFrame()
        list_pane.setObjectName("ListPane")
        list_pane.setFixedWidth(330)
        list_layout = QVBoxLayout(list_pane)
        list_layout.setContentsMargins(12, 14, 12, 12)
        list_layout.setSpacing(10)

        # 搜索框与固定正方形按钮行
        search_row = QHBoxLayout()
        search_row.setSpacing(6)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchInput")
        self.search_input.setPlaceholderText("搜索名称 / 网址 / 账号")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setFixedHeight(36)
        self.search_input.textChanged.connect(self._on_search_changed)

        # 内嵌搜索放大镜矢量图标
        search_icon_lbl = QLabel(self.search_input)
        search_icon_lbl.setPixmap(make_pixmap("search", "#64748b", 14))
        search_icon_lbl.setFixedSize(16, 16)
        search_icon_lbl.move(10, 10)
        search_icon_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        search_row.addWidget(self.search_input)

        btn_top_gen = QPushButton()
        btn_top_gen.setObjectName("SquareToolButton")
        btn_top_gen.setToolTip("生成强密码")
        btn_top_gen.setIcon(make_icon("bolt", "#818cf8", 16))
        btn_top_gen.setIconSize(QSize(16, 16))
        btn_top_gen.setFixedSize(36, 36)
        btn_top_gen.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_top_gen.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        btn_top_gen.clicked.connect(self._open_generator_dialog)
        search_row.addWidget(btn_top_gen)

        btn_add = QPushButton()
        btn_add.setObjectName("SquareAddButton")
        btn_add.setToolTip("添加新密码条目")
        btn_add.setIcon(make_icon("plus", "#ffffff", 16))
        btn_add.setIconSize(QSize(16, 16))
        btn_add.setFixedSize(36, 36)
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        btn_add.clicked.connect(self._open_add_dialog)
        search_row.addWidget(btn_add)
        list_layout.addLayout(search_row)

        # 当前过滤类别与统计行
        self.list_header_lbl = QLabel("全部密码 · 0")
        self.list_header_lbl.setObjectName("MutedLabel")
        self.list_header_lbl.setStyleSheet("font-size: 11px; padding-left: 2px;")
        list_layout.addWidget(self.list_header_lbl)

        # 中栏列表栈：有数据时展示列表，无数据时展示居中提示
        self.list_stack = QStackedWidget()

        self.items_list_widget = QListWidget()
        self.items_list_widget.setObjectName("VaultItemList")
        self.items_list_widget.currentRowChanged.connect(self._on_item_selection_changed)
        self.list_stack.addWidget(self.items_list_widget)

        list_empty_page = QWidget()
        list_empty_layout = QVBoxLayout(list_empty_page)
        list_empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.list_empty_lbl = QLabel("暂无密码条目")
        self.list_empty_lbl.setObjectName("MutedLabel")
        self.list_empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.list_empty_lbl.setStyleSheet("color: #5b6d87; font-size: 12px;")
        list_empty_layout.addWidget(self.list_empty_lbl)
        self.list_stack.addWidget(list_empty_page)

        list_layout.addWidget(self.list_stack)

        main_layout.addWidget(list_pane)

        # ==========================================
        # 2.3 右栏: 沉浸式条目详情面板 (DetailPane)
        # ==========================================
        self.detail_pane = QFrame()
        self.detail_pane.setObjectName("DetailPane")
        self.detail_layout = QVBoxLayout(self.detail_pane)
        self.detail_layout.setContentsMargins(0, 0, 0, 0)
        self.detail_layout.setSpacing(0)

        # 使用 StackedWidget 切换【空状态】和【详情内容】
        self.detail_stack = QStackedWidget()

        # 空状态页
        empty_page = QWidget()
        empty_layout = QVBoxLayout(empty_page)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(14)

        empty_icon = QLabel()
        empty_icon.setFixedSize(72, 72)
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        _icon_path = get_asset_path("app.png")
        if os.path.exists(_icon_path):
            _pix = QPixmap(_icon_path).scaled(72, 72, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            empty_icon.setPixmap(_pix)
            empty_icon.setStyleSheet("background: transparent;")
        else:
            empty_icon.setText("🛡️")
            empty_icon.setStyleSheet("font-size: 56px;")
        empty_layout.addWidget(empty_icon, alignment=Qt.AlignmentFlag.AlignCenter)

        self.empty_title = QLabel("请选择一个密码条目")
        empty_title_font = QFont("Segoe UI", 16)
        empty_title_font.setBold(True)
        self.empty_title.setFont(empty_title_font)
        self.empty_title.setStyleSheet("color: #cbd5e1;")
        empty_layout.addWidget(self.empty_title, alignment=Qt.AlignmentFlag.AlignCenter)

        self.empty_desc = QLabel("从左侧列表点击查看详情，或点击上方【＋】添加新凭据。")
        self.empty_desc.setObjectName("MutedLabel")
        self.empty_desc.setStyleSheet("font-size: 13px;")
        self.empty_desc.setWordWrap(True)
        self.empty_desc.setFixedWidth(430)
        self.empty_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(self.empty_desc, alignment=Qt.AlignmentFlag.AlignCenter)

        empty_btns = QHBoxLayout()
        empty_btns.setSpacing(10)
        empty_btns.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_empty_add = QPushButton(" 新建密码条目")
        self.btn_empty_add.setObjectName("PrimaryButton")
        self.btn_empty_add.setIcon(make_icon("plus", "#ffffff", 14))
        self.btn_empty_add.setIconSize(QSize(14, 14))
        self.btn_empty_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_empty_add.setFixedHeight(34)
        self.btn_empty_add.clicked.connect(self._open_add_dialog)
        empty_btns.addWidget(self.btn_empty_add)

        self.btn_empty_gen = QPushButton(" 打开密码生成器")
        self.btn_empty_gen.setObjectName("ActionButton")
        self.btn_empty_gen.setIcon(make_icon("bolt", "#818cf8", 14))
        self.btn_empty_gen.setIconSize(QSize(14, 14))
        self.btn_empty_gen.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_empty_gen.clicked.connect(self._open_generator_dialog)
        self.btn_empty_gen.setFixedSize(160, 34)
        empty_btns.addWidget(self.btn_empty_gen)

        empty_layout.addLayout(empty_btns)

        self.detail_stack.addWidget(empty_page)

        # 详情内容页
        detail_view_page = QWidget()
        detail_view_layout = QVBoxLayout(detail_view_page)
        detail_view_layout.setContentsMargins(32, 28, 32, 24)
        detail_view_layout.setSpacing(18)

        # 头部: 柔和商务大头像 + 标题 + 分类 Badge + 操作动作
        hdr_row = QHBoxLayout()
        hdr_row.setSpacing(14)

        self.detail_avatar = QLabel("A")
        self.detail_avatar.setFixedSize(46, 46)
        self.detail_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        d_font = QFont("Segoe UI", 16)
        d_font.setBold(True)
        self.detail_avatar.setFont(d_font)
        self.detail_avatar.setStyleSheet("background: #3b82f6; color: white; border-radius: 23px;")
        hdr_row.addWidget(self.detail_avatar)

        title_vbox = QVBoxLayout()
        title_vbox.setSpacing(4)
        self.detail_title = ElidedLabel("标题")
        self.detail_title.setObjectName("DetailTitle")
        title_vbox.addWidget(self.detail_title)

        self.detail_category_badge = QLabel("未分类")
        self.detail_category_badge.setObjectName("CategoryBadge")
        title_vbox.addWidget(self.detail_category_badge, alignment=Qt.AlignmentFlag.AlignLeft)
        hdr_row.addLayout(title_vbox, stretch=1)

        # 右侧操作按钮组 (统一矢量图标药丸风格)
        self.btn_detail_fav = QPushButton(" 收藏")
        self.btn_detail_fav.setObjectName("ActionButton")
        self.btn_detail_fav.setIcon(make_icon("star", "#cbd5e1", 13))
        self.btn_detail_fav.setIconSize(QSize(13, 13))
        self.btn_detail_fav.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_detail_fav.clicked.connect(self._toggle_current_favorite)
        hdr_row.addWidget(self.btn_detail_fav)

        btn_detail_edit = QPushButton(" 编辑")
        btn_detail_edit.setObjectName("ActionButton")
        btn_detail_edit.setIcon(make_icon("edit", "#cbd5e1", 13))
        btn_detail_edit.setIconSize(QSize(13, 13))
        btn_detail_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_detail_edit.clicked.connect(self._edit_current_item)
        hdr_row.addWidget(btn_detail_edit)

        btn_detail_del = QPushButton(" 删除")
        btn_detail_del.setObjectName("ActionDangerButton")
        btn_detail_del.setIcon(make_icon("trash", "#fca5a5", 13))
        btn_detail_del.setIconSize(QSize(13, 13))
        btn_detail_del.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_detail_del.clicked.connect(self._delete_current_item)
        hdr_row.addWidget(btn_detail_del)

        detail_view_layout.addLayout(hdr_row)

        hdr_divider = QFrame()
        hdr_divider.setObjectName("DetailHeaderDivider")
        detail_view_layout.addWidget(hdr_divider)

        # 中部滚动区域 (分组凭据大卡片 + 备注卡片)
        content_scroll = QScrollArea()
        content_scroll.setWidgetResizable(True)
        content_scroll.setFrameShape(QFrame.Shape.NoFrame)
        content_widget = QWidget()
        self.cards_layout = QVBoxLayout(content_widget)
        self.cards_layout.setContentsMargins(0, 4, 0, 8)
        self.cards_layout.setSpacing(14)

        # 分组凭据大卡片 (账号 / 密码 / 网址，内部 1px 分隔线)
        self.cred_group_card = QFrame()
        self.cred_group_card.setObjectName("DetailGroupCard")
        group_box = QVBoxLayout(self.cred_group_card)
        group_box.setContentsMargins(0, 0, 0, 0)
        group_box.setSpacing(0)

        # 1. 账号行
        self.card_account = QWidget()
        acc_box = QVBoxLayout(self.card_account)
        acc_box.setContentsMargins(20, 15, 20, 15)
        acc_box.setSpacing(7)

        lbl_acc_tag = QLabel("账号 / 用户名")
        lbl_acc_tag.setObjectName("MutedLabel")
        acc_box.addWidget(lbl_acc_tag)

        acc_val_row = QHBoxLayout()
        acc_val_row.setSpacing(8)
        self.val_account = ElidedLabel("未设置")
        self.val_account.setObjectName("DetailFieldValue")
        self.val_account.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        acc_val_row.addWidget(self.val_account, stretch=1)

        btn_copy_acc = QPushButton(" 复制账号")
        btn_copy_acc.setObjectName("ActionButton")
        btn_copy_acc.setIcon(make_icon("copy", "#cbd5e1", 13))
        btn_copy_acc.setIconSize(QSize(13, 13))
        btn_copy_acc.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copy_acc.setFixedHeight(28)
        btn_copy_acc.clicked.connect(self._copy_account)
        acc_val_row.addWidget(btn_copy_acc)
        acc_box.addLayout(acc_val_row)
        group_box.addWidget(self.card_account)

        pwd_divider = QFrame()
        pwd_divider.setObjectName("DetailFieldDivider")
        group_box.addWidget(pwd_divider)

        # 2. 密码凭据行 (支持彩色字符分类着色 + 强度胶囊与迷你分段条)
        self.card_password = QWidget()
        pwd_box = QVBoxLayout(self.card_password)
        pwd_box.setContentsMargins(20, 15, 20, 15)
        pwd_box.setSpacing(7)

        pwd_header = QHBoxLayout()
        pwd_header.setSpacing(8)
        lbl_pwd_tag = QLabel("密码凭据")
        lbl_pwd_tag.setObjectName("MutedLabel")
        pwd_header.addWidget(lbl_pwd_tag)

        self.val_strength = QLabel("极强")
        self.val_strength.setObjectName("StrengthPill")
        pwd_header.addWidget(self.val_strength)

        self.strength_mini_bar = StrengthMiniBar()
        pwd_header.addWidget(self.strength_mini_bar)
        pwd_header.addStretch()
        pwd_box.addLayout(pwd_header)

        pwd_val_row = QHBoxLayout()
        pwd_val_row.setSpacing(8)
        self.val_password = PasswordDisplayLabel(base_pt=15)
        v_pwd_font = QFont("Consolas, Courier New, monospace", 15)
        v_pwd_font.setBold(True)
        self.val_password.setFont(v_pwd_font)
        pwd_val_row.addWidget(self.val_password, stretch=1)

        self.btn_toggle_pwd = QPushButton(" 显示")
        self.btn_toggle_pwd.setObjectName("ActionButton")
        self.btn_toggle_pwd.setIcon(make_icon("eye", "#cbd5e1", 13))
        self.btn_toggle_pwd.setIconSize(QSize(13, 13))
        self.btn_toggle_pwd.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle_pwd.setFixedHeight(28)
        self.btn_toggle_pwd.clicked.connect(self._toggle_pwd_visibility)
        pwd_val_row.addWidget(self.btn_toggle_pwd)

        btn_copy_pwd = QPushButton(" 复制密码")
        btn_copy_pwd.setObjectName("ActionPrimaryButton")
        btn_copy_pwd.setIcon(make_icon("copy", "#93c5fd", 13))
        btn_copy_pwd.setIconSize(QSize(13, 13))
        btn_copy_pwd.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copy_pwd.setFixedHeight(28)
        btn_copy_pwd.clicked.connect(self._copy_password)
        pwd_val_row.addWidget(btn_copy_pwd)
        pwd_box.addLayout(pwd_val_row)
        group_box.addWidget(self.card_password)

        self.url_divider = QFrame()
        self.url_divider.setObjectName("DetailFieldDivider")
        group_box.addWidget(self.url_divider)

        # 3. 网址行
        self.card_url = QWidget()
        url_box = QVBoxLayout(self.card_url)
        url_box.setContentsMargins(20, 15, 20, 15)
        url_box.setSpacing(7)

        lbl_url_tag = QLabel("登录网址 (URL)")
        lbl_url_tag.setObjectName("MutedLabel")
        url_box.addWidget(lbl_url_tag)

        url_val_row = QHBoxLayout()
        url_val_row.setSpacing(8)
        self.val_url = ElidedLabel("")
        self.val_url.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.val_url.setStyleSheet("color: #818cf8; font-size: 14px; text-decoration: underline;")
        url_val_row.addWidget(self.val_url, stretch=1)

        btn_open_url = QPushButton(" 打开网址")
        btn_open_url.setObjectName("ActionButton")
        btn_open_url.setIcon(make_icon("external", "#cbd5e1", 13))
        btn_open_url.setIconSize(QSize(13, 13))
        btn_open_url.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open_url.setFixedHeight(28)
        btn_open_url.clicked.connect(self._open_current_url)
        url_val_row.addWidget(btn_open_url)
        url_box.addLayout(url_val_row)
        group_box.addWidget(self.card_url)

        self.cards_layout.addWidget(self.cred_group_card)

        # 4. 备注卡片
        self.card_notes = QFrame()
        self.card_notes.setObjectName("DetailCard")
        notes_box = QVBoxLayout(self.card_notes)
        notes_box.setContentsMargins(20, 14, 20, 14)
        notes_box.setSpacing(8)

        lbl_notes_tag = QLabel("备注信息")
        lbl_notes_tag.setObjectName("MutedLabel")
        notes_box.addWidget(lbl_notes_tag)

        self.val_notes = QLabel("")
        self.val_notes.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.val_notes.setWordWrap(True)
        self.val_notes.setStyleSheet("color: #cbd5e1; font-size: 13px; line-height: 1.5;")
        notes_box.addWidget(self.val_notes)
        self.cards_layout.addWidget(self.card_notes)

        # 底部元信息
        self.val_timestamps = QLabel("")
        self.val_timestamps.setObjectName("MutedLabel")
        self.val_timestamps.setStyleSheet("font-size: 11px; margin-top: 8px;")
        self.cards_layout.addWidget(self.val_timestamps)

        self.cards_layout.addStretch()
        content_scroll.setWidget(content_widget)
        detail_view_layout.addWidget(content_scroll)

        self.detail_stack.addWidget(detail_view_page)
        self.detail_layout.addWidget(self.detail_stack)

        # 底部居中悬浮 Toast 胶囊（不占用流式布局高度，避免弹出抖动）
        self.toast_label = QLabel("", self.detail_pane)
        self.toast_label.setObjectName("FloatingToast")
        self.toast_label.setFixedHeight(32)
        self.toast_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.toast_label.hide()
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self.toast_label.hide)

        main_layout.addWidget(self.detail_pane)
        root_layout.addWidget(body_widget)

    # ==========================================
    # 侧边栏与过滤交互 (左右对齐胶囊徽章)
    # ==========================================
    def refresh_sidebar(self):
        counts = self.db.get_counts()
        self.nav_all_widget.set_count(counts['total'])
        self.nav_fav_widget.set_count(counts['favorites'])
        self.nav_uncat_widget.set_count(counts['uncategorized'])
        issue_count = self._count_security_issues()
        self.nav_audit_widget.set_count(issue_count, alert=(issue_count > 0))

        # 刷新自定义分类列表
        while self.cats_layout.count():
            child = self.cats_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        categories = self.db.get_categories()
        self._category_name_map = {cat["id"]: cat["name"] for cat in categories}
        for cat in categories:
            cat_id = cat["id"]
            widget = NavItemWidget(
                "folder",
                cat["name"],
                cat["item_count"],
                lambda cid=cat_id: self._select_category(cid),
                cat_id=cat_id
            )
            if self.current_filter_type == "category" and self.current_filter_id == cat_id:
                widget.set_active(True)
            self.cats_layout.addWidget(widget)
        self.cats_layout.addStretch()

    def _select_nav(self, nav_type: str):
        self.current_filter_type = nav_type
        self.current_filter_id = None
        self._update_nav_styles()
        self.reload_item_list()

    def _select_category(self, cat_id: str):
        self.current_filter_type = "category"
        self.current_filter_id = cat_id
        self._update_nav_styles()
        self.reload_item_list()

    def _update_nav_styles(self):
        self.nav_all_widget.set_active(self.current_filter_type == "__all__")
        self.nav_fav_widget.set_active(self.current_filter_type == "__fav__")
        self.nav_uncat_widget.set_active(self.current_filter_type == "__uncategorized__")

        for i in range(self.cats_layout.count()):
            item_widget = self.cats_layout.itemAt(i).widget()
            if isinstance(item_widget, NavItemWidget):
                is_active = (
                    self.current_filter_type == "category"
                    and item_widget.cat_id == self.current_filter_id
                )
                item_widget.set_active(is_active)

    def _quick_add_category(self):
        from PyQt6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "新建自定义分类", "请输入分类名称:")
        if ok and name.strip():
            try:
                self.db.add_category(name.strip())
                self.refresh_sidebar()
                self.show_toast(f"✓ 已新建分类: {name.strip()}")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"创建分类失败: {str(e)}")

    def _open_category_manager(self):
        dlg = CategoryManageDialog(self.db, self)
        dlg.categories_changed.connect(lambda: (self.refresh_sidebar(), self.reload_item_list()))
        # 仅调整顺序时不需要重建条目列表，刷新侧边栏即可
        dlg.order_changed.connect(self.refresh_sidebar)
        dlg.exec()

    # ==========================================
    # 安全检查与空状态
    # ==========================================
    def _count_security_issues(self) -> int:
        """统计存在弱密码/重复/空密码的条目数，用于侧边栏徽章"""
        if not self.master_key:
            return 0
        try:
            return len(audit_vault(self.db, self.master_key)["problems"])
        except Exception:
            return 0

    def _open_security_audit(self):
        if not self.master_key:
            return
        dlg = SecurityAuditDialog(self.db, self.master_key, self)
        self._center_dialog_on_screen(dlg)
        if dlg.exec() == SecurityAuditDialog.DialogCode.Accepted and dlg.chosen_item_id:
            self._jump_to_item(dlg.chosen_item_id)
        self.refresh_sidebar()

    def _jump_to_item(self, item_id: str):
        """跳出当前筛选/搜索，直接定位到指定条目"""
        self.current_filter_type = "__all__"
        self.current_filter_id = None
        self.current_search_kw = ""
        self._search_timer.stop()
        self.search_input.blockSignals(True)
        self.search_input.clear()
        self.search_input.blockSignals(False)
        self._update_nav_styles()
        self.reload_item_list(preferred_id=item_id)

    def _get_current_view_label(self) -> str:
        if self.current_search_kw:
            return "搜索结果"
        if self.current_filter_type == "__all__":
            return "全部密码"
        if self.current_filter_type == "__fav__":
            return "星标收藏"
        if self.current_filter_type == "__uncategorized__":
            return "未分类"
        if self.current_filter_type == "category":
            return self._category_name_map.get(self.current_filter_id, "分类条目")
        return "条目列表"

    def _update_empty_state(self):
        """区分"库里还没有数据"与"当前筛选/搜索没有命中"两种空状态"""
        if self.current_search_kw:
            self.empty_title.setText("没有匹配的条目")
            self.empty_desc.setText(
                f"没有找到包含「{self.current_search_kw}」的名称、网址、账号或分类，换个关键词试试。"
            )
            self.list_empty_lbl.setText("没有匹配的搜索结果")
        elif self.current_filter_type == "__fav__":
            self.empty_title.setText("还没有星标条目")
            self.empty_desc.setText("在任意条目详情页点击【收藏】，即可在这里快速找到它。")
            self.list_empty_lbl.setText("暂无星标条目")
        elif self.current_filter_type == "__uncategorized__":
            self.empty_title.setText("没有未分类的条目")
            self.empty_desc.setText("所有密码都已经归入具体分类了。")
            self.list_empty_lbl.setText("暂无未分类条目")
        elif self.current_filter_type == "category":
            self.empty_title.setText("该分类下还没有条目")
            self.empty_desc.setText("点击下方按钮或中栏右上角的【＋】新建条目，也可以将已有条目移入该分类。")
            self.list_empty_lbl.setText("该分类下暂无条目")
        else:
            self.empty_title.setText("还没有任何密码条目")
            self.empty_desc.setText("点击下方按钮或中栏右上角的【＋】添加第一条密码，开始使用保险箱。")
            self.list_empty_lbl.setText("还没有任何密码条目")

        show_actions = not self.current_search_kw and self.current_filter_type in ("__all__", "category")
        self.btn_empty_add.setVisible(show_actions)
        self.btn_empty_gen.setVisible(
            self.current_filter_type == "__all__" and not self.current_search_kw
        )

    # ==========================================
    # 中栏条目列表逻辑 (舒展高度 66px 杜绝挤压)
    # ==========================================
    def _on_search_changed(self, text: str):
        self.current_search_kw = text.strip()
        # 防抖：连续输入期间不刷新，停顿 180ms 后才重建列表
        self._search_timer.start(SEARCH_DEBOUNCE_MS)

    def reload_item_list(self, preferred_id: Optional[str] = None):
        """
        重建中栏条目列表。
        preferred_id 为空时沿用当前选中条目的 id，从而在收藏/编辑/收藏切换后保持选中位置不跳动。
        """
        if preferred_id is None and self.selected_item:
            preferred_id = self.selected_item.get("id")

        # 已锁库时不要再解密（搜索防抖定时器可能在锁定瞬间触发）
        if not self.master_key:
            return

        self.items_list_widget.clear()

        is_fav = (self.current_filter_type == "__fav__")
        cid = None
        if self.current_filter_type == "category":
            cid = self.current_filter_id
        elif self.current_filter_type == "__uncategorized__":
            cid = "__uncategorized__"

        # 账号是密文，SQL 无法检索，所以先按分类/收藏取出候选，再在内存里统一过滤。
        # 顺带把解密结果复用给列表渲染，避免同一条目解密两次。
        rows = self.db.list_items(category_id=cid, search_kw=None, favorite_only=is_fav)

        matches: List[Any] = []
        for row in rows:
            payload = CryptoManager.decrypt_payload(
                self.master_key, row["encrypted_payload"], row["iv"]
            ) or {}
            account = payload.get("account", "")
            if matches_search(row, account, self.current_search_kw):
                matches.append((row, account))

        self.current_items = [row for row, _ in matches]
        total_items = len(self.current_items)
        self.list_header_lbl.setText(f"{self._get_current_view_label()} · {total_items}")

        if not self.current_items:
            self.selected_item = None
            self.selected_payload = None
            self._update_empty_state()
            self.list_stack.setCurrentIndex(1)
            self.detail_stack.setCurrentIndex(0)
            return

        self.list_stack.setCurrentIndex(0)
        # 遍历填充列表控件，显式绑定 66px 舒展高度
        for row, account in matches:
            list_item = QListWidgetItem()
            list_item.setSizeHint(QSize(290, 66))
            self.items_list_widget.addItem(list_item)

            widget = ItemListItemWidget(row["title"], account, bool(row.get("is_favorite")))
            self.items_list_widget.setItemWidget(list_item, widget)

        # 尽量还原原先选中的条目，找不到时回退到第一项
        target_row = 0
        if preferred_id:
            for idx, item in enumerate(self.current_items):
                if item["id"] == preferred_id:
                    target_row = idx
                    break
        self.items_list_widget.setCurrentRow(target_row)

    def _on_item_selection_changed(self, row: int):
        for i in range(self.items_list_widget.count()):
            w = self.items_list_widget.itemWidget(self.items_list_widget.item(i))
            if isinstance(w, ItemListItemWidget):
                w.set_selected(i == row)

        if row < 0 or row >= len(self.current_items):
            self.detail_stack.setCurrentIndex(0)
            self.selected_item = None
            self.selected_payload = None
            return

        item = self.current_items[row]
        self.selected_item = item
        self.selected_payload = CryptoManager.decrypt_payload(
            self.master_key,
            item["encrypted_payload"],
            item["iv"]
        ) or {"account": "", "password": "", "notes": ""}

        self._pwd_hide_timer.stop()
        self.is_pwd_visible = False
        self._render_detail_panel()
        self.detail_stack.setCurrentIndex(1)

    # ==========================================
    # 右栏详情面板渲染与操作 (纯净通透，文字无黑条)
    # ==========================================
    def _render_detail_panel(self):
        if not self.selected_item or not self.selected_payload:
            return

        title = self.selected_item.get("title", "未命名")
        self.detail_title.setText(title)

        # 头像 (低饱和莫兰迪冷色)
        initial = title[:1].upper() if title else "?"
        bg_color = get_avatar_color(title)
        self.detail_avatar.setText(initial)
        self.detail_avatar.setStyleSheet(f"background-color: {bg_color}; color: #ffffff; border-radius: 23px;")

        # 分类
        cat_name = self.selected_item.get("category_name")
        self.detail_category_badge.setText(cat_name if cat_name else "未分类")

        # 星标按钮（使用动态属性保留悬停交互态）
        is_fav = bool(self.selected_item.get("is_favorite"))
        self.btn_detail_fav.setText(" 已收藏" if is_fav else " 收藏")
        self.btn_detail_fav.setIcon(make_icon("star_filled" if is_fav else "star", "#fbbf24" if is_fav else "#cbd5e1", 13))
        self.btn_detail_fav.setProperty("favorited", "true" if is_fav else "false")
        self.btn_detail_fav.style().unpolish(self.btn_detail_fav)
        self.btn_detail_fav.style().polish(self.btn_detail_fav)

        # 账号 (无嵌套黑条，纯净展示大号明文)
        acc = self.selected_payload.get("account", "")
        self.val_account.setText(acc if acc else "(未设置账号)")

        # 密码
        self.val_password.set_masked()
        self.btn_toggle_pwd.setText(" 显示")
        self.btn_toggle_pwd.setIcon(make_icon("eye", "#cbd5e1", 13))
        pwd = self.selected_payload.get("password", "")
        score, label, color = PasswordGenerator.evaluate_strength(pwd)
        qcol = QColor(color)
        pill_bg = f"rgba({qcol.red()}, {qcol.green()}, {qcol.blue()}, 0.14)"
        pill_bd = f"rgba({qcol.red()}, {qcol.green()}, {qcol.blue()}, 0.42)"
        self.val_strength.setText(label)
        self.val_strength.setStyleSheet(
            f"color: {color}; background-color: {pill_bg}; border: 1px solid {pill_bd};"
            f" border-radius: 9px; padding: 1px 8px; font-size: 11px; font-weight: 600;"
        )
        self.strength_mini_bar.set_strength(score, color)

        # URL
        url = self.selected_item.get("url", "")
        if url:
            self.val_url.setText(url)
            self.url_divider.show()
            self.card_url.show()
        else:
            self.url_divider.hide()
            self.card_url.hide()

        # 备注
        notes = self.selected_payload.get("notes", "")
        if notes:
            self.val_notes.setText(notes)
            self.card_notes.show()
        else:
            self.card_notes.hide()

        # 时间戳
        updated = self.selected_item.get("updated_at", "")
        if updated:
            self.val_timestamps.setText(f"最近更新: {updated[:19].replace('T', ' ')}")
        else:
            self.val_timestamps.setText("")

    def _toggle_pwd_visibility(self):
        if not self.selected_payload:
            return
        self.is_pwd_visible = not self.is_pwd_visible
        if self.is_pwd_visible:
            self.val_password.set_plain_password(self.selected_payload.get("password", ""))
            self.btn_toggle_pwd.setText(" 隐藏")
            self.btn_toggle_pwd.setIcon(make_icon("eye_off", "#cbd5e1", 13))
            # 明文最多展示 30 秒，避免离开工位后密码一直挂在屏幕上
            self._pwd_hide_timer.start()
        else:
            self._hide_password_now()

    def _hide_password_now(self):
        """立即把密码恢复为掩码状态（切换条目、失焦、超时都会调用）"""
        self._pwd_hide_timer.stop()
        if not self.is_pwd_visible:
            return
        self.is_pwd_visible = False
        self.val_password.set_masked()
        self.btn_toggle_pwd.setText(" 显示")
        self.btn_toggle_pwd.setIcon(make_icon("eye", "#cbd5e1", 13))

    def changeEvent(self, event):
        # 窗口失去焦点（例如切到别的程序）时立刻收起明文密码
        if event.type() == QEvent.Type.ActivationChange and not self.isActiveWindow():
            self._hide_password_now()
        super().changeEvent(event)

    def _copy_account(self):
        account = self.selected_payload.get("account") if self.selected_payload else None
        if not account:
            self.show_toast("! 该条目未设置账号")
            return
        timeout_ms = copy_secret(account)
        self.show_toast(f"✓ 账号已复制，{timeout_ms // 1000} 秒后自动清除")

    def _copy_password(self):
        password = self.selected_payload.get("password") if self.selected_payload else None
        if not password:
            self.show_toast("! 该条目未设置密码")
            return
        timeout_ms = copy_secret(password)
        self.show_toast(f"✓ 密码已复制，{timeout_ms // 1000} 秒后自动清除")

    def _open_current_url(self):
        if self.selected_item and self.selected_item.get("url"):
            url = self.selected_item["url"]
            if not url.startswith("http://") and not url.startswith("https://"):
                url = "https://" + url
            QDesktopServices.openUrl(QUrl(url))

    def _toggle_current_favorite(self):
        if not self.selected_item:
            return
        new_state = self.db.toggle_favorite(self.selected_item["id"])
        self.selected_item["is_favorite"] = 1 if new_state else 0
        self.refresh_sidebar()
        self.reload_item_list()

    def _open_add_dialog(self):
        cats = self.db.get_categories()
        dlg = ItemEditDialog(cats, parent=self)
        if dlg.exec() == ItemEditDialog.DialogCode.Accepted and dlg.result_data:
            data = dlg.result_data
            ciphertext, iv = CryptoManager.encrypt_payload(self.master_key, data["payload"])
            self.db.add_item(
                title=data["title"],
                category_id=data["category_id"],
                url=data["url"],
                encrypted_payload=ciphertext,
                iv=iv
            )
            self.refresh_sidebar()
            self.reload_item_list()
            self.show_toast(f"✓ 已添加条目: {data['title']}")

    def _edit_current_item(self):
        if not self.selected_item or not self.selected_payload:
            return
        cats = self.db.get_categories()
        dlg = ItemEditDialog(
            cats,
            item_data={
                "title": self.selected_item["title"],
                "category_id": self.selected_item["category_id"],
                "url": self.selected_item["url"],
                "payload": self.selected_payload
            },
            parent=self
        )
        if dlg.exec() == ItemEditDialog.DialogCode.Accepted and dlg.result_data:
            data = dlg.result_data
            ciphertext, iv = CryptoManager.encrypt_payload(self.master_key, data["payload"])
            self.db.update_item(
                item_id=self.selected_item["id"],
                title=data["title"],
                category_id=data["category_id"],
                url=data["url"],
                encrypted_payload=ciphertext,
                iv=iv
            )
            self.refresh_sidebar()
            self.reload_item_list()
            self.show_toast(f"✓ 已更新条目: {data['title']}")

    def _delete_current_item(self):
        if not self.selected_item:
            return
        title = self.selected_item.get("title", "")
        confirm = QMessageBox.question(
            self,
            "删除确认",
            f"确定要彻底删除密码条目【{title}】吗？此操作无法撤销。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if confirm == QMessageBox.StandardButton.Yes:
            self.db.delete_item(self.selected_item["id"])
            self.refresh_sidebar()
            self.reload_item_list()
            self.show_toast(f"✓ 已删除条目: {title}")

    def _open_generator_dialog(self):
        dlg = GeneratorDialog(self)
        dlg.exec()

    def _open_data_folder(self):
        folder = os.path.dirname(self.db.db_path)
        if os.path.exists(folder):
            os.startfile(folder)
        else:
            QMessageBox.information(self, "提示", f"数据目录尚未创建:\n{folder}")

    def _backup_database(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_path = os.path.join(
            os.path.dirname(self.db.db_path), f"vault_backup_{timestamp}.db"
        )
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出加密数据库备份",
            default_path,
            "SQLite 数据库 (*.db);;所有文件 (*.*)"
        )
        if not save_path:
            return
        try:
            # 走 SQLite 在线备份 API，保证导出的是事务一致快照
            self.db.export_backup(save_path)
            ok, message = validate_vault_file(save_path)
            if not ok:
                QMessageBox.warning(self, "备份可能不完整", f"导出文件校验未通过：\n{message}")
                return
            QMessageBox.information(
                self, "备份成功", f"数据库已安全导出至：\n{save_path}\n\n{message}"
            )
        except Exception as e:
            QMessageBox.critical(self, "备份失败", f"导出出错: {str(e)}")

    def _restore_backup(self):
        start_dir = os.path.dirname(self.db.db_path)
        path, _ = QFileDialog.getOpenFileName(
            self, "选择要还原的备份文件", start_dir,
            "SQLite 数据库 (*.db);;所有文件 (*.*)"
        )
        if not path:
            return

        ok, message = validate_vault_file(path)
        if not ok:
            QMessageBox.critical(self, "无法还原", f"该文件不能作为备份使用：\n{message}")
            return

        confirm = QMessageBox.warning(
            self,
            "确认还原",
            f"即将用这份备份覆盖当前密码库。\n\n备份内容：{message}\n"
            f"备份文件：{path}\n\n"
            "还原前会自动为当前数据库保存一份安全副本；"
            "还原后需要用该备份当时的主密码重新解锁。\n\n确定继续吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            safety_copy = self.db.restore_from(path)
        except Exception as e:
            QMessageBox.critical(self, "还原失败", f"还原过程中出错：\n{str(e)}")
            return

        QMessageBox.information(
            self,
            "还原完成",
            f"备份已还原。\n\n还原前的数据库已另存为：\n{safety_copy}\n\n"
            "请使用该备份当时的主密码重新解锁。",
        )
        # 盐值与校验密文都变了，必须清空当前密钥并强制重新解锁
        self.master_key = None
        self._lock_vault()

    # ==========================================
    # 空闲自动锁定与内存清理
    # ==========================================
    def _setup_idle_lock(self):
        """启动空闲计时器，并接管应用级输入事件用于复位计时"""
        self._last_activity_ts = 0.0
        self._idle_timer = QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.setInterval(IDLE_LOCK_SECONDS * 1000)
        self._idle_timer.timeout.connect(self._on_idle_timeout)
        self._idle_timer.start()
        QApplication.instance().installEventFilter(self)

    def eventFilter(self, obj, event):
        et = event.type()
        if et in (
            QEvent.Type.MouseButtonPress,
            QEvent.Type.MouseButtonRelease,
            QEvent.Type.MouseMove,
            QEvent.Type.KeyPress,
            QEvent.Type.Wheel,
            QEvent.Type.FocusIn,
        ):
            if not self._is_locked and self.isVisible():
                # 1 秒节流：鼠标移动每秒触发几十次，无需每次都重置计时器
                now = time.monotonic()
                if now - self._last_activity_ts >= 1.0:
                    self._last_activity_ts = now
                    self._idle_timer.start()
        return super().eventFilter(obj, event)

    def _on_idle_timeout(self):
        if self._is_locked:
            return
        # 弹窗编辑途中不打断用户，顺延一个完整周期
        if QApplication.activeModalWidget() is not None:
            self._idle_timer.start()
            return
        self._lock_vault(auto=True)

    def _wipe_sensitive_state(self):
        """清空内存中的明文与界面残留，避免锁定后仍可从内存读到密码"""
        self.selected_item = None
        self.selected_payload = None
        self.current_items = []
        self.is_pwd_visible = False
        self._pwd_hide_timer.stop()
        self.items_list_widget.clear()
        self.list_stack.setCurrentIndex(1)
        self.detail_stack.setCurrentIndex(0)
        self.val_account.setText("")
        self.val_password.set_masked()
        self.val_notes.setText("")
        self.val_url.setText("")
        self.list_header_lbl.setText(f"{self._get_current_view_label()} · 0")

    def _lock_vault(self, auto: bool = False):
        if self._is_locked:
            return
        self._is_locked = True
        self._idle_timer.stop()

        # 锁库即清剪贴板，防止密码遗留在系统剪贴板
        clear_secret()
        self._wipe_sensitive_state()
        self.master_key = None
        self.hide()

        meta = self.db.get_vault_meta()
        salt = meta["master_salt"]
        verifier_ciphertext = meta["verifier_ciphertext"]
        verifier_iv = meta["verifier_iv"]

        dlg = MasterKeyDialog(is_first_time=False)
        if auto:
            dlg.show_error("已因长时间无操作自动锁定，请重新输入主密码")
        self._center_dialog_on_screen(dlg)
        while True:
            if dlg.exec() != MasterKeyDialog.DialogCode.Accepted:
                QApplication.quit()
                return

            input_pwd = dlg.master_password
            key = CryptoManager.derive_key(input_pwd, salt)
            if CryptoManager.verify_master_password(key, verifier_ciphertext, verifier_iv):
                self.master_key = key
                self._is_locked = False
                self.show()
                self.refresh_sidebar()
                self.reload_item_list()
                self._idle_timer.start()
                self.show_toast("✓ 保险箱已解锁")
                break
            else:
                dlg.show_error("主密码不正确，请重新输入")

    # ==========================================
    # 窗口尺寸记忆、快捷键与无边框边缘缩放
    # ==========================================
    def _restore_geometry(self):
        settings = QSettings("PasswordVault", "PasswordVault")
        geometry = settings.value("window/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
            # 若记忆的位置已不在任何可见屏幕上（比如拔掉了外接显示器），回到默认尺寸居中
            screen = QApplication.screenAt(self.frameGeometry().center())
            if screen is None:
                self.resize(1120, 720)
                self._center_on_screen()

    def _center_on_screen(self):
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        self.move(
            avail.center().x() - self.width() // 2,
            avail.center().y() - self.height() // 2,
        )

    def _center_dialog_on_screen(self, dlg):
        """把无父窗口的无边框弹窗居中到当前窗口所在屏幕"""
        screen = QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        dlg.move(
            avail.center().x() - dlg.width() // 2,
            avail.center().y() - dlg.height() // 2,
        )

    def _install_shortcuts(self):
        bindings = [
            ("Ctrl+F", lambda: (self.search_input.setFocus(), self.search_input.selectAll())),
            ("Ctrl+N", self._open_add_dialog),
            ("Ctrl+G", self._open_generator_dialog),
            ("Ctrl+L", self._lock_vault),
        ]
        for sequence, slot in bindings:
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(slot)

    def nativeEvent(self, eventType, message):
        """接管 WM_NCHITTEST，让无边框窗口的四边/四角恢复系统原生拖拽缩放"""
        if sys.platform == "win32" and not self.isMaximized():
            try:
                msg = ctypes.wintypes.MSG.from_address(int(message))
                if msg.message == WM_NCHITTEST:
                    hit = self._edge_hit_test(int(msg.lParam))
                    if hit is not None:
                        return True, hit
            except Exception:
                pass
        # 注意：不能回传 super().nativeEvent(eventType, message)，
        # PyQt6 二次包装该 voidptr 会导致进程级崩溃，必须显式返回 (False, 0) 交给 Qt 默认处理。
        return False, 0

    def _edge_hit_test(self, lparam: int) -> Optional[int]:
        """根据屏幕物理坐标判断鼠标是否落在窗口边缘，返回对应的 HT* 常量"""
        x = ctypes.c_short(lparam & 0xFFFF).value
        y = ctypes.c_short((lparam >> 16) & 0xFFFF).value

        rect = ctypes.wintypes.RECT()
        hwnd = ctypes.wintypes.HWND(int(self.winId()))
        if not ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None

        handle = self.windowHandle()
        dpr = handle.devicePixelRatio() if handle is not None else 1.0
        margin = max(3, int(round(RESIZE_BORDER_PX * dpr)))

        left = x <= rect.left + margin
        right = x >= rect.right - margin - 1
        top = y <= rect.top + margin
        bottom = y >= rect.bottom - margin - 1

        if top and left:
            return HTTOPLEFT
        if top and right:
            return HTTOPRIGHT
        if bottom and left:
            return HTBOTTOMLEFT
        if bottom and right:
            return HTBOTTOMRIGHT
        if left:
            return HTLEFT
        if right:
            return HTRIGHT
        if top:
            return HTTOP
        if bottom:
            return HTBOTTOM
        return None

    def closeEvent(self, event):
        QSettings("PasswordVault", "PasswordVault").setValue("window/geometry", self.saveGeometry())
        clear_secret()
        super().closeEvent(event)

    def _position_toast(self):
        if self.toast_label.isVisible():
            self.toast_label.adjustSize()
            tw = self.toast_label.width()
            th = self.toast_label.height()
            x = max(16, (self.detail_pane.width() - tw) // 2)
            y = max(16, self.detail_pane.height() - th - 20)
            self.toast_label.move(x, y)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_toast()

    def show_toast(self, message: str, duration_ms: int = 2600):
        self.toast_label.setText(message)
        self.toast_label.show()
        self.toast_label.raise_()
        self._position_toast()
        self._toast_timer.start(duration_ms)
