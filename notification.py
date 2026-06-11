"""通知渠道模块 — 统一接口 + 三个内置渠道"""
import requests
from PySide6.QtWidgets import QSystemTrayIcon


class NotificationChannel:
    """通知渠道基类"""
    def send(self, message: str) -> bool:
        raise NotImplementedError


class ToastChannel(NotificationChannel):
    """系统托盘气泡通知"""
    def __init__(self, tray_icon: QSystemTrayIcon):
        self._tray = tray_icon

    def send(self, message: str) -> bool:
        self._tray.showMessage("走走提醒", message, QSystemTrayIcon.Information, 5000)
        return True


class WeComChannel(NotificationChannel):
    """企业微信机器人 Webhook 推送"""
    def __init__(self, webhook_url: str = ""):
        self._url = webhook_url

    def set_url(self, url: str):
        self._url = url

    def send(self, message: str) -> bool:
        if not self._url:
            return False
        try:
            payload = {
                "msgtype": "text",
                "text": {"content": f"🚶 {message}"}
            }
            r = requests.post(self._url, json=payload, timeout=10)
            return r.status_code == 200
        except Exception:
            return False
