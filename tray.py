"""系统托盘模块"""
from PySide6.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QAction
from PySide6.QtCore import Qt


def _create_tray_icon():
    """生成绿色圆底+🚶的托盘图标"""
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(QColor("#4CAF50"))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(2, 2, 28, 28)
    painter.setFont(QFont("Segoe UI Emoji", 16))
    painter.drawText(pixmap.rect(), Qt.AlignCenter, "🚶")
    painter.end()
    return QIcon(pixmap)


class TrayManager:
    """系统托盘管理器"""

    def __init__(self, scheduler, on_settings, on_quit):
        self._scheduler = scheduler
        self._on_settings = on_settings
        self._on_quit = on_quit

        self._tray = QSystemTrayIcon()
        self._tray.setIcon(_create_tray_icon())
        self._tray.setToolTip("走走提醒")

        self._menu = QMenu()
        self._build_menu()

        self._tray.setContextMenu(self._menu)
        self._tray.activated.connect(self._on_tray_click)

        # 连接调度器状态信号
        scheduler.status_changed.connect(self._update_status)

    def _build_menu(self):
        self._menu.clear()

        # 标题
        self._title_action = QAction("🚶 走走提醒")
        self._title_action.setEnabled(False)
        self._menu.addAction(self._title_action)
        self._menu.addSeparator()

        # 状态区（不可点击的信息展示）
        self._status_action = QAction("运行中")
        self._menu.addAction(self._status_action)

        self._countdown_action = QAction("下次提醒: --")
        self._menu.addAction(self._countdown_action)
        self._menu.addSeparator()

        # 操作区
        self._pause_action = QAction("⏸ 暂停")
        self._pause_action.triggered.connect(self._toggle_pause)
        self._menu.addAction(self._pause_action)

        self._trigger_now_action = QAction("⏰ 立即休息")
        self._trigger_now_action.triggered.connect(self._scheduler.trigger_now)
        self._menu.addAction(self._trigger_now_action)

        self._settings_action = QAction("⚙ 设置...")
        self._settings_action.triggered.connect(self._on_settings)
        self._menu.addAction(self._settings_action)

        self._menu.addSeparator()

        self._quit_action = QAction("❌ 退出程序")
        self._quit_action.triggered.connect(self._on_quit)
        self._menu.addAction(self._quit_action)

    def _on_tray_click(self, reason):
        if reason == QSystemTrayIcon.Trigger:  # 左键单击
            self._on_settings()

    def _toggle_pause(self):
        if self._scheduler.is_paused():
            self._scheduler.resume()
        else:
            self._scheduler.pause()

    def _update_status(self, state, desc, remaining_seconds):
        self._status_action.setText(desc)

        if remaining_seconds >= 0:
            mins = remaining_seconds // 60
            secs = remaining_seconds % 60
            if state == "resting":
                self._countdown_action.setText(f"休息剩余: {mins}分{secs:02d}秒")
            else:
                self._countdown_action.setText(f"下次提醒: {mins}分{secs:02d}秒")
        elif remaining_seconds == -1:
            self._countdown_action.setText("计时已暂停")

        if state == "paused":
            self._pause_action.setText("▶ 继续")
        else:
            self._pause_action.setText("⏸ 暂停")

    def show(self):
        self._tray.show()

    def hide(self):
        self._tray.hide()

    def show_message(self, title, message):
        self._tray.showMessage(title, message, QSystemTrayIcon.Information, 5000)

    def tray_icon(self):
        return self._tray
