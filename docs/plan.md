# 走走提醒 (Walk Reminder) 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个 Windows 桌面定时提醒工具，系统托盘常驻，每小时弹窗+音效+企微推送提醒用户起来走动。

**Architecture:** Python + PySide6 桌面应用，核心调度器通过 QTimer 驱动状态机（工作中→提醒中→休息中→工作中），三个通知渠道（系统通知、弹窗、企微Webhook）通过统一接口接入。

**Tech Stack:** Python 3.12, PySide6, requests

---

### Task 1: 安装依赖

**Files:** None (pip install only)

- [ ] **Step 1: 安装 PySide6 和 requests**

```bash
pip install pyside6 requests
```

Verify:
```bash
python -c "from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu; from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput; print('PySide6 OK')"
python -c "import requests; print('requests OK')"
```

---

### Task 2: 配置管理模块

**Files:**
- Create: `e:\cdemo\time\config.py`
- Create: `e:\cdemo\time\config.json`

- [ ] **Step 1: 编写 config.py**

```python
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
```

- [ ] **Step 2: 编写默认 config.json**

```json
{
  "interval_minutes": 60,
  "work_hours_enabled": false,
  "work_hours_start": "09:00",
  "work_hours_end": "18:00",
  "rest_duration_minutes": 5,
  "snooze_minutes": 5,
  "channels": {
    "toast": true,
    "popup": true,
    "wecom": false
  },
  "wecom_webhook_url": "",
  "sound_file": "sound2_ding_dong.wav",
  "autostart": true
}
```

- [ ] **Step 3: 验证**

```bash
python -c "from config import load_config, save_config; c=load_config(); print(c['interval_minutes']); assert c['interval_minutes']==60; print('OK')"
```

---

### Task 3: 工具函数模块

**Files:**
- Create: `e:\cdemo\time\utils.py`

- [ ] **Step 1: 编写 utils.py**

```python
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
            main_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
            target = f'"{sys.executable}" "{main_py}"'
        winreg.SetValueEx(key, "WalkReminder", 0, winreg.REG_SZ, target)
    else:
        try:
            winreg.DeleteValue(key, "WalkReminder")
        except FileNotFoundError:
            pass
    winreg.CloseKey(key)
```

- [ ] **Step 2: 验证**

```bash
python -c "from utils import resource_path, sounds_dir; print(sounds_dir()); import os; assert os.path.isdir(sounds_dir()); print('OK')"
```

---

### Task 4: 音频播放模块

**Files:**
- Create: `e:\cdemo\time\audio.py`

- [ ] **Step 1: 编写 audio.py**

```python
"""音频播放模块 — 使用 QMediaPlayer 播放 WAV/MP3"""
import os
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtCore import QUrl


def play_sound(sound_file_path):
    """播放指定音效文件，失败则静默"""
    if not os.path.exists(sound_file_path):
        return None

    try:
        player = QMediaPlayer()
        audio = QAudioOutput()
        player.setAudioOutput(audio)
        player.setSource(QUrl.fromLocalFile(sound_file_path))
        player.play()
        return player
    except Exception:
        return None
```

- [ ] **Step 2: 试播验证**

```bash
python -c "
import sys
from PySide6.QtWidgets import QApplication
from audio import play_sound
from utils import sounds_dir
import os

app = QApplication(sys.argv)
path = os.path.join(sounds_dir(), 'sound2_ding_dong.wav')
p = play_sound(path)
print('Playing... path:', path)
app.exec()
"
```
确认听到叮咚声。

---

### Task 5: 通知渠道模块

**Files:**
- Create: `e:\cdemo\time\notification.py`

- [ ] **Step 1: 编写 notification.py**

```python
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
```

> 注：`PopupChannel` 是弹窗提醒，它与弹窗窗口 (QWidget) 紧密绑定，放在 `popup_window.py` 中实现，此处不重复。

- [ ] **Step 2: 验证导入**

```bash
python -c "from notification import ToastChannel, WeComChannel; print('Import OK')"
```

---

