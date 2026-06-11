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
