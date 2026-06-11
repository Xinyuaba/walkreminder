"""配置读写模块 — 管理 %APPDATA%/walk-reminder/config.json"""
import json
import os
import shutil
from datetime import time

DEFAULTS = {
    "interval_minutes": 60,
    "work_hours_enabled": False,
    "work_hours_start": "09:00",
    "work_hours_end": "18:00",
    "rest_duration_minutes": 5,
    "snooze_minutes": 5,
    "channels": {
        "toast": True,
        "popup": True,
        "wecom": False,
    },
    "wecom_webhook_url": "",
    "sound_file": "sound2_ding_dong.wav",
    "autostart": True,
}


def _config_dir():
    """返回配置目录 %APPDATA%/walk-reminder/，不存在则创建"""
    d = os.path.join(os.environ["APPDATA"], "walk-reminder")
    os.makedirs(d, exist_ok=True)
    return d


def _config_path():
    return os.path.join(_config_dir(), "config.json")


def load_config():
    """加载配置，文件不存在或损坏则返回默认值并自动重建"""
    path = _config_path()
    if not os.path.exists(path):
        save_config(DEFAULTS)
        return dict(DEFAULTS)

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        merged = dict(DEFAULTS)
        merged.update(data)
        return merged
    except (json.JSONDecodeError, IOError):
        backup = path + ".bak"
        shutil.copyfile(path, backup)
        save_config(DEFAULTS)
        return dict(DEFAULTS)


def save_config(cfg):
    """保存配置到文件"""
    path = _config_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def get_user_sounds_dir():
    """返回用户自定义音效目录 %APPDATA%/walk-reminder/user_sounds/"""
    d = os.path.join(_config_dir(), "user_sounds")
    os.makedirs(d, exist_ok=True)
    return d
