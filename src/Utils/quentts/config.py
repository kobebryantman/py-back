# -*- coding:utf-8 -*-
"""
阿里云 TTS 配置文件
"""
import os
from dataclasses import dataclass


@dataclass
class AliyunTTSConfig:
    """阿里云 TTS 配置"""

    appkey: str = "8CZOFptN2IXOT1NZ"
    token: str = os.getenv("ALIYUN_TTS_TOKEN", "28006849dc2b4db18e2b71c99cc0d5f5")

    url: str = "wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1"

    format: str = "wav"
    sample_rate: int = 16000

    default_voice: str = "zhimi_emo"
    default_volume: int = 50
    default_speech_rate: int = 0
    default_pitch_rate: int = 0

    enable_subtitle: bool = False


class AliyunTTSRegions:
    """阿里云 TTS 地域配置"""

    SHANGHAI = "wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1"
    BEIJING = "wss://nls-gateway-cn-beijing.aliyuncs.com/ws/v1"
    SHENZHEN = "wss://nls-gateway-cn-shenzhen.aliyuncs.com/ws/v1"

    SHANGHAI_INTERNAL = "ws://nls-gateway-cn-shanghai-internal.aliyuncs.com:80/ws/v1"
    BEIJING_INTERNAL = "ws://nls-gateway-cn-beijing-internal.aliyuncs.com:80/ws/v1"
    SHENZHEN_INTERNAL = "ws://nls-gateway-cn-shenzhen-internal.aliyuncs.com:80/ws/v1"


class AliyunTTSVoices:
    """阿里云 TTS 音色配置"""

    XIAOYUN = "xiaoyun"
    XIAOGANG = "xiaogang"
    XIAOWEI = "xiaowei"
    AIYUE = "aiyue"
    AIXIA = "aixia"
    AIJIA = "aijia"
    AIXIAOFANG = "aixiaofang"
    AIXIAOXIN = "aixiaoxin"

    @classmethod
    def get_voice_list(cls):
        """获取音色列表"""
        return [
            {"id": cls.XIAOYUN, "name": "小云（女声）", "type": "通用"},
            {"id": cls.XIAOGANG, "name": "小刚（男声）", "type": "通用"},
            {"id": cls.XIAOWEI, "name": "小薇（女声）", "type": "文学"},
            {"id": cls.AIYUE, "name": "爱月（女声）", "type": "文学"},
            {"id": cls.AIXIA, "name": "艾夏（女声）", "type": "文学"},
            {"id": cls.AIJIA, "name": "艾佳（女声）", "type": "文学"},
            {"id": cls.AIXIAOFANG, "name": "艾小芳（女声）", "type": "文学"},
            {"id": cls.AIXIAOXIN, "name": "艾小新（女声）", "type": "文学"}
        ]