### Task 6: 弹窗提醒窗口

**Files:**
- Create: `e:\cdemo\time\popup_window.py`

- [ ] **Step 1: 编写 popup_window.py**

```python
"""弹窗提醒窗口 — 右下角弹出，含贪睡/确认按钮，3分钟无操作默认进入休息"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QApplication,
)
from PySide6.QtCore import Qt, QTimer, Signal, QPoint
from PySide6.QtGui import QFont

from audio import play_sound
from utils import sounds_dir, resource_path


class PopupWindow(QWidget):
    """提醒弹窗"""

    snooze_clicked = Signal()       # 贪睡
    rest_clicked = Signal()         # 确认休息
    timeout_rest = Signal()         # 3分钟无操作自动休息

    def __init__(self, interval_minutes=60, snooze_minutes=5, sound_file="sound2_ding_dong.wav"):
        super().__init__()
        self._interval = interval_minutes
        self._snooze = snooze_minutes
        self._sound_file = sound_file
        self._timeout_timer = QTimer(self)
        self._timeout_timer.setSingleShot(True)
        self._timeout_timer.timeout.connect(self._on_timeout)

        self._setup_ui()
        self._position_bottom_right()

    def _setup_ui(self):
        self.setWindowTitle("走走提醒")
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool
        )
        self.setFixedSize(380, 200)
        self.setStyleSheet("""
            PopupWindow {
                background: #ffffff;
                border: 2px solid #4CAF50;
                border-radius: 12px;
            }
            QLabel#title {
                font-size: 20px;
                font-weight: bold;
                color: #333;
            }
            QLabel#subtitle {
                font-size: 14px;
                color: #666;
            }
            QLabel#next_label {
                font-size: 12px;
                color: #999;
            }
            QPushButton#snooze_btn {
                background: #f0f0f0;
                border: 1px solid #ccc;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 14px;
            }
            QPushButton#snooze_btn:hover {
                background: #e0e0e0;
            }
            QPushButton#rest_btn {
                background: #4CAF50;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-size: 14px;
            }
            QPushButton#rest_btn:hover {
                background: #45a049;
            }
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(12)

        title = QLabel("🚶 该起来走走了！")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        self._subtitle = QLabel(f"你已经连续坐了 {self._interval} 分钟")
        self._subtitle.setObjectName("subtitle")
        self._subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._subtitle)

        layout.addSpacing(8)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(16)

        self._snooze_btn = QPushButton(f"😴 {self._snooze}分钟后")
        self._snooze_btn.setObjectName("snooze_btn")
        self._snooze_btn.clicked.connect(self._on_snooze)
        btn_layout.addWidget(self._snooze_btn)

        self._rest_btn = QPushButton("✅ 我这就去")
        self._rest_btn.setObjectName("rest_btn")
        self._rest_btn.clicked.connect(self._on_rest)
        btn_layout.addWidget(self._rest_btn)

        layout.addLayout(btn_layout)

        self._next_label = QLabel("")
        self._next_label.setObjectName("next_label")
        self._next_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._next_label)

        self.setLayout(layout)

    def _position_bottom_right(self):
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move(geo.right() - self.width() - 20, geo.bottom() - self.height() - 20)

    def _on_snooze(self):
        self._timeout_timer.stop()
        self.snooze_clicked.emit()
        self.close()

    def _on_rest(self):
        self._timeout_timer.stop()
        self.rest_clicked.emit()
        self.close()

    def _on_timeout(self):
        """3分钟无操作 → 默认进入休息"""
        self.timeout_rest.emit()
        self.close()

    def show_popup(self, interval_minutes=None, snooze_minutes=None):
        """显示弹窗并播放音效"""
        if interval_minutes is not None:
            self._interval = interval_minutes
            self._subtitle.setText(f"你已经连续坐了 {self._interval} 分钟")
        if snooze_minutes is not None:
            self._snooze = snooze_minutes
            self._snooze_btn.setText(f"😴 {self._snooze}分钟后")

        self._position_bottom_right()

        # 播放音效
        sound_path = None
        user_dir = None
        try:
            from config import get_user_sounds_dir
            user_dir = get_user_sounds_dir()
        except Exception:
            pass

        for candidate in [
            os.path.join(user_dir, self._sound_file) if user_dir else None,
            os.path.join(sounds_dir(), self._sound_file),
        ]:
            if candidate and os.path.exists(candidate):
                sound_path = candidate
                break

        if sound_path:
            play_sound(sound_path)

        self.show()
        self.raise_()
        # 启动3分钟超时计时器
        self._timeout_timer.start(3 * 60 * 1000)

    def closeEvent(self, event):
        self._timeout_timer.stop()
        super().closeEvent(event)
```

