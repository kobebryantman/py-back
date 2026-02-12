# -*- coding:utf-8 -*-
"""
阿里云语音合成适配器
使用阿里云官方 nls SDK
"""
import nls
import os
from typing import Optional
from .interface import SpeechSynthesizer, AudioStreamHandler, SynthesisConfig


class AliyunSpeechSynthesizer(SpeechSynthesizer):
    """阿里云语音合成器 (使用官方 SDK)"""

    def __init__(
        self,
        token: str,
        appkey: str,
        url: str = "wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
        format: str = "wav",
        sample_rate: int = 16000,
        enable_subtitle: bool = False,
        proxy: Optional[str] = None
    ):
        self.token = token
        self.appkey = appkey
        self.url = url
        self.format = format
        self.sample_rate = sample_rate
        self.enable_subtitle = enable_subtitle
        self.proxy = proxy or os.environ.get('HTTP_PROXY') or os.environ.get('HTTPS_PROXY')
        self._client: Optional[nls.NlsSpeechSynthesizer] = None
        self._handler: Optional[AudioStreamHandler] = None
        self._is_running = False

    def start_synthesis(self, text: str, config: SynthesisConfig, handler: AudioStreamHandler) -> None:
        """开始语音合成"""
        self._handler = handler
        self._is_running = True

        def _on_data(data, *args):
            if self._handler and self._is_running:
                self._handler.on_data_received(data)

        def _on_error(message, *args):
            if self._handler:
                self._handler.on_error(str(message))

        def _on_close(*args):
            if self._handler:
                self._handler.on_completed()
            self._is_running = False

        def _on_completed(message, *args):
            if self._handler:
                self._handler.on_completed()
            self._is_running = False

        def _on_metainfo(data, *args):
            pass

        self._client = nls.NlsSpeechSynthesizer(
            url=self.url,
            token=self.token,
            appkey=self.appkey,
            on_metainfo=_on_metainfo,
            on_data=_on_data,
            on_error=_on_error,
            on_completed=_on_completed,
            on_close=_on_close,
            callback_args=[]
        )

        ex = {}
        if self.enable_subtitle:
            ex['enable_subtitle'] = True

        # 注意：阿里云 SDK 某些版本的 start 方法并不接受 format/sample_rate 关键字参数，
        # 因此这里保持最基础的参数调用，SDK 默认返回的是 16kHz 16bit mono PCM。
        # 上层如果需要 WAV，可以自行在外层添加 WAV 头进行封装。
        self._client.start(
            text=text,
            voice=config.voice,
            volume=config.volume,
            speech_rate=config.speech_rate,
            pitch_rate=config.pitch_rate,
            ex=ex
        )

    def stop_synthesis(self) -> None:
        """停止语音合成"""
        self._is_running = False
        if self._client:
            self._client.shutdown()
            self._client = None
