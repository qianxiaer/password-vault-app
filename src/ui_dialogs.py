"""
PyQt6 各种功能弹窗集合
采用现代化暗黑毛玻璃质感风格
包括：主密码解锁/初始化、密码条目新建编辑、独立密码生成器、自定义分类管理
"""

import os
import hashlib

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit, QPushButton,
    QTextEdit, QSlider, QProgressBar, QMessageBox,
    QListWidget, QListWidgetItem, QInputDialog, QFrame, QApplication, QWidget
)
from PyQt6.QtCore import Qt, pyqtSignal, QPoint, QTimer, QSize, QSettings
from PyQt6.QtGui import (
    QFont, QMouseEvent, QPainter, QPen, QColor, QPixmap, QShortcut, QKeySequence
)

from src.audit import audit_vault, ISSUE_COLORS, ISSUE_LABELS
from src.generator import PasswordGenerator
from src.styles import get_asset_path
from src.clipboard import copy_secret
from src.icons import (
    make_icon, make_pixmap, apply_card_shadow, ElidedLabel,
    VectorCheckBox, VectorComboBox, InputGroupFrame,
    PasswordDisplayLabel, StrengthMiniBar
)


def _audit_avatar_color(text: str) -> str:
    colors = [
        "#3b82f6", "#6366f1", "#0284c7", "#0f766e", "#7c3aed",
        "#475569", "#059669", "#b45309", "#991b1b", "#2563eb",
    ]
    if not text:
        return colors[0]
    idx = int(hashlib.md5(text.encode("utf-8")).hexdigest(), 16) % len(colors)
    return colors[idx]


def load_generator_prefs() -> dict:
    """读取上次使用的密码生成偏好（所有弹窗共用）"""
    settings = QSettings("PasswordVault", "PasswordVault")
    return {
        "length": int(settings.value("generator/length", 8) or 8),
        "upper": bool(settings.value("generator/upper", True, type=bool)),
        "lower": bool(settings.value("generator/lower", True, type=bool)),
        "digits": bool(settings.value("generator/digits", True, type=bool)),
        "symbols": bool(settings.value("generator/symbols", False, type=bool)),
        "exclude_ambiguous": bool(settings.value("generator/exclude_ambiguous", False, type=bool)),
    }


def save_generator_prefs(length: int, upper: bool, lower: bool, digits: bool,
                         symbols: bool, exclude_ambiguous: bool):
    settings = QSettings("PasswordVault", "PasswordVault")
    settings.setValue("generator/length", int(length))
    settings.setValue("generator/upper", bool(upper))
    settings.setValue("generator/lower", bool(lower))
    settings.setValue("generator/digits", bool(digits))
    settings.setValue("generator/symbols", bool(symbols))
    settings.setValue("generator/exclude_ambiguous", bool(exclude_ambiguous))