- [ ] **Step 2: 快速显示测试**

```bash
python -c "
import sys
from PySide6.QtWidgets import QApplication
from popup_window import PopupWindow
app = QApplication(sys.argv)
w = PopupWindow(interval_minutes=60, snooze_minutes=5)
w.show_popup()
app.exec()
"
```
确认弹窗出现在右下角、叮咚声响起、按钮可点击关闭。

---

### Task 7: 设置窗口

**Files:**
- Create: `e:\cdemo\time\settings_window.py`

- [ ] **Step 1: 编写 settings_window.py**

```python
"""设置窗口"""
import os
import shutil

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QSpinBox, QCheckBox, QTimeEdit, QComboBox, QLineEdit,
    QPushButton, QLabel, QFileDialog, QGroupBox,
)
from PySide6.QtCore import QTime, Qt

from config import load_config, save_config, get_user_sounds_dir
from utils import sounds_dir


class SettingsWindow(QDialog):
    """设置对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚙ 设置")
        self.setFixedSize(420, 540)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self._cfg = load_config()
        self._setup_ui()
        self._load_values()

    def _setup_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(20, 16, 20, 16)

        # ── 提醒设置 ──
        g1 = QGroupBox("提醒设置")
        f1 = QFormLayout()

        self._interval_spin = QSpinBox()
        self._interval_spin.setRange(10, 240)
        self._interval_spin.setSuffix(" 分钟")
        f1.addRow("提醒间隔:", self._interval_spin)

        self._work_hours_check = QCheckBox("仅在指定时段提醒")
        f1.addRow("", self._work_hours_check)

        f1_start = QHBoxLayout()
        self._start_time = QTimeEdit()
        self._start_time.setDisplayFormat("HH:mm")
        f1_start.addWidget(QLabel("从"))
        f1_start.addWidget(self._start_time)
        f1_start.addWidget(QLabel("至"))
        f1_end = QHBoxLayout()
        self._end_time = QTimeEdit()
        self._end_time.setDisplayFormat("HH:mm")
        f1_end.addWidget(self._end_time)
        row_layout = QHBoxLayout()
        row_layout.addWidget(QLabel("从"))
        row_layout.addWidget(self._start_time)
        row_layout.addWidget(QLabel("至"))
        row_layout.addWidget(self._end_time)
        row_layout.addStretch()
        f1.addRow("", row_layout)

        self._rest_spin = QSpinBox()
        self._rest_spin.setRange(1, 60)
        self._rest_spin.setSuffix(" 分钟")
        f1.addRow("休息时长:", self._rest_spin)

        self._snooze_spin = QSpinBox()
        self._snooze_spin.setRange(1, 30)
        self._snooze_spin.setSuffix(" 分钟")
        f1.addRow("贪睡时长:", self._snooze_spin)

        g1.setLayout(f1)
        layout.addWidget(g1)

        # ── 通知渠道 ──
        g2 = QGroupBox("通知渠道")
        f2 = QFormLayout()

        self._toast_check = QCheckBox("系统通知")
        self._toast_check.setChecked(True)
        f2.addRow("", self._toast_check)

        self._popup_check = QCheckBox("弹窗提醒")
        self._popup_check.setChecked(True)
        f2.addRow("", self._popup_check)

        self._wecom_check = QCheckBox("企业微信推送")
        f2.addRow("", self._wecom_check)

        self._wecom_url = QLineEdit()
        self._wecom_url.setPlaceholderText("输入 Webhook URL...")
        f2.addRow("Webhook:", self._wecom_url)

        g2.setLayout(f2)
        layout.addWidget(g2)

        # ── 提示音 ──
        g3 = QGroupBox("提示音")
        f3 = QFormLayout()

        self._sound_combo = QComboBox()
        self._refresh_sound_list()
        f3.addRow("提示音选择:", self._sound_combo)

        self._preview_btn = QPushButton("🔈 试听")
        self._preview_btn.clicked.connect(self._preview_sound)
        sound_row = QHBoxLayout()
        sound_row.addWidget(self._sound_combo, 1)
        sound_row.addWidget(self._preview_btn)
        f3.addRow("", sound_row)

        browse_btn = QPushButton("🔍 浏览并添加自定义音效...")
        browse_btn.clicked.connect(self._browse_sound)
        f3.addRow("", browse_btn)
        self._sound_hint = QLabel("支持 .wav / .mp3 格式")
        self._sound_hint.setStyleSheet("color: #999; font-size: 11px;")
        f3.addRow("", self._sound_hint)

        g3.setLayout(f3)
        layout.addWidget(g3)

        # ── 其他 ──
        g4 = QGroupBox("其他")
        f4 = QFormLayout()
        self._autostart_check = QCheckBox("开机自动启动")
        f4.addRow("", self._autostart_check)
        g4.setLayout(f4)
        layout.addWidget(g4)

        # ── 按钮 ──
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        save_btn = QPushButton("保存")
        save_btn.setStyleSheet("background: #4CAF50; color: white; padding: 6px 24px; border-radius: 4px;")
        save_btn.clicked.connect(self._save)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def _refresh_sound_list(self):
        self._sound_combo.clear()
        # 内置音效
        builtin = sounds_dir()
        if os.path.isdir(builtin):
            for f in sorted(os.listdir(builtin)):
                if f.endswith(('.wav', '.mp3')):
                    self._sound_combo.addItem(f"🎵 {f} (内置)", f)

        # 用户自定义
        user_dir = get_user_sounds_dir()
        if os.path.isdir(user_dir):
            for f in sorted(os.listdir(user_dir)):
                if f.endswith(('.wav', '.mp3')):
                    self._sound_combo.addItem(f"📁 {f} (自定义)", f)

    def _load_values(self):
        c = self._cfg
        self._interval_spin.setValue(c.get("interval_minutes", 60))
        self._work_hours_check.setChecked(c.get("work_hours_enabled", False))
        t_start = QTime.fromString(c.get("work_hours_start", "09:00"), "HH:mm")
        self._start_time.setTime(t_start if t_start.isValid() else QTime(9, 0))
        t_end = QTime.fromString(c.get("work_hours_end", "18:00"), "HH:mm")
        self._end_time.setTime(t_end if t_end.isValid() else QTime(18, 0))
        self._rest_spin.setValue(c.get("rest_duration_minutes", 5))
        self._snooze_spin.setValue(c.get("snooze_minutes", 5))
        self._toast_check.setChecked(c.get("channels", {}).get("toast", True))
        self._popup_check.setChecked(c.get("channels", {}).get("popup", True))
        self._wecom_check.setChecked(c.get("channels", {}).get("wecom", False))
        self._wecom_url.setText(c.get("wecom_webhook_url", ""))
        self._autostart_check.setChecked(c.get("autostart", True))

        sound_file = c.get("sound_file", "sound2_ding_dong.wav")
        for i in range(self._sound_combo.count()):
            if self._sound_combo.itemData(i) == sound_file:
                self._sound_combo.setCurrentIndex(i)
                break

    def _save(self):
        c = {
            "interval_minutes": self._interval_spin.value(),
            "work_hours_enabled": self._work_hours_check.isChecked(),
            "work_hours_start": self._start_time.time().toString("HH:mm"),
            "work_hours_end": self._end_time.time().toString("HH:mm"),
            "rest_duration_minutes": self._rest_spin.value(),
            "snooze_minutes": self._snooze_spin.value(),
            "channels": {
                "toast": self._toast_check.isChecked(),
                "popup": self._popup_check.isChecked(),
                "wecom": self._wecom_check.isChecked(),
            },
            "wecom_webhook_url": self._wecom_url.text(),
            "sound_file": self._sound_combo.currentData() or "sound2_ding_dong.wav",
            "autostart": self._autostart_check.isChecked(),
        }
        save_config(c)
        self._cfg = c

        from utils import set_autostart
        set_autostart(c["autostart"])

        self.accept()

    def _browse_sound(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择音效文件", "",
            "音频文件 (*.wav *.mp3);;所有文件 (*.*)"
        )
        if file_path:
            dest_dir = get_user_sounds_dir()
            fname = os.path.basename(file_path)
            dest = os.path.join(dest_dir, fname)
            # 如果同名已存在，加数字后缀
            base, ext = os.path.splitext(fname)
            counter = 1
            while os.path.exists(dest):
                dest = os.path.join(dest_dir, f"{base}_{counter}{ext}")
                counter += 1
            shutil.copy2(file_path, dest)
            self._refresh_sound_list()
            # 选中刚添加的
            for i in range(self._sound_combo.count()):
                if self._sound_combo.itemData(i) == os.path.basename(dest):
                    self._sound_combo.setCurrentIndex(i)
                    break

    def _preview_sound(self):
        sound_file = self._sound_combo.currentData()
        if not sound_file:
            return
        # 先在内置目录找，再在用户目录找
        for d in [sounds_dir(), get_user_sounds_dir()]:
            path = os.path.join(d, sound_file)
            if os.path.exists(path):
                from audio import play_sound
                play_sound(path)
                break
```

