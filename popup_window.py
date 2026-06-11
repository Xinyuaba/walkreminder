"""弹窗提醒窗口 — 右下角弹出，含贪睡/确认按钮，3分钟无操作默认进入休息"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QApplication,
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont

from audio import play_sound
from utils import sounds_dir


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
        self._timeout_seconds = 180  # 3分钟
        self._timeout_timer = QTimer(self)
        self._timeout_timer.setSingleShot(True)
        self._timeout_timer.timeout.connect(self._on_timeout)
        self._countdown_timer = QTimer(self)
        self._countdown_timer.setInterval(1000)
        self._countdown_timer.timeout.connect(self._update_countdown)

        self._setup_ui()
        self._position_bottom_right()

    def _setup_ui(self):
        self.setWindowTitle("走走提醒")
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool
        )
        self.setFixedSize(380, 200)
        self.setStyleSheet("""
            QWidget {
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
        self._countdown_timer.stop()
        self.snooze_clicked.emit()
        self.close()

    def _on_rest(self):
        self._timeout_timer.stop()
        self._countdown_timer.stop()
        self.rest_clicked.emit()
        self.close()

    def _on_timeout(self):
        """3分钟无操作 → 默认进入休息"""
        self._countdown_timer.stop()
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

        # 显示超时提示并启动倒计时
        self._timeout_seconds = 180
        self._update_countdown()
        self._countdown_timer.start()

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
        self._countdown_timer.stop()
        super().closeEvent(event)
