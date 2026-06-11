# 🚶 走走提醒 - Windows 桌面端久坐提醒工具

每间隔一段时间提醒你站起来走动，支持系统托盘、弹窗提醒和企业微信机器人通知。

## ✨ 功能

- ⏰ **定时提醒** — 可设置 10-240 分钟间隔
- 🔔 **三种通知** — 系统通知 / 右下角弹窗 / 企业微信机器人
- 🎵 **音效提示** — 5 种内置音效，支持自定义上传 WAV/MP3
- ⏸ **贪睡模式** — 暂时不想动？延后提醒
- 🕘 **工作时间** — 仅在指定时间段提醒（可选）
- 🚀 **开机自启** — 注册表自启动，静默运行
- 📋 **系统托盘** — 右键菜单快捷操作，不占任务栏

## 🖥️ 运行环境

- Windows 10/11
- Python 3.12+
- 依赖见 [requirements.txt](requirements.txt)

## 📦 安装与运行

```bash
# 1. 克隆仓库
git clone https://github.com/你的用户名/仓库名.git
cd 仓库名

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动
python main.py
```

> 也可以双击项目目录下的 `run.bat` 一键启动（无命令行窗口）。

## 🎛️ 设置

右键系统托盘图标 → **⚙ 设置...**

| 设置项 | 说明 |
|--------|------|
| 提醒间隔 | 10-240 分钟 |
| 工作时间 | 仅在指定时段提醒 |
| 休息时长 | 休息计时（1-60 分钟） |
| 贪睡时长 | 延后时间（1-30 分钟） |
| 通知方式 | 系统通知 / 弹窗 / 企业微信 |
| 音效 | 试听 + 切换 + 自定义 |

## 📁 文件结构

```
├── main.py              # 主入口
├── config.py            # 配置读写 (%APPDATA%/walk-reminder/)
├── scheduler.py         # 定时调度状态机
├── tray.py              # 系统托盘
├── popup_window.py      # 提醒弹窗
├── notification.py      # 通知渠道（Toast / 企业微信）
├── audio.py             # 音效播放
├── settings_window.py   # 设置界面
├── utils.py             # 工具函数（自启动注册表等）
├── sounds/              # 内置音效文件（WAV）
└── requirements.txt     # Python 依赖
```

## 🔧 配置存储

配置文件保存在 `%APPDATA%/walk-reminder/config.json`，包括：
- 提醒间隔、工作时间、休息/贪睡时长
- 通知渠道开关、企业微信 Webhook URL
- 音效选择、开机自启

## 📄 License

MIT
