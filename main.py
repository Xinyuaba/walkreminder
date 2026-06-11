"""走走提醒 — 主入口"""
import sys
import os

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from config import load_config, save_config, _config_dir
from scheduler import Scheduler
from tray import TrayManager
from popup_window import PopupWindow
from notification import ToastChannel, WeComChannel
from utils import set_autostart

SINGLE_INSTANCE_KEY = "WalkReminderSingleInstance"


class App:
    """应用主控，连接调度器、托盘、弹窗、通知渠道"""

    def __init__(self):
        self._cfg = load_config()
        self._scheduler = Scheduler()
        self._popup = None
        self._wecom = WeComChannel()

        self._tray = TrayManager(
            self._scheduler,
            on_settings=self._open_settings,
            on_quit=self._quit,
        )
        self._toast = ToastChannel(self._tray.tray_icon())

        # 连接调度器信号
        self._scheduler.remind_triggered.connect(self._on_remind)
        self._scheduler.rest_finished.connect(self._on_rest_finished)

        # 应用配置
        self._apply_config()
        set_autostart(self._cfg.get("autostart", True))

    def _apply_config(self):
        c = self._cfg
        self._scheduler.interval_minutes = c.get("interval_minutes", 60)
        self._scheduler.rest_minutes = c.get("rest_duration_minutes", 5)
        self._scheduler.snooze_minutes = c.get("snooze_minutes", 5)
        self._scheduler.work_hours_enabled = c.get("work_hours_enabled", False)
        self._scheduler.work_start = c.get("work_hours_start", "09:00")
        self._scheduler.work_end = c.get("work_hours_end", "18:00")
        self._wecom.set_url(c.get("wecom_webhook_url", ""))

    def _on_remind(self, interval_minutes):
        c = self._cfg

        if c.get("channels", {}).get("toast", True):
            self._toast.send(f"你已经连续坐了 {interval_minutes} 分钟，起来走走吧！")

        if c.get("channels", {}).get("wecom", False):
            self._wecom.send(f"该起来走走了！已经连续坐了 {interval_minutes} 分钟。")

        if c.get("channels", {}).get("popup", True):
            self._show_popup(interval_minutes)

    def _show_popup(self, interval_minutes):
        if self._popup is not None:
            self._popup.close()
            self._popup = None

        self._popup = PopupWindow(
            interval_minutes=interval_minutes,
            snooze_minutes=self._cfg.get("snooze_minutes", 5),
            sound_file=self._cfg.get("sound_file", "sound2_ding_dong.wav"),
        )
        self._popup.snooze_clicked.connect(self._on_snooze)
        self._popup.rest_clicked.connect(self._on_confirm_rest)
        self._popup.timeout_rest.connect(self._on_confirm_rest)
        self._popup.show_popup(interval_minutes, self._cfg.get("snooze_minutes", 5))

    def _on_snooze(self):
        self._scheduler.snooze()

    def _on_confirm_rest(self):
        self._scheduler.confirm_rest()

    def _on_rest_finished(self):
        self._tray.show_message("走走提醒", "欢迎回来，继续加油！💪")

    def _open_settings(self):
        from settings_window import SettingsWindow
        dlg = SettingsWindow()
        if dlg.exec():
            # 用户点了保存
            self._cfg = load_config()
            self._apply_config()
            self._scheduler.reload_config()

    def _quit(self):
        self._scheduler.stop()
        self._tray.hide()
        QApplication.quit()

    def run(self):
        self._tray.show()
        self._scheduler.start()


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # 单实例检测 — 用 QLocalSocket 尝试连接已有实例
    socket = QLocalSocket()
    socket.connectToServer(SINGLE_INSTANCE_KEY)
    if socket.waitForConnected(500):
        socket.close()
        QMessageBox.information(None, "走走提醒", "程序已在运行中，请查看系统托盘。")
        sys.exit(0)

    # 没有已有实例，创建服务器
    server = QLocalServer()
    server.listen(SINGLE_INSTANCE_KEY)

    a = App()
    a.run()

    exit_code = app.exec()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