- [ ] **Step 2: 验证设置窗口**

```bash
python -c "
import sys
from PySide6.QtWidgets import QApplication
from settings_window import SettingsWindow
app = QApplication(sys.argv)
w = SettingsWindow()
w.show()
app.exec()
"
```
确认所有控件正常显示、保存/取消可用。

---

### Task 8: 核心调度引擎

**Files:**
- Create: `e:\cdemo\time\scheduler.py`

- [ ] **Step 1: 编写 scheduler.py**

```python
"""核心调度引擎 — QTimer驱动状态机: 工作中→提醒中→休息中→工作中"""
from datetime import datetime, timedelta
from PySide6.QtCore import QObject, QTimer, Signal


class SchedulerState:
    WORKING = "working"
    REMINDING = "reminding"
    RESTING = "resting"
    PAUSED = "paused"


class Scheduler(QObject):
    """定时提醒调度器"""

    # 信号: 触发提醒
    remind_triggered = Signal(int)            # 当前连续工作分钟数
    # 信号: 休息结束
    rest_finished = Signal()
    # 信号: 状态变化 (新状态, 描述文本, 剩余秒数)
    status_changed = Signal(str, str, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._state = SchedulerState.WORKING
        self._elapsed_seconds = 0
        self._rest_remaining = 0

        # 配置参数 (从外部设置)
        self.interval_minutes = 60
        self.rest_minutes = 5
        self.snooze_minutes = 5
        self.work_hours_enabled = False
        self.work_start = "09:00"
        self.work_end = "18:00"

        self._timer = QTimer(self)
        self._timer.setInterval(1000)  # 1秒
        self._timer.timeout.connect(self._tick)

    # ── 公开 API ──

    def start(self):
        self._timer.start()
        self._emit_status()

    def stop(self):
        self._timer.stop()

    def pause(self):
        if self._state != SchedulerState.PAUSED:
            self._state = SchedulerState.PAUSED
            self._emit_status()

    def resume(self):
        if self._state == SchedulerState.PAUSED:
            self._state = SchedulerState.WORKING
            self._elapsed_seconds = 0
            self._emit_status()

    def is_paused(self):
        return self._state == SchedulerState.PAUSED

    def trigger_now(self):
        """手动触发一次提醒"""
        self._state = SchedulerState.REMINDING
        self.remind_triggered.emit(self.interval_minutes)

    def snooze(self):
        """贪睡: 回到工作状态但缩短触发时间"""
        self._state = SchedulerState.WORKING
        self._elapsed_seconds = max(0, self.interval_minutes * 60 - self.snooze_minutes * 60)
        self._emit_status()

    def confirm_rest(self):
        """用户确认休息"""
        self._state = SchedulerState.RESTING
        self._rest_remaining = self.rest_minutes * 60
        self._elapsed_seconds = 0
        self._emit_status()

    def reload_config(self):
        """重新加载配置后调用，重置计时"""
        self._elapsed_seconds = 0
        if self._state == SchedulerState.PAUSED:
            return
        self._state = SchedulerState.WORKING
        self._emit_status()

    # ── 内部逻辑 ──

    def _tick(self):
        if self._state == SchedulerState.PAUSED:
            return

        if self._state == SchedulerState.WORKING:
            if not self._is_in_work_hours():
                self._elapsed_seconds = 0
                self._emit_status()
                return

            self._elapsed_seconds += 1
            if self._elapsed_seconds >= self.interval_minutes * 60:
                self._state = SchedulerState.REMINDING
                self.remind_triggered.emit(self.interval_minutes)
            self._emit_status()

        elif self._state == SchedulerState.RESTING:
            self._rest_remaining -= 1
            if self._rest_remaining <= 0:
                self._state = SchedulerState.WORKING
                self._elapsed_seconds = 0
                self.rest_finished.emit()
            self._emit_status()

        # REMINDING 状态由外部控制(popup交互)，调度器不主动退出

    def _is_in_work_hours(self):
        if not self.work_hours_enabled:
            return True
        try:
            now = datetime.now().time()
            start = datetime.strptime(self.work_start, "%H:%M").time()
            end = datetime.strptime(self.work_end, "%H:%M").time()
            return start <= now <= end
        except ValueError:
            return True

    def _emit_status(self):
        if self._state == SchedulerState.WORKING:
            remaining = self.interval_minutes * 60 - self._elapsed_seconds
            desc = "运行中"
        elif self._state == SchedulerState.REMINDING:
            remaining = 0
            desc = "提醒中"
        elif self._state == SchedulerState.RESTING:
            remaining = self._rest_remaining
            desc = "休息中"
        elif self._state == SchedulerState.PAUSED:
            remaining = -1
            desc = "已暂停"
        else:
            remaining = 0
            desc = "未知"
        self.status_changed.emit(self._state, desc, remaining)
```

