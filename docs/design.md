# 走走提醒 (Walk Reminder) — 设计文档

> 创建日期: 2026-06-11 | 状态: 已确认

---

## 1. 项目概述

一个 Windows 桌面定时提醒工具，每小时提醒用户站起来走动，支持系统托盘常驻、弹窗提醒、企业微信推送等多渠道通知，可自定义间隔、工作时间段、休息时长。

## 2. 技术选型

| 项目 | 选择 |
|------|------|
| 语言 | Python 3.12+ |
| UI框架 | PySide6 (Qt for Python) |
| 系统托盘 | QSystemTrayIcon (PySide6内置) |
| 通知 | Qt 原生通知 / Windows Toast |
| 音频播放 | QMediaPlayer (PySide6内置) |
| HTTP请求 | requests (企微Webhook) |
| 配置存储 | JSON 文件 (`%APPDATA%/walk-reminder/config.json`) |
| 打包 | PyInstaller → 单文件 .exe |
| 开机自启 | 注册表 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` |

## 3. 架构

```
┌──────────────────────────────────────────────┐
│              系统托盘 (QSystemTrayIcon)         │
│         右键菜单: 暂停/继续/立即休息/设置/退出     │
│         左键单击: 打开设置窗口                    │
└───────────────────┬──────────────────────────┘
                    │
┌───────────────────▼──────────────────────────┐
│            核心调度引擎 (Scheduler)             │
│  - QTimer 每秒 tick                          │
│  - 状态机: 工作中 → 提醒中 → 休息中 → 工作中      │
│  - 读取 config.json 决定间隔/时段/休息时长        │
│  - 到达触发点 → 调用 NotificationPipeline       │
└───────────────────┬──────────────────────────┘
                    │
       ┌────────────┼────────────┐
       ▼            ▼            ▼
  ┌─────────┐ ┌─────────┐ ┌──────────┐
  │系统通知  │ │ 弹窗提醒 │ │企微Webhook│
  │(QToast) │ │(QWidget) │ │(requests) │
  └─────────┘ └─────────┘ └──────────┘
```

**通知渠道接口** (统一接口，后续新增渠道只需实现此接口):

```python
class NotificationChannel:
    def send(self, message: str) -> bool: ...
```

三个内置实现:
- `ToastChannel` — 系统托盘气泡通知
- `PopupChannel` — 右下角弹窗（含贪睡/确认按钮 + 播放提示音）
- `WeComChannel` — 企业微信机器人 Webhook POST

**模块划分:**

```
time/
├── main.py              # 入口: 创建QApplication, 初始化托盘
├── scheduler.py         # 核心调度引擎 (QTimer, 状态机)
├── tray.py              # 系统托盘 (QSystemTrayIcon, 菜单)
├── settings_window.py   # 设置窗口 (PySide6 QDialog)
├── popup_window.py      # 弹窗提醒窗口
├── notification.py      # 通知渠道模块 (所有channel在此)
├── config.py            # 配置读写 (JSON)
├── audio.py             # 音频播放
├── utils.py             # 开机自启注册表操作等
├── config.json          # 默认配置模板
├── sounds/              # 内置提示音
│   ├── sound1_gentle_chime.wav
│   ├── sound2_ding_dong.wav
│   ├── sound3_ascending_chime.wav
│   ├── sound4_soft_bell.wav
│   └── sound5_crisp_ping.wav
└── user_sounds/         # 运行时从 %APPDATA%/walk-reminder/user_sounds/ 加载
```

## 4. 数据流

```
[系统启动/用户登录]
    │
    ▼
[main.py 启动] → [读取 %APPDATA%/walk-reminder/config.json]
    │                    │
    │                    ▼
    │              [Scheduler 初始化]
    │              - 设置间隔、时段
    │              - 启动 QTimer (1s tick)
    │                    │
    ▼                    ▼
[系统托盘出现]    [每秒检查:]
                      - 是否在休息中? → 检查休息是否结束
                      - 是否在暂停中? → 跳过
                      - 是否在非工作时间? → 跳过
                      - 累计时间 >= 间隔? → 触发提醒
                            │
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
        [ToastChannel] [PopupChannel] [WeComChannel]
        - 系统通知        - 播放音效     - POST webhook
                          - 显示弹窗
                          - 等待用户响应
                              │
                  ┌───────────┴───────────┐
                  ▼                       ▼
            [用户点"我这就去"]      [用户点"N分钟后"]       [3分钟无操作]
            → 进入休息状态          → 贪睡倒计时            → 默认进入休息状态
            → 休息时长结束后        → N分钟后重弹
              发"欢迎回来"通知