class ModalCloseButton(QPushButton):
    """模态弹窗右上角极简纯矢量关闭细线按钮"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(28, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 鼠标悬停时的暗红高亮底色
        if self.underMouse():
            painter.setBrush(QColor("#e11d48"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(self.rect(), 6, 6)
            pen_color = QColor("#ffffff")
        else:
            pen_color = QColor("#94a3b8")

        pen = QPen(pen_color, 1.4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)

        # 绘制极简细线交叉叉号
        margin = 9
        painter.drawLine(margin, margin, self.width() - margin, self.height() - margin)
        painter.drawLine(self.width() - margin, margin, margin, self.height() - margin)


class MasterKeyDialog(QDialog):
    """现代沉浸式无边框主密码解锁 / 引导初始化弹窗"""
    def __init__(self, is_first_time: bool, parent=None):
        super().__init__(parent)
        self.is_first_time = is_first_time
        self.master_password = None
        self._drag_pos = None

        # 核心：无边框无头模态弹窗，背景透明以便展示圆角与阴影
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(464, 486 if is_first_time else 392)

        self._build_ui()

    def _build_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(16, 16, 16, 16)

        # 内部一体化微光卡片
        self.card_frame = QFrame()
        self.card_frame.setObjectName("ModalCardFrame")
        apply_card_shadow(self.card_frame)
        card_layout = QVBoxLayout(self.card_frame)
        card_layout.setContentsMargins(28, 20, 28, 24)
        card_layout.setSpacing(12)

        # 顶部操作行 (仅保留右侧极简关闭)
        top_bar = QHBoxLayout()
        top_bar.addStretch()
        btn_close = ModalCloseButton()
        btn_close.clicked.connect(self.reject)
        top_bar.addWidget(btn_close)
        card_layout.addLayout(top_bar)

        # 居中专属科技盾牌超清大徽标
        logo_box = QHBoxLayout()
        logo_box.addStretch()
        logo_badge = QLabel()
        logo_badge.setFixedSize(64, 64)
        logo_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_path = get_asset_path("app.png")
        if os.path.exists(icon_path):
            pix = QPixmap(icon_path).scaled(64, 64, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            logo_badge.setPixmap(pix)
            logo_badge.setStyleSheet("background: transparent;")
        else:
            logo_badge.setText("🛡️")
            logo_badge.setStyleSheet("""
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #4f46e5, stop:1 #7c3aed);
                border-radius: 32px;
                font-size: 28px;
            """)
        logo_box.addWidget(logo_badge)
        logo_box.addStretch()
        card_layout.addLayout(logo_box)

        # 居中标题与说明
        title_lbl = QLabel("Password Vault" if not self.is_first_time else "创建密码保险箱")
        title_font = QFont()
        title_font.setPointSize(17)
        title_font.setBold(True)
        title_lbl.setFont(title_font)
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_lbl.setStyleSheet("color: #ffffff; margin-top: 4px;")
        card_layout.addWidget(title_lbl)

        sub_text = (
            "设置主密码以初始化您的本地 AES-256-GCM 安全保险箱"
            if self.is_first_time else
            "请输入主密码以解密并访问您的密码库"
        )
        sub_lbl = QLabel(sub_text)
        sub_lbl.setObjectName("MutedLabel")
        sub_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub_lbl.setWordWrap(True)
        card_layout.addWidget(sub_lbl)

        card_layout.addSpacing(6)

        # 密码输入组合容器 (带一体聚焦边框与矢量显隐按钮)
        pwd_group = InputGroupFrame()
        pwd_group.setFixedHeight(44)
        pwd_box = QHBoxLayout(pwd_group)
        pwd_box.setContentsMargins(1, 1, 1, 1)
        pwd_box.setSpacing(0)

        self.pwd_input = QLineEdit()
        self.pwd_input.setObjectName("GroupBigLineEdit")
        self.pwd_input.setFixedHeight(42)
        self.pwd_input.setPlaceholderText("请输入主密码...")
        self.pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd_input.returnPressed.connect(self._on_submit)
        self.pwd_input.textChanged.connect(lambda: self.err_label.hide())
        pwd_group.attach_line_edit(self.pwd_input)
        pwd_box.addWidget(self.pwd_input)

        self.btn_eye = QPushButton()
        self.btn_eye.setObjectName("InputGroupButton")
        self.btn_eye.setFixedSize(42, 42)
        self.btn_eye.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_eye.setIcon(make_icon("eye", "#94a3b8", 16))
        self.btn_eye.setIconSize(QSize(16, 16))
        self.btn_eye.setToolTip("显示/隐藏主密码")
        self.btn_eye.clicked.connect(self._toggle_pwd_view)
        pwd_box.addWidget(self.btn_eye)
        card_layout.addWidget(pwd_group)

        if self.is_first_time:
            # 首次设置时提供主密码实时强度指示
            strength_row = QHBoxLayout()
            strength_row.setSpacing(8)
            self.master_strength_bar = QProgressBar()
            self.master_strength_bar.setRange(0, 100)
            self.master_strength_bar.setValue(0)
            self.master_strength_bar.setTextVisible(False)
            self.master_strength_bar.setFixedHeight(4)
            self.master_strength_bar.setStyleSheet(
                "QProgressBar { border-radius: 2px; background: #1e293b; }"
                "QProgressBar::chunk { border-radius: 2px; background: #334155; }"
            )
            strength_row.addWidget(self.master_strength_bar, stretch=1)

            self.master_strength_lbl = QLabel("待输入")
            self.master_strength_lbl.setStyleSheet("color: #64748b; font-size: 11px; font-weight: 600;")
            strength_row.addWidget(self.master_strength_lbl)
            card_layout.addLayout(strength_row)
            self.pwd_input.textChanged.connect(self._update_master_strength)

            self.pwd_confirm = QLineEdit()
            self.pwd_confirm.setObjectName("ModernBigInput")
            self.pwd_confirm.setFixedHeight(44)
            self.pwd_confirm.setPlaceholderText("请再次输入主密码确认...")
            self.pwd_confirm.setEchoMode(QLineEdit.EchoMode.Password)
            self.pwd_confirm.returnPressed.connect(self._on_submit)
            self.pwd_confirm.textChanged.connect(lambda: self.err_label.hide())
            card_layout.addWidget(self.pwd_confirm)

            warn_box = QLabel("零知识加密架构：主密码一旦遗忘无法重置，请务必牢记")
            warn_box.setStyleSheet("color: #f59e0b; font-size: 11px;")
            warn_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
            card_layout.addWidget(warn_box)

        # 错误提示胶囊 (平时隐藏，有错误时以优雅红色药丸呈现)
        self.err_label = QLabel("")
        self.err_label.setObjectName("ErrorPill")
        self.err_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.err_label.hide()
        card_layout.addWidget(self.err_label)

        card_layout.addSpacing(4)

        # 通栏渐变大解锁按钮
        self.submit_btn = QPushButton("初始化保险箱" if self.is_first_time else "解锁保险箱")
        self.submit_btn.setObjectName("FullWidthPrimaryButton")
        self.submit_btn.setFixedHeight(44)
        self.submit_btn.clicked.connect(self._on_submit)
        card_layout.addWidget(self.submit_btn)

        # 底部退出按钮
        btn_exit = QPushButton("退出程序")
        btn_exit.setObjectName("GhostButton")
        btn_exit.setStyleSheet("color: #64748b; font-size: 12px; margin-top: 2px;")
        btn_exit.clicked.connect(self.reject)
        card_layout.addWidget(btn_exit)

        outer_layout.addWidget(self.card_frame)

    def _update_master_strength(self, text: str):
        if not self.is_first_time:
            return
        if not text:
            self.master_strength_bar.setValue(0)
            self.master_strength_lbl.setText("待输入")
            self.master_strength_lbl.setStyleSheet("color: #64748b; font-size: 11px; font-weight: 600;")
            return
        score, label, color = PasswordGenerator.evaluate_strength(text)
        self.master_strength_bar.setValue(score)
        self.master_strength_bar.setStyleSheet(
            f"QProgressBar {{ border-radius: 2px; background: #1e293b; }}"
            f"QProgressBar::chunk {{ background-color: {color}; border-radius: 2px; }}"
        )
        self.master_strength_lbl.setText(f"强度: {label}")
        self.master_strength_lbl.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: 600;")

    def _toggle_pwd_view(self):
        if self.pwd_input.echoMode() == QLineEdit.EchoMode.Password:
            self.pwd_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.btn_eye.setIcon(make_icon("eye_off", "#cbd5e1", 16))
        else:
            self.pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.btn_eye.setIcon(make_icon("eye", "#94a3b8", 16))

    def _on_submit(self):
        pwd = self.pwd_input.text()
        if not pwd:
            self.show_error("主密码不能为空")
            return

        if self.is_first_time:
            if len(pwd) < 6:
                self.show_error("主密码长度至少需 6 位")
                return
            confirm = self.pwd_confirm.text()
            if pwd != confirm:
                self.show_error("两次输入的密码不一致，请核对")
                return

        self.master_password = pwd
        self.accept()

    def show_error(self, message: str):
        self.err_label.setText(f"! {message}")
        self.err_label.show()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()


class ItemEditDialog(QDialog):
    """新建 / 编辑密码条目弹窗 —— 沉浸式无边框卡片风格"""
    def __init__(self, categories: list, item_data: dict = None, parent=None):
        super().__init__(parent)
        self.categories = categories
        self.item_data = item_data or {}
        self.result_data = None
        self._drag_pos = None

        is_edit = bool(item_data)
        self._dialog_title = "编辑条目" if is_edit else "新建密码条目"

        # 沉浸式无边框弹窗
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(536, 616)

        self._build_ui()
        self._load_data()

    def _build_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(16, 16, 16, 16)

        # 外层圆角卡片
        self.card_frame = QFrame()
        self.card_frame.setObjectName("ModalCardFrame")
        apply_card_shadow(self.card_frame)
        layout = QVBoxLayout(self.card_frame)
        layout.setSpacing(10)
        layout.setContentsMargins(28, 18, 28, 22)

        # 顶部标题行 (左侧标题 + 右侧关闭)
        top_bar = QHBoxLayout()
        title_lbl = QLabel(self._dialog_title)
        title_font = QFont()
        title_font.setPointSize(13)
        title_font.setBold(True)
        title_lbl.setFont(title_font)
        title_lbl.setStyleSheet("color: #f1f5f9;")
        top_bar.addWidget(title_lbl)
        top_bar.addStretch()
        btn_close = ModalCloseButton()
        btn_close.clicked.connect(self.reject)
        top_bar.addWidget(btn_close)
        layout.addLayout(top_bar)

        # 名称 / 平台 与 所属分类 双列顶部标签并排布局 (3:2)
        top_fields = QHBoxLayout()
        top_fields.setSpacing(12)

        title_col = QVBoxLayout()
        title_col.setSpacing(6)
        lbl_title = QLabel("名称 / 平台 *")
        lbl_title.setObjectName("MutedLabel")
        title_col.addWidget(lbl_title)
        self.title_input = QLineEdit()
        self.title_input.setFixedHeight(36)
        self.title_input.setPlaceholderText("例如: GitHub / Google / 招商银行")
        self.title_input.textChanged.connect(lambda: self.err_label.hide())
        title_col.addWidget(self.title_input)
        top_fields.addLayout(title_col, stretch=3)

        cat_col = QVBoxLayout()
        cat_col.setSpacing(6)
        cat_lbl = QLabel("所属分类")
        cat_lbl.setObjectName("MutedLabel")
        cat_col.addWidget(cat_lbl)
        self.category_combo = VectorComboBox()
        self.category_combo.setFixedHeight(36)
        self.category_combo.addItem("未分类", None)
        for cat in self.categories:
            self.category_combo.addItem(make_icon("folder", "#818cf8", 14), cat['name'], cat['id'])
        cat_col.addWidget(self.category_combo)
        top_fields.addLayout(cat_col, stretch=2)

        layout.addLayout(top_fields)

        # 账号 / 用户名
        lbl_acc = QLabel("账号 / 用户名 / 手机号")
        lbl_acc.setObjectName("MutedLabel")
        layout.addWidget(lbl_acc)
        self.account_input = QLineEdit()
        self.account_input.setPlaceholderText("例如: user@example.com / 13800000000")
        layout.addWidget(self.account_input)

        # 密码行标签 (左侧"密码 *" + 右侧强度文字)
        pwd_label_layout = QHBoxLayout()
        lbl_pwd = QLabel("密码 *")
        lbl_pwd.setObjectName("MutedLabel")
        pwd_label_layout.addWidget(lbl_pwd)
        self.strength_label = QLabel("")
        self.strength_label.setStyleSheet("font-size: 11px;")
        pwd_label_layout.addStretch()
        pwd_label_layout.addWidget(self.strength_label)
        layout.addLayout(pwd_label_layout)

        # 一体化密码输入组合容器 + 显隐按钮 + 生成按钮
        pwd_group = InputGroupFrame()
        pwd_group.setFixedHeight(38)
        pwd_row = QHBoxLayout(pwd_group)
        pwd_row.setContentsMargins(1, 1, 1, 1)
        pwd_row.setSpacing(0)

        self.pwd_input = QLineEdit()
        self.pwd_input.setObjectName("GroupLineEdit")
        self.pwd_input.setFixedHeight(36)
        self.pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd_input.textChanged.connect(self._update_strength)
        self.pwd_input.textChanged.connect(lambda: self.err_label.hide())
        pwd_group.attach_line_edit(self.pwd_input)
        pwd_row.addWidget(self.pwd_input)

        self.btn_eye = QPushButton()
        self.btn_eye.setObjectName("InputGroupButton")
        self.btn_eye.setFixedSize(38, 36)
        self.btn_eye.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_eye.setIcon(make_icon("eye", "#94a3b8", 15))
        self.btn_eye.setIconSize(QSize(15, 15))
        self.btn_eye.setToolTip("显示/隐藏密码")
        self.btn_eye.clicked.connect(self._toggle_pwd_visibility)
        pwd_row.addWidget(self.btn_eye)

        gen_btn = QPushButton(" 生成")
        gen_btn.setObjectName("InputGroupAccentButton")
        gen_btn.setToolTip("按上次的生成器设置快速生成强密码")
        gen_btn.setIcon(make_icon("bolt", "#a5b4fc", 14))
        gen_btn.setIconSize(QSize(14, 14))
        gen_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        gen_btn.setFixedHeight(36)
        gen_btn.clicked.connect(self._quick_generate_pwd)
        pwd_row.addWidget(gen_btn)
        layout.addWidget(pwd_group)

        # 密码强度条
        self.strength_bar = QProgressBar()
        self.strength_bar.setRange(0, 100)
        self.strength_bar.setValue(0)
        self.strength_bar.setTextVisible(False)
        self.strength_bar.setFixedHeight(6)
        self.strength_bar.setStyleSheet("QProgressBar { border-radius: 3px; background: #1e293b; } QProgressBar::chunk { border-radius: 3px; }")
        layout.addWidget(self.strength_bar)

        # 网站地址
        lbl_url = QLabel("网站地址 (URL)")
        lbl_url.setObjectName("MutedLabel")
        layout.addWidget(lbl_url)
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://...")
        layout.addWidget(self.url_input)

        # 备注
        lbl_notes = QLabel("备注")
        lbl_notes.setObjectName("MutedLabel")
        layout.addWidget(lbl_notes)
        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("备用邮箱、安全提示问题、API Key 或备注...")
        self.notes_input.setMaximumHeight(76)
        layout.addWidget(self.notes_input)

        # 内联错误提示胶囊
        self.err_label = QLabel("")
        self.err_label.setObjectName("ErrorPill")
        self.err_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.err_label.hide()
        layout.addWidget(self.err_label)

        layout.addStretch()

        # 底部操作按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        btn_layout.addStretch()
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        save_btn = QPushButton("保存")
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self._on_save)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

        outer_layout.addWidget(self.card_frame)

    def _load_data(self):
        if not self.item_data:
            return
        self.title_input.setText(self.item_data.get("title", ""))
        self.url_input.setText(self.item_data.get("url", ""))

        target_cat_id = self.item_data.get("category_id")
        for i in range(self.category_combo.count()):
            if self.category_combo.itemData(i) == target_cat_id:
                self.category_combo.setCurrentIndex(i)
                break

        payload = self.item_data.get("payload", {})
        self.account_input.setText(payload.get("account", ""))
        self.pwd_input.setText(payload.get("password", ""))
        self.notes_input.setText(payload.get("notes", ""))
        self._update_strength()

    def _toggle_pwd_visibility(self):
        if self.pwd_input.echoMode() == QLineEdit.EchoMode.Password:
            self.pwd_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.btn_eye.setIcon(make_icon("eye_off", "#cbd5e1", 15))
        else:
            self.pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.btn_eye.setIcon(make_icon("eye", "#94a3b8", 15))

    def _quick_generate_pwd(self):
        # 沿用"密码生成器"弹窗里上次使用的配置，而不是写死 8 位
        prefs = load_generator_prefs()
        pwd = PasswordGenerator.generate(
            length=prefs["length"],
            use_upper=prefs["upper"],
            use_lower=prefs["lower"],
            use_digits=prefs["digits"],
            use_symbols=prefs["symbols"],
            exclude_ambiguous=prefs["exclude_ambiguous"],
        )
        self.pwd_input.setText(pwd)
        self.pwd_input.setEchoMode(QLineEdit.EchoMode.Normal)
        self.btn_eye.setIcon(make_icon("eye_off", "#cbd5e1", 15))

    def _update_strength(self):
        text = self.pwd_input.text()
        score, label, color = PasswordGenerator.evaluate_strength(text)
        self.strength_bar.setValue(score)
        self.strength_bar.setStyleSheet(
            f"QProgressBar {{ border-radius: 3px; background: #1e293b; }}"
            f"QProgressBar::chunk {{ background-color: {color}; border-radius: 3px; }}"
        )
        self.strength_label.setText(f"强度: {label}")
        self.strength_label.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: bold;")

    def _on_save(self):
        title = self.title_input.text().strip()
        if not title:
            self.err_label.setText("! 请输入条目名称 / 平台")
            self.err_label.show()
            self.title_input.setFocus()
            return

        password = self.pwd_input.text()
        if not password:
            self.err_label.setText("! 请输入密码")
            self.err_label.show()
            self.pwd_input.setFocus()
            return

        cat_id = self.category_combo.currentData()
        self.result_data = {
            "title": title,
            "category_id": cat_id,
            "url": self.url_input.text().strip(),
            "payload": {
                "account": self.account_input.text().strip(),
                "password": password,
                "notes": self.notes_input.toPlainText().strip()
            }
        }
        self.accept()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()


class GeneratorDialog(QDialog):
    """现代沉浸式无边框强密码生成器弹窗"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._drag_pos = None
        self._current_password = ""
        self._copy_reset_timer = QTimer(self)
        self._copy_reset_timer.setSingleShot(True)
        self._copy_reset_timer.timeout.connect(self._reset_copy_button)

        # 核心：无边框模态弹窗，透明背景配合圆角卡片与柔和阴影
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(476, 456)

        self._build_ui()
        self._load_prefs()
        self._generate()

    def _load_prefs(self):
        """沿用上次使用的长度与字符集设置"""
        prefs = load_generator_prefs()
        length = max(self.len_slider.minimum(), min(self.len_slider.maximum(), prefs["length"]))
        self.len_slider.setValue(length)
        self.len_label.setText(f"{length} 位")
        self.cb_upper.setChecked(prefs["upper"])
        self.cb_lower.setChecked(prefs["lower"])
        self.cb_digits.setChecked(prefs["digits"])
        self.cb_symbols.setChecked(prefs["symbols"])
        self.cb_ambiguous.setChecked(prefs["exclude_ambiguous"])

    def _save_prefs(self):
        save_generator_prefs(
            length=self.len_slider.value(),
            upper=self.cb_upper.isChecked(),
            lower=self.cb_lower.isChecked(),
            digits=self.cb_digits.isChecked(),
            symbols=self.cb_symbols.isChecked(),
            exclude_ambiguous=self.cb_ambiguous.isChecked(),
        )

    def done(self, result):
        self._save_prefs()
        super().done(result)

    def _build_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(16, 16, 16, 16)

        # 内部一体化微光卡片
        self.card_frame = QFrame()
        self.card_frame.setObjectName("ModalCardFrame")
        apply_card_shadow(self.card_frame)
        layout = QVBoxLayout(self.card_frame)
        layout.setSpacing(13)
        layout.setContentsMargins(24, 18, 24, 22)

        # 顶部自定义标题行 (左侧标题 + 右侧极简矢量关闭按钮)
        top_bar = QHBoxLayout()
        title_box = QHBoxLayout()
        title_box.setSpacing(8)
        icon_lbl = QLabel()
        icon_lbl.setPixmap(make_pixmap("bolt", "#818cf8", 16))
        title_box.addWidget(icon_lbl)

        title_lbl = QLabel("智能密码生成器")
        title_font = QFont()
        title_font.setPointSize(13)
        title_font.setBold(True)
        title_lbl.setFont(title_font)
        title_lbl.setStyleSheet("color: #f1f5f9;")
        title_box.addWidget(title_lbl)
        top_bar.addLayout(title_box)

        top_bar.addStretch()

        btn_close = ModalCloseButton()
        btn_close.clicked.connect(self.reject)
        top_bar.addWidget(btn_close)
        layout.addLayout(top_bar)

        # 密码预览容器 (彩色字符分类着色 + 实时强度徽章与分段条)
        preview_card = QFrame()
        preview_card.setObjectName("GenPreviewCard")
        preview_box = QVBoxLayout(preview_card)
        preview_box.setContentsMargins(16, 14, 16, 10)
        preview_box.setSpacing(8)

        self.result_label = PasswordDisplayLabel(base_pt=16)
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pwd_font = QFont("Consolas, Courier New, monospace", 16)
        pwd_font.setBold(True)
        self.result_label.setFont(pwd_font)
        preview_box.addWidget(self.result_label)

        strength_row = QHBoxLayout()
        strength_row.setSpacing(8)
        strength_row.addStretch()
        self.gen_strength_lbl = QLabel("强")
        self.gen_strength_lbl.setStyleSheet("color: #10b981; font-size: 11px; font-weight: 600;")
        strength_row.addWidget(self.gen_strength_lbl)
        self.gen_strength_bar = StrengthMiniBar()
        strength_row.addWidget(self.gen_strength_bar)
        preview_box.addLayout(strength_row)

        layout.addWidget(preview_card)

        # 长度调节滑块 (默认 8 位)
        len_box = QHBoxLayout()
        len_lbl = QLabel("密码长度:")
        len_lbl.setStyleSheet("color: #cbd5e1; font-weight: 500;")
        len_box.addWidget(len_lbl)

        self.len_label = QLabel("8 位")
        self.len_label.setStyleSheet("color: #818cf8; font-weight: bold; font-size: 14px;")
        len_box.addWidget(self.len_label)
        len_box.addStretch()
        layout.addLayout(len_box)

        self.len_slider = QSlider(Qt.Orientation.Horizontal)
        self.len_slider.setRange(6, 48)
        self.len_slider.setValue(8)
        self.len_slider.valueChanged.connect(self._on_len_changed)
        layout.addWidget(self.len_slider)

        # 选项配置卡片：前 4 项采用 2x2 网格 + 分隔线 + 排除易混淆开关
        options_card = QFrame()
        options_card.setObjectName("GenOptionsCard")
        opt_box = QVBoxLayout(options_card)
        opt_box.setContentsMargins(14, 12, 14, 12)
        opt_box.setSpacing(10)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)

        self.cb_upper = VectorCheckBox("大写字母 (A-Z)")
        self.cb_upper.setChecked(True)
        self.cb_upper.stateChanged.connect(self._generate)
        grid.addWidget(self.cb_upper, 0, 0)

        self.cb_lower = VectorCheckBox("小写字母 (a-z)")
        self.cb_lower.setChecked(True)
        self.cb_lower.stateChanged.connect(self._generate)
        grid.addWidget(self.cb_lower, 0, 1)

        self.cb_digits = VectorCheckBox("数字 (0-9)")
        self.cb_digits.setChecked(True)
        self.cb_digits.stateChanged.connect(self._generate)
        grid.addWidget(self.cb_digits, 1, 0)

        self.cb_symbols = VectorCheckBox("特殊符号 (@#_)")
        self.cb_symbols.setChecked(False)
        self.cb_symbols.stateChanged.connect(self._generate)
        grid.addWidget(self.cb_symbols, 1, 1)
        opt_box.addLayout(grid)

        opt_div = QFrame()
        opt_div.setObjectName("DetailFieldDivider")
        opt_box.addWidget(opt_div)

        self.cb_ambiguous = VectorCheckBox("排除易混淆字符 (1, l, I, 0, O)")
        self.cb_ambiguous.setChecked(False)
        self.cb_ambiguous.stateChanged.connect(self._generate)
        opt_box.addWidget(self.cb_ambiguous)

        layout.addWidget(options_card)

        layout.addStretch()

        # 底部操作按钮行（复制反馈直接反映在主按钮上，避免界面跳动）
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        regen_btn = QPushButton(" 换一个")
        regen_btn.setIcon(make_icon("refresh", "#cbd5e1", 15))
        regen_btn.setIconSize(QSize(15, 15))
        regen_btn.setFixedHeight(38)
        regen_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        regen_btn.clicked.connect(self._generate)
        btn_layout.addWidget(regen_btn)

        self.copy_btn = QPushButton(" 复制密码")
        self.copy_btn.setObjectName("PrimaryButton")
        self.copy_btn.setIcon(make_icon("copy", "#ffffff", 15))
        self.copy_btn.setIconSize(QSize(15, 15))
        self.copy_btn.setFixedHeight(38)
        self.copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_btn.clicked.connect(self._copy_password)
        btn_layout.addWidget(self.copy_btn, stretch=1)

        layout.addLayout(btn_layout)

        outer_layout.addWidget(self.card_frame)

    def _on_len_changed(self, val):
        self.len_label.setText(f"{val} 位")
        self._generate()

    def _generate(self):
        pwd = PasswordGenerator.generate(
            length=self.len_slider.value(),
            use_upper=self.cb_upper.isChecked(),
            use_lower=self.cb_lower.isChecked(),
            use_digits=self.cb_digits.isChecked(),
            use_symbols=self.cb_symbols.isChecked(),
            exclude_ambiguous=self.cb_ambiguous.isChecked(),
        )
        self._current_password = pwd
        self.result_label.set_plain_password(pwd)
        score, label, color = PasswordGenerator.evaluate_strength(pwd)
        self.gen_strength_lbl.setText(f"强度: {label}")
        self.gen_strength_lbl.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: 600;")
        self.gen_strength_bar.set_strength(score, color)

    def _reset_copy_button(self):
        self.copy_btn.setProperty("copied", "false")
        self.copy_btn.style().unpolish(self.copy_btn)
        self.copy_btn.style().polish(self.copy_btn)
        self.copy_btn.setText(" 复制密码")
        self.copy_btn.setIcon(make_icon("copy", "#ffffff", 15))

    def _copy_password(self):
        pwd = self._current_password
        if pwd:
            timeout_ms = copy_secret(pwd)
            self.copy_btn.setProperty("copied", "true")
            self.copy_btn.style().unpolish(self.copy_btn)
            self.copy_btn.style().polish(self.copy_btn)
            sec = (timeout_ms // 1000) if timeout_ms else 45
            self.copy_btn.setText(f" 已复制（{sec}s 后清除）")
            self.copy_btn.setIcon(make_icon("check", "#6ee7b7", 15))
            self._copy_reset_timer.start(1800)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()


class CategoryRowWidget(QWidget):
    """分类管理列表单行组件：紧凑 38px 高度 + 矢量文件夹 + 数量徽章"""
    def __init__(self, name: str, count: int):
        super().__init__()
        self.setFixedHeight(38)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(10)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(16, 16)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setPixmap(make_pixmap("folder", "#818cf8", 15))
        layout.addWidget(icon_lbl, stretch=0)

        name_lbl = ElidedLabel(name)
        name_lbl.setStyleSheet("color: #e2e8f0; font-size: 13px; font-weight: 500;")
        layout.addWidget(name_lbl, stretch=1)

        badge = QLabel(f"{count} 项")
        badge.setObjectName("CountBadge")
        badge.setFixedHeight(20)
        badge.setProperty("zero", "true" if count == 0 else "false")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(badge, stretch=0, alignment=Qt.AlignmentFlag.AlignVCenter)


class CategoryManageDialog(QDialog):
    """自定义分类管理器弹窗 —— 沉浸式无边框卡片风格"""
    categories_changed = pyqtSignal()
    #: 仅顺序变化时触发，主窗口只需刷新侧边栏，无需重建条目列表
    order_changed = pyqtSignal()

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._drag_pos = None

        # 沉浸式无边框弹窗
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(464, 496)

        self._build_ui()
        self._bind_shortcuts()
        self._load_categories()

    def _build_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(16, 16, 16, 16)

        # 外层圆角卡片
        self.card_frame = QFrame()
        self.card_frame.setObjectName("ModalCardFrame")
        apply_card_shadow(self.card_frame)
        layout = QVBoxLayout(self.card_frame)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 18, 24, 22)

        # 顶部标题行
        top_bar = QHBoxLayout()
        title_lbl = QLabel("管理自定义分类")
        title_font = QFont()
        title_font.setPointSize(13)
        title_font.setBold(True)
        title_lbl.setFont(title_font)
        title_lbl.setStyleSheet("color: #f1f5f9;")
        top_bar.addWidget(title_lbl)
        top_bar.addStretch()
        btn_close = ModalCloseButton()
        btn_close.clicked.connect(self.accept)
        top_bar.addWidget(btn_close)
        layout.addLayout(top_bar)

        tip_label = QLabel("列表顺序即左侧导航顺序；删除分类不会丢失其中的密码条目：")
        tip_label.setObjectName("MutedLabel")
        tip_label.setWordWrap(True)
        layout.addWidget(tip_label)

        self.cat_list = QListWidget()
        self.cat_list.setObjectName("CategoryList")
        self.cat_list.setIconSize(QSize(15, 15))
        self.cat_list.currentRowChanged.connect(self._update_order_buttons)
        self.cat_list.itemDoubleClicked.connect(lambda *_: self._rename_category())

        list_row = QHBoxLayout()
        list_row.setSpacing(8)
        list_row.addWidget(self.cat_list, stretch=1)

        # 排序按钮列：分类顺序直接决定左侧导航栏的排列
        order_col = QVBoxLayout()
        order_col.setSpacing(6)
        self.btn_move_up = QPushButton()
        self.btn_move_up.setObjectName("OrderButton")
        self.btn_move_up.setIcon(make_icon("chevron_up", "#cbd5e1", 14))
        self.btn_move_up.setIconSize(QSize(14, 14))
        self.btn_move_up.setFixedSize(32, 30)
        self.btn_move_up.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_move_up.setToolTip("上移（Ctrl+↑）")
        self.btn_move_up.clicked.connect(lambda: self._move_selected(-1))
        order_col.addWidget(self.btn_move_up)

        self.btn_move_down = QPushButton()
        self.btn_move_down.setObjectName("OrderButton")
        self.btn_move_down.setIcon(make_icon("chevron_down", "#cbd5e1", 14))
        self.btn_move_down.setIconSize(QSize(14, 14))
        self.btn_move_down.setFixedSize(32, 30)
        self.btn_move_down.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_move_down.setToolTip("下移（Ctrl+↓）")
        self.btn_move_down.clicked.connect(lambda: self._move_selected(1))
        order_col.addWidget(self.btn_move_down)

        order_col.addStretch()
        list_row.addLayout(order_col)
        layout.addLayout(list_row)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        add_btn = QPushButton(" 新建")
        add_btn.setObjectName("PrimaryButton")
        add_btn.setIcon(make_icon("plus", "#ffffff", 14))
        add_btn.setIconSize(QSize(14, 14))
        add_btn.clicked.connect(self._add_category)
        btn_row.addWidget(add_btn)

        rename_btn = QPushButton(" 重命名")
        rename_btn.setIcon(make_icon("edit", "#cbd5e1", 14))
        rename_btn.setIconSize(QSize(14, 14))
        rename_btn.clicked.connect(self._rename_category)
        btn_row.addWidget(rename_btn)

        del_btn = QPushButton(" 删除")
        del_btn.setObjectName("DangerButton")
        del_btn.setIcon(make_icon("trash", "#fca5a5", 14))
        del_btn.setIconSize(QSize(14, 14))
        del_btn.clicked.connect(self._delete_category)
        btn_row.addWidget(del_btn)

        layout.addLayout(btn_row)

        close_btn = QPushButton("完成")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)

        outer_layout.addWidget(self.card_frame)

    def _load_categories(self, select_id: str = None):
        """重新载入分类列表；select_id 用于在排序/重命名后保持选中项"""
        if select_id is None and self.cat_list.currentItem():
            select_id = self.cat_list.currentItem().data(Qt.ItemDataRole.UserRole)

        self.cat_list.blockSignals(True)
        self.cat_list.clear()
        self._cats_by_id = {}
        target_item = None
        for cat in self.db.get_categories():
            self._cats_by_id[cat["id"]] = cat
            item = QListWidgetItem()
            item.setSizeHint(QSize(320, 38))
            # 只存分类 id（纯字符串），避免依赖 Qt 内部数据序列化
            item.setData(Qt.ItemDataRole.UserRole, cat["id"])
            self.cat_list.addItem(item)
            self.cat_list.setItemWidget(item, CategoryRowWidget(cat["name"], cat["item_count"]))
            if cat["id"] == select_id:
                target_item = item

        if target_item is not None:
            self.cat_list.setCurrentItem(target_item)
        elif self.cat_list.count():
            self.cat_list.setCurrentRow(0)
        self.cat_list.blockSignals(False)
        self._update_order_buttons()

    def _current_cat(self):
        item = self.cat_list.currentItem()
        if item is None:
            return None
        return self._cats_by_id.get(item.data(Qt.ItemDataRole.UserRole))

    def _update_order_buttons(self, *args):
        row = self.cat_list.currentRow()
        count = self.cat_list.count()
        self.btn_move_up.setEnabled(row > 0)
        self.btn_move_down.setEnabled(0 <= row < count - 1)

    def _move_selected(self, direction: int):
        cat = self._current_cat()
        if not cat:
            return
        # 到边界时直接忽略，不弹窗打断操作
        if not self.db.move_category(cat["id"], direction):
            return
        self._load_categories(select_id=cat["id"])
        self.order_changed.emit()

    def _bind_shortcuts(self):
        """QListWidget 会吞掉 Ctrl+↑/↓，必须用带子控件作用域的快捷键接管"""
        ctx = Qt.ShortcutContext.WidgetWithChildrenShortcut
        QShortcut(QKeySequence("Ctrl+Up"), self, context=ctx,
                  activated=lambda: self._move_selected(-1))
        QShortcut(QKeySequence("Ctrl+Down"), self, context=ctx,
                  activated=lambda: self._move_selected(1))

    def _add_category(self):
        name, ok = QInputDialog.getText(self, "新建自定义分类", "请输入分类名称:")
        if ok and name.strip():
            try:
                new_id = self.db.add_category(name.strip())
                self._load_categories(select_id=new_id)
                self.categories_changed.emit()
            except Exception as e:
                QMessageBox.warning(self, "错误", f"创建失败: {str(e)}")

    def _rename_category(self):
        cat = self._current_cat()
        if not cat:
            QMessageBox.information(self, "提示", "请先在列表中选中一个分类")
            return
        new_name, ok = QInputDialog.getText(self, "重命名分类", "请输入新分类名称:", text=cat["name"])
        if ok and new_name.strip():
            try:
                self.db.update_category(cat["id"], new_name.strip())
                self._load_categories(select_id=cat["id"])
                self.categories_changed.emit()
            except Exception as e:
                QMessageBox.warning(self, "错误", f"重命名失败: {str(e)}")

    def _delete_category(self):
        cat = self._current_cat()
        if not cat:
            QMessageBox.information(self, "提示", "请先在列表中选中一个分类")
            return
        confirm = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除分类【{cat['name']}】吗？\n\n该分类下的 {cat['item_count']} 个密码条目将自动移至【未分类】，数据绝不会丢失。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if confirm == QMessageBox.StandardButton.Yes:
            self.db.delete_category(cat["id"])
            self._load_categories()
            self.categories_changed.emit()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()


