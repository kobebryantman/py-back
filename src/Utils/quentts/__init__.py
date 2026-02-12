# -*- coding:utf-8 -*-
"""
阿里云 TTS 工具包
支持流式文本输入和流式音频输出
"""

from .interface import SpeechSynthesizer, AudioStreamHandler, SynthesisConfig
from .adapter import AliyunSpeechSynthesizer
from .audiohander import FileSink, QueueSink, SSESink, ProcessingPipeline
from .streaming import TextBuffer, StreamingTTSService

__all__ = [
    # 核心接口
    "SpeechSynthesizer",
    "AudioStreamHandler",
    "SynthesisConfig",
    
    # 适配器
    "AliyunSpeechSynthesizer",
    
    # 音频处理器
    "FileSink",
    "QueueSink",
    "SSESink",
    "ProcessingPipeline",
    
    # 流式处理
    "TextBuffer",
    "StreamingTTSService",
]
