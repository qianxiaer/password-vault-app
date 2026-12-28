"""
纯矢量 HiDPI 图标与微件绘制工具
使用 QPainter 在内存绘制 2x DPR 抗锯齿细线图标，零外部依赖，兼容 PyInstaller 打包。
"""

import html
import math

from PyQt6.QtCore import Qt, QPointF, QRectF, QEvent, QSize
from PyQt6.QtGui import (
    QIcon, QPixmap, QPainter, QPen, QColor, QPainterPath, QPolygonF
)
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QLabel, QFrame, QLineEdit, QSizePolicy,
    QGraphicsDropShadowEffect, QStyle, QStyleOptionButton, QStyleOptionComboBox, QWidget
)


def make_pixmap(name: str, color: str = "#cbd5e1", size: int = 16) -> QPixmap:
    """生成 2x DPR 高清矢量图标 QPixmap（基于 16x16 归一化坐标系）"""
    dpr = 2.0
    px_size = int(size * dpr)
    pix = QPixmap(px_size, px_size)
    pix.setDevicePixelRatio(dpr)
    pix.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    scale = size / 16.0
    painter.scale(scale, scale)

    c = QColor(color)
    pen_width = 1.25 if size > 24 else 1.45
    pen = QPen(c, pen_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if name == "all":
        # 2x2 圆角四宫格
        painter.drawRoundedRect(QRectF(2.2, 2.2, 4.6, 4.6), 1.1, 1.1)
        painter.drawRoundedRect(QRectF(9.2, 2.2, 4.6, 4.6), 1.1, 1.1)
        painter.drawRoundedRect(QRectF(2.2, 9.2, 4.6, 4.6), 1.1, 1.1)
        painter.drawRoundedRect(QRectF(9.2, 9.2, 4.6, 4.6), 1.1, 1.1)

    elif name in ("star", "star_filled"):
        pts = QPolygonF([
            QPointF(8.0, 1.8),
            QPointF(9.85, 5.55),
            QPointF(14.0, 6.15),
            QPointF(11.0, 9.05),
            QPointF(11.7, 13.2),
            QPointF(8.0, 11.25),
            QPointF(4.3, 13.2),
            QPointF(5.0, 9.05),
            QPointF(2.0, 6.15),
            QPointF(6.15, 5.55),
        ])
        if name == "star_filled":
            painter.setBrush(c)
        painter.drawPolygon(pts)

    elif name == "shield":
        # 盾牌 + 对勾（安全检查）
        shield = QPainterPath()
        shield.moveTo(8.0, 1.7)
        shield.lineTo(13.4, 3.8)
        shield.lineTo(13.4, 8.3)
        shield.cubicTo(13.4, 11.6, 10.9, 13.6, 8.0, 14.4)
        shield.cubicTo(5.1, 13.6, 2.6, 11.6, 2.6, 8.3)
        shield.lineTo(2.6, 3.8)
        shield.closeSubpath()
        painter.drawPath(shield)

        check = QPainterPath()
        check.moveTo(5.6, 8.0)
        check.lineTo(7.3, 9.7)
        check.lineTo(10.5, 6.3)
        painter.drawPath(check)

    elif name == "inbox":
        # 收件箱/未分类托盘
        path = QPainterPath()
        path.moveTo(2.5, 9.5)
        path.lineTo(4.0, 3.2)
        path.lineTo(12.0, 3.2)
        path.lineTo(13.5, 9.5)
        painter.drawPath(path)
        tray = QPainterPath()
        tray.moveTo(2.2, 9.5)
        tray.lineTo(5.5, 9.5)
        tray.lineTo(6.5, 11.0)
        tray.lineTo(9.5, 11.0)
        tray.lineTo(10.5, 9.5)
        tray.lineTo(13.8, 9.5)
        tray.lineTo(13.8, 12.8)
        tray.lineTo(2.2, 12.8)
        tray.closeSubpath()
        painter.drawPath(tray)

    elif name == "folder":
        path = QPainterPath()
        path.moveTo(2.0, 4.2)
        path.lineTo(6.2, 4.2)
        path.lineTo(7.6, 5.6)
        path.lineTo(13.8, 5.6)
        path.lineTo(13.8, 12.6)
        path.lineTo(2.0, 12.6)
        path.closeSubpath()
        painter.drawPath(path)

    elif name == "folder_open":
        path = QPainterPath()
        path.moveTo(2.0, 12.4)
        path.lineTo(2.0, 3.8)
        path.lineTo(6.0, 3.8)
        path.lineTo(7.4, 5.2)
        path.lineTo(12.8, 5.2)
        path.lineTo(12.8, 7.2)
        painter.drawPath(path)
        front = QPainterPath()
        front.moveTo(2.0, 12.4)
        front.lineTo(3.8, 7.3)
        front.lineTo(14.3, 7.3)
        front.lineTo(12.6, 12.4)
        front.closeSubpath()
        painter.drawPath(front)

    elif name == "settings":
        # 中心圆环 + 齿轮主体环 + 8 个均匀分布短齿
        painter.drawEllipse(QPointF(8.0, 8.0), 2.2, 2.2)
        painter.drawEllipse(QPointF(8.0, 8.0), 4.3, 4.3)
        for i in range(8):
            angle = math.radians(i * 45.0)
            cos_a = math.cos(angle)
            sin_a = math.sin(angle)
            painter.drawLine(
                QPointF(8.0 + 4.3 * cos_a, 8.0 + 4.3 * sin_a),
                QPointF(8.0 + 6.1 * cos_a, 8.0 + 6.1 * sin_a),
            )

    elif name == "plus":
        painter.drawLine(QPointF(8.0, 3.0), QPointF(8.0, 13.0))
        painter.drawLine(QPointF(3.0, 8.0), QPointF(13.0, 8.0))

    elif name == "bolt":
        pts = QPolygonF([
            QPointF(9.0, 1.8),
            QPointF(3.6, 9.0),
            QPointF(7.8, 9.0),
            QPointF(6.8, 14.2),
            QPointF(12.4, 7.0),
            QPointF(8.2, 7.0),
        ])
        painter.drawPolygon(pts)

    elif name == "backup":
        # 导出/下载备份图标
        painter.drawLine(QPointF(8.0, 2.4), QPointF(8.0, 10.2))
        painter.drawLine(QPointF(5.2, 7.6), QPointF(8.0, 10.4))
        painter.drawLine(QPointF(10.8, 7.6), QPointF(8.0, 10.4))
        tray = QPainterPath()
        tray.moveTo(2.6, 10.5)
        tray.lineTo(2.6, 13.4)
        tray.lineTo(13.4, 13.4)
        tray.lineTo(13.4, 10.5)
        painter.drawPath(tray)

    elif name == "lock":
        painter.drawRoundedRect(QRectF(3.2, 7.2, 9.6, 6.6), 1.6, 1.6)
        arc = QPainterPath()
        arc.moveTo(5.2, 7.2)
        arc.lineTo(5.2, 5.0)
        arc.arcTo(QRectF(5.2, 2.2, 5.6, 5.6), 180, -180)
        arc.lineTo(10.8, 7.2)
        painter.drawPath(arc)
        painter.drawPoint(QPointF(8.0, 10.5))

    elif name == "search":
        painter.drawEllipse(QPointF(7.0, 7.0), 4.4, 4.4)
        painter.drawLine(QPointF(10.3, 10.3), QPointF(13.6, 13.6))

    elif name == "eye":
        path = QPainterPath()
        path.moveTo(1.8, 8.0)
        path.quadTo(8.0, 2.8, 14.2, 8.0)
        path.quadTo(8.0, 13.2, 1.8, 8.0)
        painter.drawPath(path)
        painter.drawEllipse(QPointF(8.0, 8.0), 2.1, 2.1)

    elif name == "eye_off":
        path = QPainterPath()
        path.moveTo(1.8, 8.0)
        path.quadTo(8.0, 3.2, 14.2, 8.0)
        path.quadTo(8.0, 12.8, 1.8, 8.0)
        painter.drawPath(path)
        painter.drawLine(QPointF(2.6, 13.4), QPointF(13.4, 2.6))

    elif name == "copy":
        painter.drawRoundedRect(QRectF(5.4, 5.4, 8.0, 8.4), 1.4, 1.4)
        back = QPainterPath()
        back.moveTo(5.2, 10.6)
        back.lineTo(3.4, 10.6)
        back.quadTo(2.4, 10.6, 2.4, 9.6)
        back.lineTo(2.4, 3.4)
        back.quadTo(2.4, 2.4, 3.4, 2.4)
        back.lineTo(9.6, 2.4)
        back.quadTo(10.6, 2.4, 10.6, 3.4)
        back.lineTo(10.6, 5.2)
        painter.drawPath(back)

    elif name == "check":
        painter.drawLine(QPointF(3.0, 8.4), QPointF(6.4, 11.8))
        painter.drawLine(QPointF(6.4, 11.8), QPointF(13.2, 4.4))

    elif name == "external":
        box = QPainterPath()
        box.moveTo(11.6, 9.2)
        box.lineTo(11.6, 12.8)
        box.quadTo(11.6, 13.6, 10.8, 13.6)
        box.lineTo(3.2, 13.6)
        box.quadTo(2.4, 13.6, 2.4, 12.8)
        box.lineTo(2.4, 5.2)
        box.quadTo(2.4, 4.4, 3.2, 4.4)
        box.lineTo(6.8, 4.4)
        painter.drawPath(box)
        painter.drawLine(QPointF(9.2, 2.4), QPointF(13.6, 2.4))
        painter.drawLine(QPointF(13.6, 2.4), QPointF(13.6, 6.8))
        painter.drawLine(QPointF(7.6, 8.4), QPointF(13.4, 2.6))

    elif name == "edit":
        pen_path = QPainterPath()
        pen_path.moveTo(10.8, 2.6)
        pen_path.lineTo(13.4, 5.2)
        pen_path.lineTo(5.6, 13.0)
        pen_path.lineTo(2.5, 13.5)
        pen_path.lineTo(3.0, 10.4)
        pen_path.closeSubpath()
        painter.drawPath(pen_path)

    elif name == "trash":
        painter.drawLine(QPointF(2.6, 4.4), QPointF(13.4, 4.4))
        painter.drawLine(QPointF(6.0, 2.4), QPointF(10.0, 2.4))
        painter.drawLine(QPointF(6.0, 2.4), QPointF(5.5, 4.4))
        painter.drawLine(QPointF(10.0, 2.4), QPointF(10.5, 4.4))
        body = QPainterPath()
        body.moveTo(4.0, 4.4)
        body.lineTo(4.7, 13.2)
        body.lineTo(11.3, 13.2)
        body.lineTo(12.0, 4.4)
        painter.drawPath(body)
        painter.drawLine(QPointF(6.7, 6.8), QPointF(6.9, 10.8))
        painter.drawLine(QPointF(9.3, 6.8), QPointF(9.1, 10.8))

    elif name == "refresh":
        painter.drawArc(QRectF(2.6, 2.6, 10.8, 10.8), 35 * 16, 260 * 16)
        painter.drawLine(QPointF(11.2, 2.6), QPointF(13.2, 4.8))
        painter.drawLine(QPointF(13.2, 4.8), QPointF(10.2, 5.6))

    elif name == "chevron_down":
        painter.drawLine(QPointF(4.0, 6.0), QPointF(8.0, 10.2))
        painter.drawLine(QPointF(8.0, 10.2), QPointF(12.0, 6.0))

    elif name == "chevron_up":
        painter.drawLine(QPointF(4.0, 10.0), QPointF(8.0, 5.8))
        painter.drawLine(QPointF(8.0, 5.8), QPointF(12.0, 10.0))

    elif name == "chevron_right":
        painter.drawLine(QPointF(6.0, 4.0), QPointF(10.2, 8.0))
        painter.drawLine(QPointF(10.2, 8.0), QPointF(6.0, 12.0))

    elif name in ("arrow_up", "arrow_down"):
        # 分类排序用的实心三角箭头
        if name == "arrow_up":
            pts = QPolygonF([
                QPointF(8.0, 4.4),
                QPointF(12.4, 10.4),
                QPointF(3.6, 10.4),
            ])
        else:
            pts = QPolygonF([
                QPointF(8.0, 11.6),
                QPointF(12.4, 5.6),
                QPointF(3.6, 5.6),
            ])
        painter.setBrush(c)
        painter.drawPolygon(pts)

    painter.end()
    return pix


def make_icon(name: str, color: str = "#cbd5e1", size: int = 16) -> QIcon:
    """生成矢量 QIcon"""
    return QIcon(make_pixmap(name, color, size))


def apply_card_shadow(widget: QWidget, blur: int = 28, y_offset: int = 8, alpha: int = 140):
    """为无边框模态卡片添加柔和层次投影"""
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, y_offset)
    shadow.setColor(QColor(0, 0, 0, alpha))
    widget.setGraphicsEffect(shadow)


