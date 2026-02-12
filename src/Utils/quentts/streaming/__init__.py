# -*- coding:utf-8 -*-
"""
流式 TTS 模块
支持流式文本输入和流式音频输出
"""

from .text_buffer import TextBuffer
from .streaming_tts import StreamingTTSService

__all__ = [
    "TextBuffer",
    "StreamingTTSService",
]
