"""工具函数 — 资源路径、开机自启注册表操作"""
import os
import sys
import winreg


def resource_path(relative_path):
    """获取资源绝对路径，兼容开发环境和 PyInstaller 打包"""
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, relative_path)


def sounds_dir():
    """内置音效目录"""
    return resource_path("sounds")


def get_autostart():
    """检查是否已设置开机自启"""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0, winreg.KEY_READ)
        value, _ = winreg.QueryValueEx(key, "WalkReminder")
        winreg.CloseKey(key)
        return os.path.exists(value.strip('"'))
    except (FileNotFoundError, OSError):
        return False


def set_autostart(enabled):
    """设置或取消开机自启"""
    key = winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\Windows\CurrentVersion\Run",
        0, winreg.KEY_SET_VALUE)
    if enabled:
        if getattr(sys, 'frozen', False):
            target = f'"{sys.executable}"'
        else:
            pythonw = sys.executable.replace("python.exe", "pythonw.exe")
            main_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
            target = f'"{pythonw}" "{main_py}"'
        winreg.SetValueEx(key, "WalkReminder", 0, winreg.REG_SZ, target)
    else:
        try:
            winreg.DeleteValue(key, "WalkReminder")
        except FileNotFoundError:
            pass
    winreg.CloseKey(key)
