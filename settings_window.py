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

        row_layout = QHBoxLayout()
        self._start_time = QTimeEdit()
        self._start_time.setDisplayFormat("HH:mm")
        self._end_time = QTimeEdit()
        self._end_time.setDisplayFormat("HH:mm")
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
