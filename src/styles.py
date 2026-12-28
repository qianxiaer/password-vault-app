"""
现代化 UI 样式表 (QSS)
参考 1Password 8 / Apple Passwords 专业设计语言
采用 Obsidian 深邃黑曜石 + 静谧沉稳电光紫蓝微光体系
彻底根除文字标签黑块补丁，实现纯净通透现代卡片与低饱和商业级质感
"""

import os
import sys


def get_asset_path(filename: str) -> str:
    """自动兼容源码开发与 PyInstaller 单文件打包环境的资源路径定位"""
    candidates = []
    if hasattr(sys, '_MEIPASS'):
        candidates.append(os.path.join(sys._MEIPASS, "assets", filename))
        candidates.append(os.path.join(sys._MEIPASS, filename))
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates.append(os.path.join(base_dir, "assets", filename))
    for p in candidates:
        if os.path.exists(p):
            return p
    return os.path.join(base_dir, "assets", filename)


DARK_THEME_QSS = """
/* 全局基础设置：子容器默认透明，避免遮挡列表/卡片选中背景 */
QWidget {
    background-color: transparent;
    color: #f1f5f9;
    font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
    font-size: 13px;
    selection-background-color: #4f46e5;
    selection-color: #ffffff;
}

QMainWindow, QMessageBox, QInputDialog {
    background-color: #0b0f19;
    color: #f1f5f9;
}

QWidget#RootWindow {
    background-color: #0b0f19;
    border: 1px solid #1c263b;
}

QScrollArea, QScrollArea > QWidget > QWidget {
    background-color: transparent;
    border: none;
}

QToolTip {
    background-color: #162033;
    color: #e2e8f0;
    border: 1px solid #2a3c5c;
    border-radius: 6px;
    padding: 5px 9px;
    font-size: 12px;
}

/* 所有 QLabel 默认纯净透明底色 */
QLabel {
    background-color: transparent;
    color: #f1f5f9;
}

/* 沉浸式一体化自定义标题栏 */
QFrame#CustomTitleBar {
    background-color: #080c14;
    border-bottom: 1px solid #162032;
}

QLabel#TitleBarBrand {
    color: #cbd5e1;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.3px;
    background-color: transparent;
}

/* 经典三栏面板分割容器 */
QFrame#SidebarPane {
    background-color: #0d1322;
    border-right: 1px solid #162032;
}

QFrame#ListPane {
    background-color: #101829;
    border-right: 1px solid #162032;
}

QFrame#DetailPane {
    background-color: #0b0f19;
}

QFrame#SidebarDivider {
    background-color: #182338;
    border: none;
    max-height: 1px;
    min-height: 1px;
}

/* 侧边栏整行一体化导航条目 */
QFrame#NavRowFrame {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
}

QFrame#NavRowFrame:hover {
    background-color: #152036;
}

QFrame#NavRowFrame[active="true"] {
    background-color: #1b2a47;
    border: 1px solid #2b4270;
}

QLabel#NavRowText {
    color: #cbd5e1;
    font-size: 13px;
    font-weight: 500;
    background-color: transparent;
}

QLabel#NavRowText[active="true"] {
    color: #c7d2fe;
    font-weight: 600;
}

/* 侧边栏数量小胶囊 (右对齐独立微光徽章) */
QLabel#CountBadge {
    background-color: #152033;
    color: #7b8fa7;
    border-radius: 9px;
    padding: 1px 7px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#CountBadge[zero="true"] {
    background-color: transparent;
    color: #475569;
}

QLabel#CountBadge[alert="true"] {
    background-color: #3b2412;
    color: #fbbf24;
    border: 1px solid #78350f;
}

QLabel#CountBadge[active="true"] {
    background-color: #312e81;
    color: #e0e7ff;
    border: none;
}

/* 侧边栏底部工具按钮 (统一左对齐) */
QPushButton#SidebarToolButton {
    background-color: transparent;
    border: none;
    text-align: left;
    padding: 7px 10px;
    border-radius: 7px;
    color: #94a3b8;
    font-size: 13px;
    font-weight: 500;
}

QPushButton#SidebarToolButton:hover {
    background-color: #152036;
    color: #f8fafc;
}

QPushButton#SidebarToolButton:pressed {
    background-color: #11192b;
}

QPushButton#SidebarDangerToolButton {
    background-color: transparent;
    border: none;
    text-align: left;
    padding: 7px 10px;
    border-radius: 7px;
    color: #f87171;
    font-size: 13px;
    font-weight: 500;
}

QPushButton#SidebarDangerToolButton:hover {
    background-color: #2b141c;
    color: #fca5a5;
}

/* 详情区中的平铺信息卡片 */
QFrame#DetailCard {
    background-color: #111a2c;
    border: 1px solid #1c2942;
    border-radius: 11px;
}

QFrame#DetailCard:hover {
    border: 1px solid #2b4066;
    background-color: #131e33;
}

/* 详情区分组凭据卡片与极细分隔线 */
QFrame#DetailGroupCard {
    background-color: #111a2c;
    border: 1px solid #1c2942;
    border-radius: 12px;
}

QFrame#DetailFieldDivider {
    background-color: #1b2842;
    border: none;
    max-height: 1px;
    min-height: 1px;
}

QFrame#DetailHeaderDivider {
    background-color: #162032;
    border: none;
    max-height: 1px;
    min-height: 1px;
}

QLabel#StrengthPill {
    border-radius: 9px;
    padding: 1px 8px;
    font-size: 11px;
    font-weight: 600;
}

/* 详情卡片主字段大文本 */
QLabel#DetailFieldValue {
    font-size: 15px;
    font-weight: 600;
    color: #f8fafc;
    background-color: transparent;
}

/* 统一轻质感药丸操作按钮 */
QPushButton#ActionButton {
    background-color: #162236;
    border: 1px solid #233352;
    border-radius: 7px;
    padding: 5px 12px;
    color: #cbd5e1;
    font-size: 12px;
    font-weight: 500;
}

QPushButton#ActionButton:hover {
    background-color: #1f2f4a;
    border-color: #3b5078;
    color: #ffffff;
}

QPushButton#ActionButton:pressed {
    background-color: #121a2a;
}

QPushButton#ActionButton[favorited="true"] {
    background-color: #261e12;
    border-color: #b45309;
    color: #fbbf24;
}

QPushButton#ActionButton[favorited="true"]:hover {
    background-color: #332716;
    border-color: #d97706;
    color: #fde68a;
}

QPushButton#ActionPrimaryButton {
    background-color: #182745;
    border: 1px solid #35528a;
    border-radius: 7px;
    padding: 5px 12px;
    color: #93c5fd;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#ActionPrimaryButton:hover {
    background-color: #21365e;
    border-color: #4f73ba;
    color: #ffffff;
}

/* 危险删除操作药丸 */
QPushButton#ActionDangerButton {
    background-color: #27141a;
    border: 1px solid #4c1d28;
    border-radius: 7px;
    padding: 5px 12px;
    color: #fca5a5;
    font-size: 12px;
    font-weight: 500;
}

QPushButton#ActionDangerButton:hover {
    background-color: #dc2626;
    border-color: #ef4444;
    color: #ffffff;
}

/* 密码条目主从列表控件 */
QListWidget#VaultItemList {
    background-color: transparent;
    border: none;
    outline: none;
    padding: 2px 4px;
}

QListWidget#VaultItemList::item {
    background-color: #141e32;
    border: 1px solid #1c2a44;
    border-radius: 9px;
    margin: 3px 0px;
    padding: 0px;
    color: #e2e8f0;
}

QListWidget#VaultItemList::item:hover {
    background-color: #192640;
    border-color: #2e456e;
}

QListWidget#VaultItemList::item:selected {
    background-color: #1e2e4f;
    border: 1px solid #4f46e5;
    color: #ffffff;
}

/* 分类管理弹窗列表 */
QListWidget#CategoryList {
    background-color: #090e1a;
    border: 1px solid #1e2b42;
    border-radius: 8px;
    padding: 4px;
    outline: none;
}

QListWidget#CategoryList::item {
    padding: 0px;
    border-radius: 7px;
    margin: 2px 0px;
    color: #cbd5e1;
}

QListWidget#CategoryList::item:hover {
    background-color: #162238;
    color: #ffffff;
}

QListWidget#CategoryList::item:selected {
    background-color: #1e2e4f;
    border: 1px solid #4338ca;
    color: #c7d2fe;
    font-weight: 600;
}

/* 按钮体系 */
QPushButton {
    background-color: #1e293b;
    color: #f8fafc;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #2e3e5b;
    border-color: #475569;
}

QPushButton:pressed {
    background-color: #172033;
}

QPushButton#DangerButton {
    background-color: #27141a;
    border: 1px solid #4c1d28;
    border-radius: 7px;
    padding: 7px 14px;
    color: #fca5a5;
    font-weight: 500;
}

QPushButton#DangerButton:hover {
    background-color: #dc2626;
    border-color: #ef4444;
    color: #ffffff;
}

QPushButton#DangerButton:pressed {
    background-color: #b91c1c;
}

/* 分类排序的小方块按钮 */
QPushButton#OrderButton {
    background-color: #141e32;
    border: 1px solid #22304d;
    border-radius: 7px;
    padding: 0px;
}

QPushButton#OrderButton:hover {
    background-color: #1f2d4d;
    border-color: #3b4d73;
}

QPushButton#OrderButton:pressed {
    background-color: #0f172a;
}

QPushButton#OrderButton:disabled {
    background-color: #0d1524;
    border-color: #1a2438;
}

/* 主要操作按钮 (沉稳电光蓝紫渐变) */
QPushButton#PrimaryButton {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4338ca, stop:1 #4f46e5);
    color: #ffffff;
    border: none;
    font-weight: 600;
    padding: 8px 16px;
    border-radius: 7px;
}

QPushButton#PrimaryButton:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3730a3, stop:1 #4338ca);
}

QPushButton#PrimaryButton:pressed {
    background-color: #312e81;
}

QPushButton#PrimaryButton[copied="true"] {
    background-color: #065f46;
    border: 1px solid #10b981;
    color: #d1fae5;
}

/* 通栏高质感解锁大按钮 (44px) */
QPushButton#FullWidthPrimaryButton {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4338ca, stop:1 #4f46e5);
    color: #ffffff;
    border: none;
    font-size: 14px;
    font-weight: 600;
    border-radius: 9px;
    letter-spacing: 1px;
}

QPushButton#FullWidthPrimaryButton:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3730a3, stop:1 #4338ca);
}

QPushButton#FullWidthPrimaryButton:pressed {
    background-color: #312e81;
}

/* 搜索栏旁的专用正方形添加按钮 */
QPushButton#SquareAddButton {
    background-color: #4338ca;
    color: #ffffff;
    border: 1px solid #4f46e5;
    font-size: 15px;
    font-weight: bold;
    border-radius: 8px;
    padding: 0px;
}

QPushButton#SquareAddButton:hover {
    background-color: #4f46e5;
    border-color: #6366f1;
}

/* 搜索栏旁的次要功能正方形按钮 (如密码生成器) */
QPushButton#SquareToolButton {
    background-color: #141f33;
    color: #818cf8;
    border: 1px solid #1e2d48;
    font-size: 15px;
    border-radius: 8px;
    padding: 0px;
}

QPushButton#SquareToolButton:hover {
    background-color: #1c2b47;
    border-color: #3b5078;
    color: #ffffff;
}

QPushButton#SquareToolButton:pressed {
    background-color: #111a2a;
}

/* 幽灵与图标类次要按钮 */
QPushButton#GhostButton {
    background-color: transparent;
    border: none;
    color: #94a3b8;
    padding: 6px 10px;
    border-radius: 6px;
}

QPushButton#GhostButton:hover {
    background-color: #1a253a;
    color: #ffffff;
}

QPushButton#GhostButton:pressed {
    background-color: #121a28;
}

/* 输入框 */
QLineEdit, QTextEdit, QPlainTextEdit {
    background-color: #080c14;
    border: 1px solid #202b40;
    border-radius: 7px;
    padding: 8px 12px;
    color: #f8fafc;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #4f46e5;
    background-color: #0d1424;
}

QLineEdit#SearchInput {
    background-color: #090e1a;
    border: 1px solid #1f2b42;
    border-radius: 8px;
    padding: 6px 10px 6px 32px;
    color: #f8fafc;
}

QLineEdit#SearchInput:focus {
    border: 1px solid #4f46e5;
    background-color: #0d1424;
}

/* 一体化组合输入容器（密码框 + 显隐/生成按钮） */
QFrame#InputGroup {
    background-color: #080c14;
    border: 1px solid #202b40;
    border-radius: 8px;
}

QFrame#InputGroup[focused="true"] {
    border: 1px solid #4f46e5;
    background-color: #0d1424;
}

QLineEdit#GroupLineEdit {
    background-color: transparent;
    border: none;
    padding: 8px 12px;
    color: #f8fafc;
}

QLineEdit#GroupBigLineEdit {
    background-color: transparent;
    border: none;
    padding: 10px 14px;
    color: #f8fafc;
    font-size: 14px;
}

QPushButton#InputGroupButton {
    background-color: transparent;
    border: none;
    border-left: 1px solid #1b263b;
    border-radius: 0px;
    padding: 0px;
    color: #94a3b8;
}

QPushButton#InputGroupButton:hover {
    background-color: #162238;
    color: #ffffff;
}

QPushButton#InputGroupAccentButton {
    background-color: #18253f;
    border: none;
    border-left: 1px solid #243554;
    border-top-left-radius: 0px;
    border-bottom-left-radius: 0px;
    border-top-right-radius: 7px;
    border-bottom-right-radius: 7px;
    padding: 0px 12px;
    color: #a5b4fc;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#InputGroupAccentButton:hover {
    background-color: #233559;
    color: #ffffff;
}

/* 44px 高质感模态卡片输入框 */
QLineEdit#ModernBigInput {
    background-color: #080c14;
    border: 1px solid #202b40;
    border-radius: 8px;
    padding: 10px 14px;
    color: #f8fafc;
    font-size: 14px;
}

QLineEdit#ModernBigInput:focus {
    border: 1px solid #4f46e5;
    background-color: #0d1424;
}

/* 沉浸式模态弹窗外壳卡片 */
QFrame#ModalCardFrame {
    background-color: #0e1526;
    border: 1px solid #23314c;
    border-radius: 14px;
}

/* 错误提示胶囊药丸 */
QLabel#ErrorPill {
    background-color: #3b1419;
    color: #fca5a5;
    border: 1px solid #6b1f28;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 500;
}

/* 悬浮 Toast 提示胶囊 */
QLabel#FloatingToast {
    background-color: #0a2620;
    color: #6ee7b7;
    border: 1px solid #059669;
    border-radius: 14px;
    padding: 6px 18px;
    min-height: 28px;
    font-size: 12px;
    font-weight: 600;
}

/* 密码生成器预览与选项容器 */
QFrame#GenPreviewCard {
    background-color: #080c14;
    border: 1px solid #202b40;
    border-radius: 10px;
}

QFrame#GenOptionsCard {
    background-color: #0b1120;
    border: 1px solid #1b2740;
    border-radius: 10px;
}

/* 安全检查 KPI 统计卡片 */
QPushButton#AuditStatCard {
    background-color: #111a2c;
    border: 1px solid #1d2a42;
    border-radius: 10px;
    padding: 8px 6px;
}

QPushButton#AuditStatCard:hover {
    background-color: #152138;
    border-color: #2c4166;
}

QPushButton#AuditStatCard[tone="warn"] {
    background-color: rgba(245, 158, 11, 0.08);
    border-color: rgba(245, 158, 11, 0.45);
}

QPushButton#AuditStatCard[tone="reuse"] {
    background-color: rgba(232, 121, 249, 0.08);
    border-color: rgba(232, 121, 249, 0.45);
}

QPushButton#AuditStatCard[tone="danger"] {
    background-color: rgba(248, 113, 113, 0.08);
    border-color: rgba(248, 113, 113, 0.45);
}

QPushButton#AuditStatCard[active="true"] {
    background-color: #1a2847;
    border: 1px solid #4f46e5;
}

QFrame#AuditCleanCard {
    background-color: #0b241f;
    border: 1px solid #134e4a;
    border-radius: 12px;
}

/* 下拉菜单 */
QComboBox {
    background-color: #080c14;
    border: 1px solid #202b40;
    border-radius: 7px;
    padding: 7px 12px;
    color: #f8fafc;
}

QComboBox:hover {
    border-color: #3b5078;
}

QComboBox::drop-down {
    border: none;
    width: 26px;
}

QComboBox::down-arrow {
    image: none;
    border: none;
}

QComboBox QAbstractItemView {
    background-color: #141e30;
    border: 1px solid #24334f;
    selection-background-color: #4338ca;
    selection-color: #ffffff;
    padding: 6px;
    border-radius: 6px;
    outline: none;
}

/* 滑动条 Slider */
QSlider::groove:horizontal {
    border: none;
    height: 6px;
    background: #1e293b;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: #4f46e5;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #818cf8;
    border: 2px solid #ffffff;
    width: 16px;
    margin-top: -5px;
    margin-bottom: -5px;
    border-radius: 8px;
}

QSlider::handle:horizontal:hover {
    background: #a5b4fc;
}

/* 复选框 Checkbox */
QCheckBox {
    spacing: 9px;
    color: #cbd5e1;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid #334155;
    background-color: #080c14;
}

QCheckBox::indicator:hover {
    border-color: #4f46e5;
}

QCheckBox::indicator:checked {
    background-color: #4f46e5;
    border-color: #6366f1;
}

/* 优雅暗黑极细滚动条 */
QScrollBar:vertical {
    border: none;
    background: transparent;
    width: 6px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background: #202d45;
    min-height: 24px;
    border-radius: 3px;
}

QScrollBar::handle:vertical:hover {
    background: #3b5078;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* 去掉滑槽默认纹理，否则透明背景下会露出点状凹槽 */
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}

/* 弹窗与对话框 */
QDialog {
    background-color: transparent;
}

/* 特殊标签 */
QLabel#MutedLabel {
    color: #7c8da6;
    font-size: 11px;
    font-weight: 500;
    background-color: transparent;
}

QLabel#SectionHeader {
    color: #5b6d87;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    background-color: transparent;
}

QLabel#DetailTitle {
    font-size: 19px;
    font-weight: 700;
    color: #ffffff;
    letter-spacing: 0.2px;
    background-color: transparent;
}

QLabel#CategoryBadge {
    background-color: #172338;
    color: #93c5fd;
    border: 1px solid #233554;
    border-radius: 6px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 600;
}
"""