class AuditRowWidget(QWidget):
    """安全检查结果单行：头像 + 标题/分类强度 + 紧凑问题标签胶囊 + 跳转箭头"""

    def __init__(self, problem: dict):
        super().__init__()
        self.setFixedHeight(60)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        title = problem.get("title") or "未命名"
        initial = title[:1].upper() if title else "?"
        avatar = QLabel(initial)
        avatar.setFixedSize(32, 32)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        av_font = QFont("Segoe UI", 11)
        av_font.setBold(True)
        avatar.setFont(av_font)
        avatar.setStyleSheet(
            f"background-color: {_audit_avatar_color(title)}; color: #ffffff; border-radius: 16px;"
        )
        layout.addWidget(avatar, stretch=0)

        text_box = QVBoxLayout()
        text_box.setSpacing(2)
        text_box.setContentsMargins(0, 0, 0, 0)
        text_box.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        title_lbl = ElidedLabel(title)
        title_font = QFont("Segoe UI", 12)
        title_font.setBold(True)
        title_lbl.setFont(title_font)
        title_lbl.setStyleSheet("color: #f1f5f9;")
        text_box.addWidget(title_lbl)

        category = problem.get("category_name") or "未分类"
        sub_lbl = ElidedLabel(f"{category} · 强度 {problem.get('score', 0)} 分")
        sub_lbl.setStyleSheet("color: #7c8da6; font-size: 11px;")
        text_box.addWidget(sub_lbl)
        layout.addLayout(text_box, stretch=1)

        for issue in problem.get("issues", []):
            color = ISSUE_COLORS.get(issue, "#94a3b8")
            text = ISSUE_LABELS.get(issue, issue)
            if issue == "reused" and problem.get("reuse_count"):
                text = f"{text} ×{problem['reuse_count']}"
            qc = QColor(color)
            bg = f"rgba({qc.red()}, {qc.green()}, {qc.blue()}, 0.14)"
            bd = f"rgba({qc.red()}, {qc.green()}, {qc.blue()}, 0.45)"
            pill = QLabel(text)
            pill.setFixedHeight(22)
            pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pill.setStyleSheet(
                f"color: {color}; background-color: {bg}; border: 1px solid {bd};"
                f" border-radius: 11px; padding: 0px 9px; font-size: 11px; font-weight: 600;"
            )
            layout.addWidget(pill, stretch=0, alignment=Qt.AlignmentFlag.AlignVCenter)

        arrow_lbl = QLabel()
        arrow_lbl.setFixedSize(14, 14)
        arrow_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        arrow_lbl.setPixmap(make_pixmap("chevron_right", "#64748b", 13))
        layout.addWidget(arrow_lbl, stretch=0, alignment=Qt.AlignmentFlag.AlignVCenter)