- [ ] **Step 2: 验证调度器逻辑**

```bash
python -c "
from scheduler import Scheduler, SchedulerState
s = Scheduler()
s.interval_minutes = 0.05  # 3秒方便测试
def on_remind(m):
    print(f'⏰ 提醒触发! 已坐{m}分钟')
def on_status(state, desc, rem):
    print(f'  状态: {state} | {desc} | 剩余{rem}s')
def on_rest_finish():
    print('✅ 休息结束')

s.remind_triggered.connect(on_remind)
s.status_changed.connect(on_status)
s.rest_finished.connect(on_rest_finish)
s.start()
import time; time.sleep(4)
s.confirm_rest()
s.rest_minutes = 0.03  # 2秒
time.sleep(3)
print('Done')
"
```
预期输出：3秒后提醒触发 → 确认休息 → 2秒后休息结束。

---

### Task 9: 系统托盘

**Files:**
- Create: `e:\cdemo\time\tray.py`

- [ ] **Step 1: 编写 tray.py**

```python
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

        self._title_action = QAction("🚶 走走提醒")
        self._title_action.setEnabled(False)
        self._menu.addAction(self._title_action)
        self._menu.addSeparator()

        self._status_action = QAction("运行中")
        self._status_action.setEnabled(False)
        self._menu.addAction(self._status_action)

        self._countdown_action = QAction("下次提醒: --")
        self._countdown_action.setEnabled(False)
        self._menu.addAction(self._countdown_action)
        self._menu.addSeparator()

        self._pause_action = QAction("⏸ 暂停")
        self._pause_action.triggered.connect(self._toggle_pause)
        self._menu.addAction(self._pause_action)

        trigger_now_action = QAction("⏰ 立即休息")
        trigger_now_action.triggered.connect(self._scheduler.trigger_now)
        self._menu.addAction(trigger_now_action)
        self._menu.addSeparator()

        settings_action = QAction("⚙ 设置...")
        settings_action.triggered.connect(self._on_settings)
        self._menu.addAction(settings_action)
        self._menu.addSeparator()

        quit_action = QAction("❌ 退出")
        quit_action.triggered.connect(self._on_quit)
        self._menu.addAction(quit_action)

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
```

