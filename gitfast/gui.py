"""
GitFast GUI - 现代化 PyQt6 界面
简洁美观，只有一个核心操作：开始/停止加速

新增功能:
- 系统托盘图标（最小化到托盘）
- 深色/浅色主题切换
- 开机自启动选项
- 过渡动画效果
"""

import json
import logging
import sys
from pathlib import Path

logger = logging.getLogger("gitfast.gui")

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QProgressBar, QFrame, QMenu,
    QMessageBox, QDialog, QListWidget, QListWidgetItem,
    QSystemTrayIcon, QGroupBox, QCheckBox, QComboBox
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QSize,
    QPropertyAnimation, QEasingCurve, QParallelAnimationGroup,
    QSequentialAnimationGroup, QPoint, QRect
)
from PyQt6.QtGui import (
    QFont, QColor, QPalette, QIcon, QAction, QPainter, QPixmap,
    QRadialGradient, QLinearGradient
)

from .core import GitFastCore


# ── 设置管理 ──────────────────────────────────────────────────────

_SETTINGS_FILE = Path(__file__).resolve().parent.parent / "settings.json"

_DEFAULT_SETTINGS = {
    "theme": "dark",
    "auto_start": False,
    "minimize_to_tray": True,
    "auto_update_interval": 6,  # 自动更新间隔（小时），0 表示禁用
}


def _load_settings() -> dict:
    """加载用户设置"""
    if _SETTINGS_FILE.exists():
        try:
            data = json.loads(_SETTINGS_FILE.read_text(encoding="utf-8"))
            merged = {**_DEFAULT_SETTINGS, **data}
            return merged
        except (json.JSONDecodeError, OSError):
            pass
    return dict(_DEFAULT_SETTINGS)