class VectorCheckBox(QCheckBox):
    """带矢量白色对勾绘制的暗色主题复选框"""
    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.isChecked():
            return
        opt = QStyleOptionButton()
        self.initStyleOption(opt)
        rect = self.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, opt, self)
        if rect.isValid():
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            pen = QPen(QColor("#ffffff"), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            cx = rect.x() + rect.width() / 2.0
            cy = rect.y() + rect.height() / 2.0
            painter.drawLine(QPointF(cx - 4.0, cy + 0.3), QPointF(cx - 1.2, cy + 3.2))
            painter.drawLine(QPointF(cx - 1.2, cy + 3.2), QPointF(cx + 4.2, cy - 2.8))


class VectorComboBox(QComboBox):
    """带 crisp 矢量下拉箭头的暗色下拉框"""
    def paintEvent(self, event):
        super().paintEvent(event)
        opt = QStyleOptionComboBox()
        self.initStyleOption(opt)
        arrow_rect = self.style().subControlRect(
            QStyle.ComplexControl.CC_ComboBox, opt, QStyle.SubControl.SC_ComboBoxArrow, self
        )
        if arrow_rect.isValid():
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            pen = QPen(QColor("#94a3b8"), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            cx = arrow_rect.center().x()
            cy = arrow_rect.center().y()
            painter.drawLine(QPointF(cx - 4.0, cy - 1.5), QPointF(cx, cy + 2.5))
            painter.drawLine(QPointF(cx, cy + 2.5), QPointF(cx + 4.0, cy - 1.5))


class ElidedLabel(QLabel):
    """支持超长文本自动尾部省略并保留完整悬浮提示的 QLabel"""
    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self._full_text = text or ""
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

    def sizeHint(self):
        fm = self.fontMetrics()
        w = fm.horizontalAdvance(self._full_text) + 4
        return QSize(w, max(super().sizeHint().height(), fm.height() + 2))

    def minimumSizeHint(self):
        fm = self.fontMetrics()
        return QSize(24, fm.height() + 2)

    def setText(self, text: str):
        self._full_text = text or ""
        self.updateGeometry()
        self._update_elided()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided()

    def _update_elided(self):
        fm = self.fontMetrics()
        avail = max(10, self.width())
        if fm.horizontalAdvance(self._full_text) <= avail:
            elided = self._full_text
        else:
            elided = fm.elidedText(self._full_text, Qt.TextElideMode.ElideRight, avail)
        super().setText(elided)
        if elided != self._full_text:
            self.setToolTip(self._full_text)
        else:
            self.setToolTip("")


class InputGroupFrame(QFrame):
    """统一外框与聚焦高亮的组合输入容器（输入框 + 显隐/生成内嵌按钮）"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("InputGroup")
        self._watched_edit = None

    def attach_line_edit(self, edit: QLineEdit):
        self._watched_edit = edit
        edit.installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj is self._watched_edit:
            if event.type() == QEvent.Type.FocusIn:
                self._set_focused(True)
            elif event.type() == QEvent.Type.FocusOut:
                self._set_focused(False)
        return super().eventFilter(obj, event)

    def _set_focused(self, focused: bool):
        self.setProperty("focused", "true" if focused else "false")
        self.style().unpolish(self)
        self.style().polish(self)


def format_colored_password_html(pwd: str) -> str:
    """将密码按字符类别（字母/数字/符号）分段着色为富文本 HTML，便于核对混淆字符"""
    if not pwd:
        return ""
    segments = []
    cur_color = None
    cur_chars = []
    for ch in pwd:
        if ch.isalpha():
            color = "#f8fafc"
        elif ch.isdigit():
            color = "#38bdf8"
        else:
            color = "#fbbf24"
        if color == cur_color:
            cur_chars.append(ch)
        else:
            if cur_chars:
                segments.append(f'<span style="color:{cur_color};">{html.escape("".join(cur_chars))}</span>')
            cur_color = color
            cur_chars = [ch]
    if cur_chars:
        segments.append(f'<span style="color:{cur_color};">{html.escape("".join(cur_chars))}</span>')
    return "".join(segments)


class PasswordDisplayLabel(QLabel):
    """支持掩码态与彩色明文态切换的密码展示标签"""
    MASK_TEXT = "••••••••••••••••"

    def __init__(self, text: str = "", parent=None, base_pt: int = 15):
        super().__init__(parent)
        self._base_pt = base_pt
        self._masked = True
        self._raw_password = ""
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.setWordWrap(True)
        self.set_masked()

    def set_masked(self):
        self._masked = True
        self._raw_password = ""
        self.setTextFormat(Qt.TextFormat.PlainText)
        font = self.font()
        font.setPointSize(self._base_pt)
        font.setBold(True)
        self.setFont(font)
        self.setStyleSheet("color: #38bdf8; letter-spacing: 2px; background: transparent;")
        super().setText(self.MASK_TEXT)

    def set_plain_password(self, pwd: str):
        self._masked = False
        self._raw_password = pwd or ""
        if not self._raw_password:
            self.setTextFormat(Qt.TextFormat.PlainText)
            font = self.font()
            font.setPointSize(max(12, self._base_pt - 2))
            font.setBold(False)
            self.setFont(font)
            self.setStyleSheet("color: #64748b; letter-spacing: 0px; background: transparent;")
            super().setText("(未设置密码)")
            return

        pt = self._base_pt
        if len(self._raw_password) > 36:
            pt = max(11, self._base_pt - 3)
        elif len(self._raw_password) > 26:
            pt = max(12, self._base_pt - 2)
        font = self.font()
        font.setPointSize(pt)
        font.setBold(True)
        self.setFont(font)
        self.setStyleSheet("letter-spacing: 0.6px; background: transparent;")
        self.setTextFormat(Qt.TextFormat.RichText)
        super().setText(format_colored_password_html(self._raw_password))

    def setText(self, text: str):
        if text == self.MASK_TEXT or not text:
            self.set_masked()
        else:
            self.set_plain_password(text)


class StrengthMiniBar(QWidget):
    """4 段式密码强度迷你指示条"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(56, 5)
        self._lit_count = 0
        self._color = QColor("#10b981")

    def set_strength(self, score: int, color: str):
        if score <= 0:
            self._lit_count = 0
        elif score < 40:
            self._lit_count = 1
        elif score < 60:
            self._lit_count = 2
        elif score < 80:
            self._lit_count = 3
        else:
            self._lit_count = 4
        self._color = QColor(color)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        seg_w = 11.5
        gap = 3.0
        h = float(self.height())
        dim = QColor("#1e293b")
        for i in range(4):
            x = i * (seg_w + gap)
            painter.setBrush(self._color if i < self._lit_count else dim)
            painter.drawRoundedRect(QRectF(x, 0.0, seg_w, h), 2.0, 2.0)

