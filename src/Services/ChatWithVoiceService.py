import logging
import os
from src.Utils.aliyuntoken.gettoken import get_token
from src.Utils.quentts import AliyunSpeechSynthesizer, SynthesisConfig, StreamingTTSService

logger = logging.getLogger(__name__)

class ChatWithVoiceService:
    def __init__(self):
        # 建议将 APPKEY 也放入环境变量
        self.app_key = os.getenv("ALIYUN_APP_KEY", "8CZOFptN2IXOT1NZ")
        self.token = None
        self.expire_time = None

    def _refresh_token(self):
        """刷新 Token"""
        logger.info("正在刷新阿里云 TTS Token...")
        token, expire_time = get_token()
        if token:
            self.token = token
            self.expire_time = expire_time
            logger.info(f"Token 刷新成功，过期时间: {expire_time}")
        else:
            logger.error("Token 刷新失败")

    def get_token(self):
        """获取有效的 Token"""
        # 这里可以添加过期时间判断逻辑
        # 简单起见，如果为空则获取
        if not self.token:
            self._refresh_token()
        return self.token

    def create_synthesizer(self):
        """创建语音合成器实例"""
        token = self.get_token()
        if not token:
            logger.error("无法创建合成器: Token 无效")
            return None

        synthesizer = AliyunSpeechSynthesizer(
            token=token,
            appkey=self.app_key,
            url="wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
            format="wav",
            sample_rate=16000
        )
        return synthesizer