class SecurityAuditDialog(QDialog):
    """密码库安全检查：弱密码 / 重复使用 / 空密码"""

    def __init__(self, db, master_key: bytes, parent=None):
        super().__init__(parent)
        self.db = db
        self.master_key = master_key
        self._drag_pos = None
        self.chosen_item_id = None
        self.audit_result = None
        self._active_issue_filter = None
        self._stat_cards = {}

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(660, 580)

        self._build_ui()
        self._run_audit()

    def _build_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(16, 16, 16, 16)

        self.card_frame = QFrame()
        self.card_frame.setObjectName("ModalCardFrame")
        apply_card_shadow(self.card_frame)
        layout = QVBoxLayout(self.card_frame)
        layout.setSpacing(12)
        layout.setContentsMargins(26, 18, 26, 22)

        # 标题行
        top_bar = QHBoxLayout()
        icon_lbl = QLabel()
        icon_lbl.setPixmap(make_pixmap("shield", "#34d399", 16))
        top_bar.addWidget(icon_lbl)
        title_lbl = QLabel("密码库安全检查")
        title_font = QFont()
        title_font.setPointSize(13)
        title_font.setBold(True)
        title_lbl.setFont(title_font)
        title_lbl.setStyleSheet("color: #f1f5f9;")
        top_bar.addWidget(title_lbl)
        top_bar.addStretch()
        btn_close = ModalCloseButton()
        btn_close.clicked.connect(self.reject)
        top_bar.addWidget(btn_close)
        layout.addLayout(top_bar)

        # 概览 KPI 统计卡行（支持点击筛选）
        self.summary_row = QHBoxLayout()
        self.summary_row.setSpacing(10)
        layout.addLayout(self.summary_row)

        # 无问题时的居中安全盾卡片
        self.ok_container = QWidget()
        ok_outer = QVBoxLayout(self.ok_container)
        ok_outer.setContentsMargins(0, 0, 0, 0)
        ok_outer.addStretch(1)

        clean_card = QFrame()
        clean_card.setObjectName("AuditCleanCard")
        clean_card.setFixedWidth(380)
        clean_box = QVBoxLayout(clean_card)
        clean_box.setContentsMargins(28, 28, 28, 28)
        clean_box.setSpacing(10)
        clean_box.setAlignment(Qt.AlignmentFlag.AlignCenter)

        shield_badge = QLabel()
        shield_badge.setFixedSize(48, 48)
        shield_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        shield_badge.setPixmap(make_pixmap("shield", "#34d399", 42))
        clean_box.addWidget(shield_badge, alignment=Qt.AlignmentFlag.AlignCenter)

        ok_title = QLabel("密码库状态良好")
        ok_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ok_title.setStyleSheet("color: #ecfdf5; font-size: 16px; font-weight: 700;")
        clean_box.addWidget(ok_title)

        ok_sub = QLabel("未发现弱密码、重复密码或空密码")
        ok_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ok_sub.setStyleSheet("color: #6ee7b7; font-size: 12px;")
        clean_box.addWidget(ok_sub)

        ok_outer.addWidget(clean_card, alignment=Qt.AlignmentFlag.AlignCenter)
        ok_outer.addStretch(1)
        self.ok_container.hide()
        layout.addWidget(self.ok_container, stretch=1)

        # 问题清单
        self.problem_list = QListWidget()
        self.problem_list.setObjectName("VaultItemList")
        self.problem_list.itemDoubleClicked.connect(self._on_item_activated)
        layout.addWidget(self.problem_list, stretch=1)

        self.hint_label = QLabel("双击任意条目可跳转到该密码查看并修改")
        self.hint_label.setObjectName("MutedLabel")
        self.hint_label.setStyleSheet("font-size: 11px;")
        layout.addWidget(self.hint_label)

        # 底部按钮
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.rescan_btn = QPushButton(" 重新检查")
        self.rescan_btn.setIcon(make_icon("refresh", "#cbd5e1", 14))
        self.rescan_btn.setIconSize(QSize(14, 14))
        self.rescan_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.rescan_btn.clicked.connect(self._run_audit)
        btn_row.addWidget(self.rescan_btn)
        btn_row.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.setObjectName("PrimaryButton")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        outer_layout.addWidget(self.card_frame)

    def _clear_summary(self):
        self._stat_cards.clear()
        while self.summary_row.count():
            item = self.summary_row.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _add_stat_card(self, key, count: int, label: str, tone: str, num_color: str):
        card = QPushButton()
        card.setObjectName("AuditStatCard")
        card.setFixedHeight(64)
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        card.setProperty("tone", tone if count > 0 else "neutral")
        card.setProperty("active", "true" if self._active_issue_filter == key else "false")

        card_box = QVBoxLayout(card)
        card_box.setContentsMargins(6, 6, 6, 6)
        card_box.setSpacing(2)
        card_box.setAlignment(Qt.AlignmentFlag.AlignCenter)

        num_lbl = QLabel(str(count))
        num_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        num_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        display_color = num_color if (count > 0 or key is None) else "#475569"
        num_lbl.setStyleSheet(
            f"color: {display_color}; font-family: 'Consolas', 'Segoe UI', monospace;"
            f" font-size: 18px; font-weight: 700; background: transparent;"
        )
        card_box.addWidget(num_lbl)

        txt_lbl = QLabel(label)
        txt_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        txt_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        txt_color = "#94a3b8" if (count > 0 or key is None) else "#475569"
        txt_lbl.setStyleSheet(f"color: {txt_color}; font-size: 11px; font-weight: 500; background: transparent;")
        card_box.addWidget(txt_lbl)

        card.clicked.connect(lambda _=False, k=key: self._set_issue_filter(k))
        self._stat_cards[key] = card
        self.summary_row.addWidget(card, stretch=1)

    def _set_issue_filter(self, issue_key):
        if issue_key is not None and self._active_issue_filter == issue_key:
            self._active_issue_filter = None
        else:
            self._active_issue_filter = issue_key
        for k, card in self._stat_cards.items():
            card.setProperty("active", "true" if self._active_issue_filter == k else "false")
            card.style().unpolish(card)
            card.style().polish(card)
        self._populate_problem_list()

    def _run_audit(self):
        self.audit_result = audit_vault(self.db, self.master_key)
        result = self.audit_result

        if self._active_issue_filter and result.get(self._active_issue_filter, 0) == 0:
            self._active_issue_filter = None

        self._clear_summary()
        self._add_stat_card(None, result["total"], "全部条目", "neutral", "#e2e8f0")
        self._add_stat_card("weak", result["weak"], "弱密码", "warn", ISSUE_COLORS["weak"])
        self._add_stat_card("reused", result["reused"], "重复使用", "reuse", ISSUE_COLORS["reused"])
        self._add_stat_card("empty", result["empty"], "密码为空", "danger", ISSUE_COLORS["empty"])
        self._populate_problem_list()

    def _populate_problem_list(self):
        self.problem_list.clear()
        problems = (self.audit_result or {}).get("problems", [])

        if not problems:
            self.problem_list.hide()
            self.hint_label.hide()
            self.ok_container.show()
            return

        self.ok_container.hide()
        self.problem_list.show()
        self.hint_label.show()

        if self._active_issue_filter:
            filtered = [p for p in problems if self._active_issue_filter in p.get("issues", [])]
        else:
            filtered = problems

        for problem in filtered:
            list_item = QListWidgetItem()
            list_item.setSizeHint(QSize(560, 60))
            list_item.setData(Qt.ItemDataRole.UserRole, problem["id"])
            self.problem_list.addItem(list_item)
            self.problem_list.setItemWidget(list_item, AuditRowWidget(problem))

    def _on_item_activated(self, item: QListWidgetItem):
        self.chosen_item_id = item.data(Qt.ItemDataRole.UserRole)
        self.accept()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
