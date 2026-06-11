"""音频播放模块 — QSoundEffect (WAV) + QMediaPlayer (MP3 后备)"""
import os
from PySide6.QtMultimedia import QSoundEffect, QMediaPlayer, QAudioOutput
from PySide6.QtCore import QUrl

# 模块级引用，防止被 Python 垃圾回收
_active_sound = None
_active_player = None


def play_sound(sound_file_path):
    """播放指定音效文件，失败则静默"""
    global _active_sound, _active_player

    if not os.path.exists(sound_file_path):
        return

    ext = os.path.splitext(sound_file_path)[1].lower()

    try:
        if ext == ".wav":
            _active_sound = QSoundEffect()
            _active_sound.setSource(QUrl.fromLocalFile(sound_file_path))
            _active_sound.setVolume(1.0)
            _active_sound.play()
        else:
            # MP3 等格式用 QMediaPlayer 后备
            _active_player = QMediaPlayer()
            audio = QAudioOutput()
            _active_player.setAudioOutput(audio)
            _active_player.setSource(QUrl.fromLocalFile(sound_file_path))
            _active_player.play()
    except Exception:
        _active_sound = None
        _active_player = None