def _save_settings(settings: dict):
    """保存用户设置"""
    try:
        _SETTINGS_FILE.write_text(
            json.dumps(settings, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        pass


# ── 图标生成 ──────────────────────────────────────────────────────

def _create_tray_icon(color1: str = "#6366f1", color2: str = "#8b5cf6") -> QIcon:
    """程序化生成托盘图标（闪电⚡形状）"""
    size = 64
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # 圆形背景
    gradient = QRadialGradient(size / 2, size / 2, size / 2)
    gradient.setColorAt(0, QColor(color1))
    gradient.setColorAt(1, QColor(color2))
    painter.setBrush(gradient)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(2, 2, size - 4, size - 4)

    # ⚡ 闪电符号
    painter.setPen(QPen(QColor("white"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    from PyQt6.QtGui import QPolygon
    from PyQt6.QtCore import QPoint as QPt

    # 闪电路径（简化的折线）
    points = [
        QPt(28, 12), QPt(36, 12), QPt(30, 30),
        QPt(40, 30), QPt(24, 54), QPt(30, 32),
        QPt(22, 32),
    ]
    from PyQt6.QtGui import QPainterPath
    path = QPainterPath()
    path.moveTo(points[0])
    for p in points[1:]:
        path.lineTo(p)
    painter.setPen(QPen(QColor("white"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.drawPath(path)

    painter.end()
    return QIcon(pixmap)


def _create_status_icon(active: bool) -> QIcon:
    """根据加速状态创建不同颜色的图标"""
    if active:
        return _create_tray_icon("#00c853", "#00e676")
    return _create_tray_icon("#6366f1", "#8b5cf6")


# ── 主题样式 ──────────────────────────────────────────────────────

DARK_STYLE = """
QMainWindow {
    background-color: #1a1a2e;
}

QWidget {
    color: #e0e0e0;
    font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
}

/* 标题 */
QLabel#titleLabel {
    color: #ffffff;
    font-size: 22px;
    font-weight: bold;
}

QLabel#subtitleLabel {
    color: #8888aa;
    font-size: 12px;
}

/* 状态指示 */
QLabel#statusLabel {
    font-size: 16px;
    font-weight: bold;
}

QLabel#statusLabel[active="true"] {
    color: #00e676;
}

QLabel#statusLabel[active="false"] {
    color: #ff5252;
}

/* 主按钮 */
QPushButton#mainButton {
    font-size: 18px;
    font-weight: bold;
    border: none;
    border-radius: 12px;
    padding: 16px 48px;
    min-width: 200px;
    min-height: 56px;
}

QPushButton#mainButton[active="false"] {
    background-color: #00c853;
    color: white;
}

QPushButton#mainButton[active="false"]:hover {
    background-color: #00e676;
}

QPushButton#mainButton[active="false"]:pressed {
    background-color: #00a844;
}

QPushButton#mainButton[active="true"] {
    background-color: #ff1744;
    color: white;
}

QPushButton#mainButton[active="true"]:hover {
    background-color: #ff5252;
}

QPushButton#mainButton[active="true"]:pressed {
    background-color: #d50000;
}

QPushButton#mainButton:disabled {
    background-color: #424242;
    color: #888;
}

/* 进度条 */
QProgressBar {
    border: none;
    border-radius: 4px;
    background-color: #2a2a4a;
    text-align: center;
    color: #aaa;
    font-size: 11px;
    max-height: 8px;
}

QProgressBar::chunk {
    border-radius: 4px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #6366f1, stop:1 #8b5cf6);
}

/* 状态消息 */
QLabel#messageLabel {
    color: #aaa;
    font-size: 12px;
}

/* 域名列表 */
QGroupBox {
    border: 1px solid #2a2a4a;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 16px;
    font-size: 12px;
    color: #8888aa;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
}

QLabel#domainItem {
    color: #b0b0d0;
    font-size: 11px;
    padding: 2px 0;
}

QLabel#ipItem {
    color: #6366f1;
    font-size: 11px;
    font-family: "Consolas", "Courier New", monospace;
    padding: 2px 0;
}

/* 底部按钮 */
QPushButton#linkButton {
    background: transparent;
    border: none;
    color: #6366f1;
    font-size: 11px;
    text-decoration: underline;
}

QPushButton#linkButton:hover {
    color: #8b5cf6;
}

/* 弹窗 */
QDialog {
    background-color: #1e1e3a;
}

QListWidget {
    background-color: #1a1a2e;
    border: 1px solid #2a2a4a;
    border-radius: 6px;
    color: #e0e0e0;
    font-size: 12px;
}

QListWidget::item {
    padding: 8px;
    border-bottom: 1px solid #2a2a4a;
}

QListWidget::item:selected {
    background-color: #6366f1;
    color: white;
}

QMessageBox {
    background-color: #1e1e3a;
}

/* 设置复选框 */
QCheckBox {
    color: #b0b0d0;
    font-size: 12px;
    spacing: 8px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 3px;
    border: 1px solid #6366f1;
    background-color: transparent;
}

QCheckBox::indicator:checked {
    background-color: #6366f1;
    border-color: #6366f1;
}

QCheckBox::indicator:hover {
    border-color: #8b5cf6;
}
"""

LIGHT_STYLE = """
QMainWindow {
    background-color: #f5f5f5;
}

QWidget {
    color: #333333;
    font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
}

/* 标题 */
QLabel#titleLabel {
    color: #1a1a2e;
    font-size: 22px;
    font-weight: bold;
}

QLabel#subtitleLabel {
    color: #666666;
    font-size: 12px;
}

/* 状态指示 */
QLabel#statusLabel {
    font-size: 16px;
    font-weight: bold;
}

QLabel#statusLabel[active="true"] {
    color: #00a844;
}

QLabel#statusLabel[active="false"] {
    color: #d32f2f;
}

/* 主按钮 */
QPushButton#mainButton {
    font-size: 18px;
    font-weight: bold;
    border: none;
    border-radius: 12px;
    padding: 16px 48px;
    min-width: 200px;
    min-height: 56px;
}

QPushButton#mainButton[active="false"] {
    background-color: #00c853;
    color: white;
}

QPushButton#mainButton[active="false"]:hover {
    background-color: #00e676;
}

QPushButton#mainButton[active="false"]:pressed {
    background-color: #00a844;
}

QPushButton#mainButton[active="true"] {
    background-color: #ff1744;
    color: white;
}

QPushButton#mainButton[active="true"]:hover {
    background-color: #ff5252;
}

QPushButton#mainButton[active="true"]:pressed {
    background-color: #d50000;
}

QPushButton#mainButton:disabled {
    background-color: #bdbdbd;
    color: #888;
}

/* 进度条 */
QProgressBar {
    border: none;
    border-radius: 4px;
    background-color: #e0e0e0;
    text-align: center;
    color: #666;
    font-size: 11px;
    max-height: 8px;
}

QProgressBar::chunk {
    border-radius: 4px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #5c6bc0, stop:1 #7c4dff);
}

/* 状态消息 */
QLabel#messageLabel {
    color: #666;
    font-size: 12px;
}

/* 域名列表 */
QGroupBox {
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 16px;
    font-size: 12px;
    color: #888;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
}

QLabel#domainItem {
    color: #444;
    font-size: 11px;
    padding: 2px 0;
}

QLabel#ipItem {
    color: #5c6bc0;
    font-size: 11px;
    font-family: "Consolas", "Courier New", monospace;
    padding: 2px 0;
}

/* 底部按钮 */
QPushButton#linkButton {
    background: transparent;
    border: none;
    color: #5c6bc0;
    font-size: 11px;
    text-decoration: underline;
}

QPushButton#linkButton:hover {
    color: #7c4dff;
}

/* 弹窗 */
QDialog {
    background-color: #ffffff;
}

QListWidget {
    background-color: #f5f5f5;
    border: 1px solid #e0e0e0;
    border-radius: 6px;
    color: #333;
    font-size: 12px;
}

QListWidget::item {
    padding: 8px;
    border-bottom: 1px solid #e0e0e0;
}

QListWidget::item:selected {
    background-color: #5c6bc0;
    color: white;
}

QMessageBox {
    background-color: #ffffff;
}

/* 设置复选框 */
QCheckBox {
    color: #444;
    font-size: 12px;
    spacing: 8px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 3px;
    border: 1px solid #5c6bc0;
    background-color: transparent;
}

QCheckBox::indicator:checked {
    background-color: #5c6bc0;
    border-color: #5c6bc0;
}

QCheckBox::indicator:hover {
    border-color: #7c4dff;
}
"""

THEMES = {
    "dark": DARK_STYLE,
    "light": LIGHT_STYLE,
}


# ── 开机自启动管理 ────────────────────────────────────────────────

def _is_autostart_enabled() -> bool:
    """检查是否已设置开机自启"""
    if sys.platform == "win32":
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0, winreg.KEY_READ
            )
            try:
                winreg.QueryValueEx(key, "GitFast")
                winreg.CloseKey(key)
                return True
            except FileNotFoundError:
                winreg.CloseKey(key)
                return False
        except Exception:
            return False
    else:
        # Linux: 检查 XDG autostart
        desktop_file = Path.home() / ".config" / "autostart" / "gitfast.desktop"
        return desktop_file.exists()


def _set_autostart(enable: bool):
    """设置/取消开机自启"""
    if sys.platform == "win32":
        try:
            import winreg
            import subprocess
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0, winreg.KEY_SET_VALUE
            )
            if enable:
                exe = sys.executable
                args = " ".join(f'"{a}"' for a in sys.argv)
                winreg.SetValueEx(key, "GitFast", 0, winreg.REG_SZ, f'"{exe}" {args}')
            else:
                try:
                    winreg.DeleteValue(key, "GitFast")
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
        except Exception:
            pass
    else:
        # Linux: XDG autostart
        autostart_dir = Path.home() / ".config" / "autostart"
        autostart_dir.mkdir(parents=True, exist_ok=True)
        desktop_file = autostart_dir / "gitfast.desktop"
        if enable:
            exe = sys.executable
            args = " ".join(sys.argv)
            content = f"""[Desktop Entry]
Type=Application
Name=GitFast
Exec={exe} {args}
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
Comment=GitHub Accelerator
"""
            desktop_file.write_text(content, encoding="utf-8")
        else:
            if desktop_file.exists():
                desktop_file.unlink()


# ── 后台工作线程 ──────────────────────────────────────────────────

class AccelerateWorker(QThread):
    """加速工作线程"""
    progress = pyqtSignal(str, float)  # message, percentage
    finished = pyqtSignal(bool, str, dict)  # success, message, ip_map

    def __init__(self, core: GitFastCore):
        super().__init__()
        self.core = core

    def run(self):
        result = self.core.start_acceleration(
            progress_callback=lambda msg, pct: self.progress.emit(msg, pct)
        )
        self.finished.emit(result.success, result.message, result.ip_map)


class StopWorker(QThread):
    """停止加速工作线程"""
    finished = pyqtSignal(bool, str)

    def __init__(self, core: GitFastCore):
        super().__init__()
        self.core = core

    def run(self):
        result = self.core.stop_acceleration()
        self.finished.emit(result.success, result.message)


class UpdateWorker(QThread):
    """IP 更新工作线程"""
    progress = pyqtSignal(str, float)  # message, percentage
    finished = pyqtSignal(bool, str, dict)  # success, message, ip_map

    def __init__(self, core: GitFastCore):
        super().__init__()
        self.core = core

    def run(self):
        result = self.core.update_acceleration(
            progress_callback=lambda msg, pct: self.progress.emit(msg, pct)
        )
        self.finished.emit(result.success, result.message, result.ip_map)


# ── 主窗口 ────────────────────────────────────────────────────────

class GitFastWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.core = GitFastCore()
        self._worker = None
        self._is_active = False
        self._ip_map = {}
        self._settings = _load_settings()

        self._init_ui()
        self._init_tray()
        self._init_auto_update_timer()
        self._check_initial_state()
        self._apply_theme(self._settings.get("theme", "dark"), animate=False)
        self._init_update_interval_combo()

    def _init_ui(self):
        """初始化界面"""
        self.setWindowTitle("GitFast - GitHub 加速器")
        self.setFixedSize(420, 560)

        # 中心部件
        central = QWidget()
        self.setCentralWidget(central)
        self._central_layout = layout = QVBoxLayout(central)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(12)

        # ── 顶部：标题 + 状态 ──
        title_layout = QVBoxLayout()
        title_layout.setSpacing(4)

        self.title_label = QLabel("⚡ GitFast")
        self.title_label.setObjectName("titleLabel")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_layout.addWidget(self.title_label)

        self.subtitle_label = QLabel("GitHub 极速访问")
        self.subtitle_label.setObjectName("subtitleLabel")
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_layout.addWidget(self.subtitle_label)

        layout.addLayout(title_layout)
        layout.addSpacing(16)

        # ── 状态指示 ──
        self.status_label = QLabel("● 未加速")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setProperty("active", "false")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        layout.addSpacing(20)

        # ── 主按钮 ──
        self.main_button = QPushButton("🚀 开始加速")
        self.main_button.setObjectName("mainButton")
        self.main_button.setProperty("active", "false")
        self.main_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.main_button.clicked.connect(self._on_main_button_click)
        layout.addWidget(self.main_button, alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addSpacing(16)

        # ── 进度条 ──
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)

        # ── 状态消息 ──
        self.message_label = QLabel("")
        self.message_label.setObjectName("messageLabel")
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message_label.setWordWrap(True)
        layout.addWidget(self.message_label)

        layout.addSpacing(8)

        # ── 域名/IP 详情（加速后显示）──
        self.detail_group = QGroupBox("加速详情")
        self.detail_layout = QVBoxLayout()
        self.detail_group.setLayout(self.detail_layout)
        self.detail_group.hide()
        layout.addWidget(self.detail_group)

        # 弹性空间
        layout.addStretch()

        # ── 设置栏（主题切换 + 开机自启）──
        settings_layout = QHBoxLayout()
        settings_layout.setSpacing(16)

        self.theme_button = QPushButton("🌙 深色")
        self.theme_button.setObjectName("linkButton")
        self.theme_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_button.setToolTip("切换深色/浅色主题")
        self.theme_button.clicked.connect(self._toggle_theme)
        settings_layout.addWidget(self.theme_button)

        self.autostart_checkbox = QCheckBox("开机自启")
        self.autostart_checkbox.setChecked(self._settings.get("auto_start", False))
        self.autostart_checkbox.setToolTip("开机时自动启动 GitFast")
        self.autostart_checkbox.toggled.connect(self._on_autostart_toggled)
        settings_layout.addWidget(self.autostart_checkbox)

        # 自动更新间隔选择
        self.update_interval_combo = QComboBox()
        self.update_interval_combo.addItems(["禁用", "3 小时", "6 小时", "12 小时", "24 小时"])
        self.update_interval_combo.setToolTip("设置 IP 自动更新间隔")
        self.update_interval_combo.currentIndexChanged.connect(self._on_update_interval_changed)
        settings_layout.addWidget(QLabel("自动更新:"))
        settings_layout.addWidget(self.update_interval_combo)

        settings_layout.addStretch()
        layout.addLayout(settings_layout)

        # ── 底部操作栏 ──
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(16)

        self.backup_button = QPushButton("📂 备份管理")
        self.backup_button.setObjectName("linkButton")
        self.backup_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.backup_button.clicked.connect(self._show_backups)
        bottom_layout.addWidget(self.backup_button)

        self.about_button = QPushButton("ℹ️ 关于")
        self.about_button.setObjectName("linkButton")
        self.about_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.about_button.clicked.connect(self._show_about)
        bottom_layout.addWidget(self.about_button)

        bottom_layout.addStretch()

        layout.addLayout(bottom_layout)

    def _init_tray(self):
        """初始化系统托盘"""
        self._tray_icon = QSystemTrayIcon(self)
        self._tray_icon.setIcon(_create_tray_icon())
        self._tray_icon.setToolTip("GitFast - GitHub 加速器")
        self._tray_icon.activated.connect(self._on_tray_activated)

        # 托盘右键菜单
        tray_menu = QMenu()

        show_action = QAction("显示窗口", self)
        show_action.triggered.connect(self._show_from_tray)
        tray_menu.addAction(show_action)

        tray_menu.addSeparator()

        self._tray_toggle_action = QAction("🚀 开始加速", self)
        self._tray_toggle_action.triggered.connect(self._on_main_button_click)
        tray_menu.addAction(self._tray_toggle_action)

        tray_menu.addSeparator()

        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self._quit_app)
        tray_menu.addAction(quit_action)

        self._tray_icon.setContextMenu(tray_menu)
        self._tray_icon.show()

    def _init_auto_update_timer(self):
        """初始化自动更新定时器"""
        self._update_timer = QTimer()
        self._update_timer.timeout.connect(self._auto_update_ips)
        self._update_worker = None

    def _init_update_interval_combo(self):
        """初始化更新间隔下拉框"""
        interval_hours = self._settings.get("auto_update_interval", 6)
        interval_index_map = {0: 0, 3: 1, 6: 2, 12: 3, 24: 4}
        index = interval_index_map.get(interval_hours, 2)
        self.update_interval_combo.setCurrentIndex(index)

    def _start_auto_update_timer(self):
        """启动自动更新定时器"""
        interval_hours = self._settings.get("auto_update_interval", 6)
        if interval_hours > 0:
            interval_ms = interval_hours * 60 * 60 * 1000  # 转换为毫秒
            self._update_timer.start(interval_ms)
            logger.info("自动更新定时器已启动，间隔 %d 小时", interval_hours)
        else:
            logger.info("自动更新已禁用")

    def _stop_auto_update_timer(self):
        """停止自动更新定时器"""
        self._update_timer.stop()
        logger.info("自动更新定时器已停止")

    def _auto_update_ips(self):
        """定时自动更新 IP"""
        if not self._is_active:
            return

        logger.info("触发定时 IP 更新")
        self._update_worker = UpdateWorker(self.core)
        self._update_worker.progress.connect(self._on_update_progress)
        self._update_worker.finished.connect(self._on_update_done)
        self._update_worker.start()

        # 显示更新状态
        self.message_label.setText("🔄 正在自动更新 IP...")

    def _on_update_progress(self, message: str, percentage: float):
        """更新进度回调"""
        self.message_label.setText(f"🔄 {message}")

    def _on_update_done(self, success: bool, message: str, ip_map: dict):
        """更新完成回调"""
        if success:
            self._ip_map = ip_map
            self._show_detail(ip_map)
            self.message_label.setText(f"✅ {message}")
            self._tray_icon.showMessage(
                "GitFast",
                f"✅ IP 已自动更新！优化了 {len(ip_map)} 个域名",
                QSystemTrayIcon.MessageIcon.Information,
                3000,
            )
        else:
            self.message_label.setText(f"⚠️ 自动更新失败：{message}")
            logger.warning("自动更新失败：%s", message)

    def _on_tray_activated(self, reason):
        """托盘图标被点击"""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_from_tray()

    def _show_from_tray(self):
        """从托盘恢复显示窗口"""
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def _update_tray_state(self):
        """更新托盘图标和菜单状态"""
        if self._is_active:
            self._tray_icon.setIcon(_create_status_icon(True))
            self._tray_toggle_action.setText("⏹ 停止加速")
            self._tray_icon.setToolTip("GitFast - 加速中")
        else:
            self._tray_icon.setIcon(_create_status_icon(False))
            self._tray_toggle_action.setText("🚀 开始加速")
            self._tray_icon.setToolTip("GitFast - GitHub 加速器")

    # ── 主题切换 ───────────────────────────────────────────────────

    def _apply_theme(self, theme: str, animate: bool = True):
        """应用主题"""
        stylesheet = THEMES.get(theme, DARK_STYLE)

        if animate and hasattr(self, '_central_layout'):
            # 淡出 → 切换 → 淡入
            self._fade_animation(stylesheet)
        else:
            self.setStyleSheet(stylesheet)
            self._update_theme_button(theme)
            self._update_theme_palette(theme)

    def _fade_animation(self, new_stylesheet: str):
        """主题切换的淡入淡出动画"""
        # 使用窗口透明度动画
        self._fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self._fade_anim.setDuration(150)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutQuad)

        # 淡出
        self._fade_anim.setStartValue(1.0)
        self._fade_anim.setEndValue(0.6)
        self._fade_anim.finished.connect(lambda: self._fade_in(new_stylesheet))
        self._fade_anim.start()

    def _fade_in(self, new_stylesheet: str):
        """淡入（切换样式后）"""
        self.setStyleSheet(new_stylesheet)
        current_theme = "light" if new_stylesheet == LIGHT_STYLE else "dark"
        self._update_theme_button(current_theme)
        self._update_theme_palette(current_theme)

        self._fade_anim2 = QPropertyAnimation(self, b"windowOpacity")
        self._fade_anim2.setDuration(150)
        self._fade_anim2.setEasingCurve(QEasingCurve.Type.InQuad)
        self._fade_anim2.setStartValue(0.6)
        self._fade_anim2.setEndValue(1.0)
        self._fade_anim2.start()

    def _update_theme_button(self, theme: str):
        """更新主题切换按钮文字"""
        if theme == "dark":
            self.theme_button.setText("☀️ 浅色")
        else:
            self.theme_button.setText("🌙 深色")

    def _update_theme_palette(self, theme: str):
        """更新应用程序调色板"""
        app = QApplication.instance()
        if not app:
            return
        palette = QPalette()
        if theme == "dark":
            palette.setColor(QPalette.ColorRole.Window, QColor("#1a1a2e"))
            palette.setColor(QPalette.ColorRole.WindowText, QColor("#e0e0e0"))
            palette.setColor(QPalette.ColorRole.Base, QColor("#1a1a2e"))
            palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#2a2a4a"))
            palette.setColor(QPalette.ColorRole.Text, QColor("#e0e0e0"))
            palette.setColor(QPalette.ColorRole.Button, QColor("#2a2a4a"))
            palette.setColor(QPalette.ColorRole.ButtonText, QColor("#e0e0e0"))
            palette.setColor(QPalette.ColorRole.Highlight, QColor("#6366f1"))
            palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        else:
            palette.setColor(QPalette.ColorRole.Window, QColor("#f5f5f5"))
            palette.setColor(QPalette.ColorRole.WindowText, QColor("#333333"))
            palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
            palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#eeeeee"))
            palette.setColor(QPalette.ColorRole.Text, QColor("#333333"))
            palette.setColor(QPalette.ColorRole.Button, QColor("#e0e0e0"))
            palette.setColor(QPalette.ColorRole.ButtonText, QColor("#333333"))
            palette.setColor(QPalette.ColorRole.Highlight, QColor("#5c6bc0"))
            palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        app.setPalette(palette)

    def _toggle_theme(self):
        """切换主题"""
        current = self._settings.get("theme", "dark")
        new_theme = "light" if current == "dark" else "dark"
        self._settings["theme"] = new_theme
        _save_settings(self._settings)
        self._apply_theme(new_theme, animate=True)

    # ── 开机自启动 ─────────────────────────────────────────────────

    def _on_autostart_toggled(self, checked: bool):
        """开机自启开关"""
        _set_autostart(checked)
        self._settings["auto_start"] = checked
        _save_settings(self._settings)

    def _on_update_interval_changed(self, index: int):
        """自动更新间隔变更"""
        interval_map = {0: 0, 1: 3, 2: 6, 3: 12, 4: 24}  # 索引 -> 小时
        interval_hours = interval_map.get(index, 6)
        self._settings["auto_update_interval"] = interval_hours
        _save_settings(self._settings)

        # 如果加速正在运行，更新定时器
        if self._is_active:
            if interval_hours > 0:
                self._start_auto_update_timer()
            else:
                self._stop_auto_update_timer()

    # ── 窗口显示动画 ──────────────────────────────────────────────

    def showEvent(self, event):
        """窗口显示时的淡入动画"""
        super().showEvent(event)
        self._show_anim = QPropertyAnimation(self, b"windowOpacity")
        self._show_anim.setDuration(300)
        self._show_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._show_anim.setStartValue(0.0)
        self._show_anim.setEndValue(1.0)
        self._show_anim.start()

    # ── 按钮点击动画 ──────────────────────────────────────────────

    def _animate_button_pulse(self):
        """主按钮脉冲动画（加速中时）"""
        if not self._is_active:
            return
        self._pulse_anim = QPropertyAnimation(self.main_button, b"geometry")
        self._pulse_anim.setDuration(600)
        self._pulse_anim.setEasingCurve(QEasingCurve.Type.InOutSine)
        geo = self.main_button.geometry()
        # 微小的缩放脉冲
        self._pulse_anim.setKeyValueAt(0.0, QRect(geo.x(), geo.y(), geo.width(), geo.height()))
        self._pulse_anim.setKeyValueAt(0.5, QRect(geo.x() - 2, geo.y() - 1, geo.width() + 4, geo.height() + 2))
        self._pulse_anim.setKeyValueAt(1.0, QRect(geo.x(), geo.y(), geo.width(), geo.height()))
        self._pulse_anim.start()

    # ── 初始化状态 ────────────────────────────────────────────────

    def _check_initial_state(self):
        """检查上次的加速状态"""
        state = self.core.load_state()
        if state and state.get("active"):
            self._is_active = True
            self._ip_map = state.get("ip_map", {})
            self._update_ui_active()
            self._update_tray_state()
            # 启动自动更新定时器
            self._start_auto_update_timer()

    # ── 按钮事件 ──────────────────────────────────────────────────

    def _on_main_button_click(self):
        """主按钮点击"""
        if self._is_active:
            self._stop_acceleration()
        else:
            self._start_acceleration()

    def _start_acceleration(self):
        """开始加速"""
        self.main_button.setEnabled(False)
        self.main_button.setText("⏳ 加速中...")
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.message_label.setText("正在准备...")
        self.detail_group.hide()

        self._worker = AccelerateWorker(self.core)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_accelerate_done)
        self._worker.start()

    def _stop_acceleration(self):
        """停止加速"""
        self.main_button.setEnabled(False)
        self.main_button.setText("⏳ 停止中...")
        self.message_label.setText("正在恢复 hosts 文件...")

        self._worker = StopWorker(self.core)
        self._worker.finished.connect(self._on_stop_done)
        self._worker.start()

    # ── 线程回调 ──────────────────────────────────────────────────

    def _on_progress(self, message: str, percentage: float):
        """进度更新"""
        self.message_label.setText(message)
        self._smooth_progress(int(percentage))

    def _smooth_progress(self, target: int):
        """平滑进度条动画"""
        current = self.progress_bar.value()
        if current == target:
            self.progress_bar.setValue(target)
            return
        self._progress_anim = QPropertyAnimation(self.progress_bar, b"value")
        self._progress_anim.setDuration(200)
        self._progress_anim.setEasingCurve(QEasingCurve.Type.OutQuad)
        self._progress_anim.setStartValue(current)
        self._progress_anim.setEndValue(target)
        self._progress_anim.start()

    def _on_accelerate_done(self, success: bool, message: str, ip_map: dict):
        """加速完成"""
        self.main_button.setEnabled(True)
        self.progress_bar.hide()

        if success:
            self._is_active = True
            self._ip_map = ip_map
            self._update_ui_active()
            self._update_tray_state()
            self._show_detail(ip_map)
            # 启动自动更新定时器
            self._start_auto_update_timer()
            # 加速成功时显示托盘通知
            self._tray_icon.showMessage(
                "GitFast",
                f"✅ 加速已开启！优化了 {len(ip_map)} 个域名",
                QSystemTrayIcon.MessageIcon.Information,
                3000,
            )
        else:
            self._update_ui_inactive()
            self._update_tray_state()
            self.message_label.setText(f"❌ {message}")

    def _on_stop_done(self, success: bool, message: str):
        """停止完成"""
        self.main_button.setEnabled(True)

        if success:
            self._is_active = False
            self._ip_map = {}
            self._update_ui_inactive()
            self._update_tray_state()
            self.detail_group.hide()
            # 停止自动更新定时器
            self._stop_auto_update_timer()
            self._tray_icon.showMessage(
                "GitFast",
                f"⏹ {message}",
                QSystemTrayIcon.MessageIcon.Information,
                2000,
            )
        else:
            self._update_ui_active()
            self._update_tray_state()

        self.message_label.setText(f"{'✅' if success else '❌'} {message}")

    # ── UI 更新 ───────────────────────────────────────────────────

    def _update_ui_active(self):
        """更新为加速状态 UI"""
        self.status_label.setText("● 加速中")
        self.status_label.setProperty("active", "true")
        self.main_button.setText("⏹ 停止加速")
        self.main_button.setProperty("active", "true")
        self.message_label.setText(f"已优化 {len(self._ip_map)} 个域名")
        self._refresh_style()
        # 启动脉冲动画
        self._animate_button_pulse()

    def _update_ui_inactive(self):
        """更新为未加速状态 UI"""
        self.status_label.setText("● 未加速")
        self.status_label.setProperty("active", "false")
        self.main_button.setText("🚀 开始加速")
        self.main_button.setProperty("active", "false")
        self._refresh_style()

    def _refresh_style(self):
        """刷新控件样式"""
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)
        self.main_button.style().unpolish(self.main_button)
        self.main_button.style().polish(self.main_button)

    def _show_detail(self, ip_map: dict):
        """显示加速详情（带动画）"""
        # 清除旧内容
        while self.detail_layout.count():
            child = self.detail_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        for domain, ip in sorted(ip_map.items()):
            row = QHBoxLayout()
            domain_label = QLabel(f"  {domain}")
            domain_label.setObjectName("domainItem")
            ip_label = QLabel(ip)
            ip_label.setObjectName("ipItem")
            ip_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            row.addWidget(domain_label, 3)
            row.addWidget(ip_label, 2)
            self.detail_layout.addLayout(row)

        self.detail_group.show()

        # 详情面板滑入动画
        if not self.detail_group._shown_animated if hasattr(self.detail_group, '_shown_animated') else True:
            self._detail_slide_anim = QPropertyAnimation(self.detail_group, b"maximumHeight")
            self._detail_slide_anim.setDuration(300)
            self._detail_slide_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._detail_slide_anim.setStartValue(0)
            self._detail_slide_anim.setEndValue(500)
            self._detail_slide_anim.start()
            self.detail_group._shown_animated = True

    # ── 弹窗 ──────────────────────────────────────────────────────

    def _show_backups(self):
        """显示备份管理对话框"""
        backups = self.core.list_backups()
        dialog = QDialog(self)
        dialog.setWindowTitle("📂 备份管理")
        dialog.setMinimumSize(380, 300)

        layout = QVBoxLayout(dialog)

        if not backups:
            label = QLabel("暂无备份文件")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(label)
        else:
            label = QLabel("选择备份文件进行还原：")
            layout.addWidget(label)

            list_widget = QListWidget()
            for bp in backups:
                item = QListWidgetItem(f"📄 {bp.name}")
                item.setData(Qt.ItemDataRole.UserRole, str(bp))
                list_widget.addItem(item)
            layout.addWidget(list_widget)

            btn_layout = QHBoxLayout()

            restore_btn = QPushButton("还原选中备份")
            restore_btn.clicked.connect(lambda: self._restore_backup(list_widget, dialog))
            btn_layout.addWidget(restore_btn)

            close_btn = QPushButton("关闭")
            close_btn.clicked.connect(dialog.close)
            btn_layout.addWidget(close_btn)

            layout.addLayout(btn_layout)

        dialog.exec()

    def _restore_backup(self, list_widget, dialog):
        """还原选中的备份"""
        current = list_widget.currentItem()
        if not current:
            QMessageBox.warning(self, "提示", "请先选择一个备份文件")
            return

        from pathlib import Path
        backup_path = Path(current.data(Qt.ItemDataRole.UserRole))

        reply = QMessageBox.question(
            self, "确认还原",
            f"确定要从 {backup_path.name} 还原 hosts 文件吗？\n当前加速将被停止。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            result = self.core.restore_backup(backup_path)
            if result.success:
                self._is_active = False
                self._ip_map = {}
                self._update_ui_inactive()
                self._update_tray_state()
                self.detail_group.hide()
                self.message_label.setText(f"✅ {result.message}")
                dialog.close()
            else:
                QMessageBox.critical(self, "错误", result.message)

    def _show_about(self):
        """关于对话框"""
        QMessageBox.about(
            self, "关于 GitFast",
            "<h3>GitFast - GitHub 加速器</h3>"
            "<p>版本 1.1.0</p>"
            "<p>通过智能修改 hosts 文件，实现 GitHub 极速访问。</p>"
            "<p><b>功能特点：</b></p>"
            "<ul>"
            "<li>一键加速 / 停止</li>"
            "<li>自动测速选择最优节点</li>"
            "<li>安全备份与还原</li>"
            "<li>系统托盘最小化</li>"
            "<li>深色/浅色主题切换</li>"
            "<li>开机自启动</li>"
            "<li>平滑动画效果</li>"
            "<li>退出自动清理</li>"
            "</ul>"
            "<p><b>注意：</b>需要管理员权限运行</p>"
        )

    # ── 窗口事件 ──────────────────────────────────────────────────

    def closeEvent(self, event):
        """关闭窗口时的行为：最小化到托盘或退出"""
        if self._is_active:
            reply = QMessageBox.question(
                self, "退出确认",
                "加速仍在运行中，退出时是否停止加速并恢复 hosts？",
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No |
                QMessageBox.StandardButton.Cancel
            )

            if reply == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return
            elif reply == QMessageBox.StandardButton.Yes:
                self._stop_auto_update_timer()
                self.core.stop_acceleration()

        self._tray_icon.hide()
        event.accept()

    def _quit_app(self):
        """从托盘退出"""
        if self._is_active:
            reply = QMessageBox.question(
                self, "退出确认",
                "加速仍在运行中，退出时将停止加速并恢复 hosts。",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._stop_auto_update_timer()
                self.core.stop_acceleration()
            else:
                return

        self._tray_icon.hide()
        QApplication.instance().quit()


def run_gui():
    """启动 GUI"""
    app = QApplication(sys.argv)
    app.setApplicationName("GitFast")
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)  # 托盘模式：关闭窗口不退出

    # 加载主题设置
    settings = _load_settings()
    theme = settings.get("theme", "dark")

    # 暗色调色板（默认）
    palette = QPalette()
    if theme == "dark":
        palette.setColor(QPalette.ColorRole.Window, QColor("#1a1a2e"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#e0e0e0"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#1a1a2e"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#2a2a4a"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#e0e0e0"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#2a2a4a"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#e0e0e0"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#6366f1"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    else:
        palette.setColor(QPalette.ColorRole.Window, QColor("#f5f5f5"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#333333"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#eeeeee"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#333333"))
        palette.setColor(QPalette.ColorRole.Button, QColor("#e0e0e0"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#333333"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#5c6bc0"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    app.setPalette(palette)

    window = GitFastWindow()
    window.show()
    sys.exit(app.exec())