- [ ] **Step 2: 验证托盘**

```bash
python -c "
import sys
from PySide6.QtWidgets import QApplication
from scheduler import Scheduler
from tray import TrayManager
app = QApplication(sys.argv)
s = Scheduler()
t = TrayManager(s, lambda: print('设置'), lambda: app.quit())
t.show()
s.start()
print('托盘已显示，右键测试菜单')
app.exec()
"
```
确认托盘图标可见、右键菜单正常。

---

### Task 10: 主入口

**Files:**
- Create: `e:\cdemo\time\main.py`

- [ ] **Step 1: 编写 main.py**

```python
"""走走提醒 — 主入口"""
import sys
import os

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from config import load_config, save_config
from scheduler import Scheduler
from tray import TrayManager
from popup_window import PopupWindow
from notification import ToastChannel, WeComChannel
from utils import set_autostart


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
    # 防止多实例
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    a = App()
    a.run()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 运行完整应用**

```bash
cd e:/cdemo/time && python main.py
```
确认托盘出现、等待计时(可临时改 config.json 的 interval_minutes 为 1 进行快速测试)、弹窗+音效正常。

---

### Task 11: 整理 sounds 目录 & 最终验证

**Files:**
- Move: 5个 WAV 文件到 `e:\cdemo\time\sounds\`

- [ ] **Step 1: 整理音效文件**

```bash
mkdir -p e:/cdemo/time/sounds
mv e:/cdemo/time/sound*.wav e:/cdemo/time/sounds/
```

- [ ] **Step 2: 清理生成脚本**

```bash
mv e:/cdemo/time/generate_sounds.py e:/cdemo/time/sounds/ 2>/dev/null || true
```

- [ ] **Step 3: 完整启动验证**

```bash
cd e:/cdemo/time && python main.py
```

全面检查:
- [ ] 托盘图标出现 (绿色圆底+🚶)
- [ ] 右键菜单：状态、倒计时、暂停/继续、立即休息、设置、退出
- [ ] 左键单击 → 打开设置窗口
- [ ] 设置窗口：所有控件正确，修改→保存→重新打开确认持久化
- [ ] 提醒触发：弹窗+叮咚音效+系统通知
- [ ] 贪睡按钮：弹窗关闭，延迟后重弹
- [ ] "我这就去"：进入休息状态，结束后"欢迎回来"
- [ ] 暂停/继续：计时停止/恢复
- [ ] 退出：完全退出

---

### Task 12: 最终文件结构

```
time/
├── main.py               # 入口
├── scheduler.py           # 核心调度
├── tray.py                # 系统托盘
├── settings_window.py     # 设置窗口
├── popup_window.py        # 弹窗提醒
├── notification.py        # 通知渠道
├── config.py              # 配置读写
├── config.json            # 默认配置
├── audio.py               # 音频播放
├── utils.py               # 工具函数
├── docs/
│   └── design.md          # 设计文档
└── sounds/
    ├── sound1_gentle_chime.wav
    ├── sound2_ding_dong.wav
    ├── sound3_ascending_chime.wav
    ├── sound4_soft_bell.wav
    ├── sound5_crisp_ping.wav
    └── generate_sounds.py
```