```

## 5. UI 组件详设

### 5.1 系统托盘 (tray.py)

- 图标: 程序生成绿色圆形+🚶emoji，打包时可用 .ico 替换
- 左键单击 → 打开设置窗口
- 右键菜单:

| 菜单项 | 行为 |
|--------|------|
| 🚶 走走提醒 | 标题，不可点击 |
| ───────── | 分隔线 |
| 状态显示 (运行中/已暂停) | 动态更新 |
| 下次提醒: XX分 | 动态倒计时 |
| ───────── | 分隔线 |
| ⏸ 暂停 / ▶ 继续 | 切换暂停状态 |
| ⏰ 立即休息 | 手动触发提醒 |
| ───────── | 分隔线 |
| ⚙ 设置... | 打开设置窗口 |
| ❌ 退出 | 退出程序 |

### 5.2 弹窗提醒 (popup_window.py)

- 位置: 屏幕右下角，窗口置顶但不抢焦点
- 大小: ~350x200 像素
- 内容:
  - 标题: "🚶 该起来走走了！"
  - 副文本: "你已经连续坐了 X 分钟"
  - 按钮:
    - `😴 N分钟后` — 贪睡，延迟N分钟再提醒
    - `✅ 我这就去` — 确认，进入休息状态
  - 底部: 下次提醒时间
- 无操作超时: 3分钟无操作默认进入休息状态
- 播放默认提示音 (sound2_ding_dong.wav)

### 5.3 设置窗口 (settings_window.py)

| 设置项 | 控件 | 默认值 | 范围 |
|--------|------|--------|------|
| 提醒间隔 | QSpinBox | 60 分钟 | 10-240 |
| 启用工作时间段 | QCheckBox | 否 | - |
| 开始时间 | QTimeEdit | 09:00 | - |
| 结束时间 | QTimeEdit | 18:00 | - |
| 休息时长 | QSpinBox | 5 分钟 | 1-60 |
| 贪睡时长 | QSpinBox | 5 分钟 | 1-30 |
| 系统通知 | QCheckBox | 开 | - |
| 弹窗提醒 | QCheckBox | 开 | - |
| 企微推送 | QCheckBox | 关 | - |
| 企微Webhook URL | QLineEdit | 空 | - |
| 提示音选择 | QComboBox | sound2_ding_dong.wav | 内置+自定义 |
| 添加自定义音效 | QPushButton("浏览...") + 拖放区域 | - | wav/mp3 |
| 开机自启 | QCheckBox | 开 | - |
| 保存 / 取消 | QPushButton | - | - |

## 6. 配置存储

**路径:** `%APPDATA%/walk-reminder/config.json`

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

## 7. 异常处理

| 场景 | 处理方式 |
|------|------|
| config.json 不存在 | 首次运行时自动创建，使用默认值 |
| config.json 损坏 | 备份损坏文件，重建默认配置 |
| 企微Webhook 发送失败 | 静默失败，托盘显示一次警告气泡 |
| 提示音文件缺失 | 降级使用系统 beep / 静默提醒 |
| PyInstaller 打包后资源路径错误 | 使用 sys._MEIPASS 正确处理资源路径 |
| 用户关闭弹窗 (点✕) | 等同贪睡处理，N分钟后重弹 |

## 8. 未来扩展预留

- **移动端控制:** 核心调度器可拆出独立线程，加 FastAPI 暴露 HTTP 端点 (`/status`, `/pause`, `/settings`)
- **键鼠活动检测:** `pynput` 监听输入，智能判断是否真的在久坐
- **统计面板:** SQLite 本地记录，展示每日走动次数、久坐时长趋势
- **更多推送渠道:** 接口已就位，加 Telegram Bot / Bark / Slack 等只需新增一个 Channel 类

## 9. 开发依赖

```
pyside6          # Qt GUI 框架 (包括托盘、通知、音频)
requests         # 企微 Webhook HTTP 请求
pyinstaller      # 打包 .exe
```

全部通过 pip 安装，无需额外 C++ 编译器或其他运行时。
