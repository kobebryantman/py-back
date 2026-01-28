# src/api/audio_ws.py
import json
from fastapi import WebSocket, WebSocketDisconnect, APIRouter
import asyncio
from typing import Dict, Optional
from ..Utils.sparkRtasrLlm import RTASRClient

router = APIRouter()

RTASR_IDLE_TIMEOUT = 15.0

class AudioSession:
    """封装一个用户的 WebSocket + RTASR 全生命周期"""
    def __init__(self, user_id: str, websocket: WebSocket):
        self.user_id      = user_id
        self.websocket    = websocket
        self.rtasr_client: Optional[RTASRClient] = None
        self._idle_task:  Optional[asyncio.Task] = None
        self._last_audio_t = asyncio.get_event_loop().time()
    #   使用接口
    async def start(self):
        """握手成功后的初始化"""
        await self.websocket.accept()
        AudioManager.register(self.user_id, self)
        self._idle_task = asyncio.create_task(self._idle_checker())

    async def handle_audio(self, pcm_bytes: bytes):
        """前端每帧音频入口"""
        self._last_audio_t = asyncio.get_event_loop().time()
        if not self.rtasr_client or not self.rtasr_client.is_connected:
            ok = await self._get_rtasr()
            if not ok:
                return
        await self.rtasr_client.send_audio_bytes(pcm_bytes)

    async def close(self):
        """正常断开 / 异常清理"""
        if self._idle_task:
            self._idle_task.cancel()
            try:
                await self._idle_task
            except asyncio.CancelledError:
                pass
        if self.rtasr_client and self.rtasr_client.is_connected:
            await self.rtasr_client.close()
        AudioManager.unregister(self.user_id)

    # ---------- 内部 ----------
    async def _get_rtasr(self) -> bool:
        """懒创建 RTASRClient 并连接"""
        if self.rtasr_client is None:
            self.rtasr_client = RTASRClient(
                app_id="765034aa",
                access_key_id="709304ebd238b9e4c7dfbc19797adb49",
                access_key_secret="MjIxOTBjNDRkMmEyZDAwYWVhYzBkNWRj",
            )
        if not self.rtasr_client.is_connected:
            ok = await self.rtasr_client.connect()
            if ok:
                self.rtasr_client.recv_task = asyncio.create_task(
                    self.rtasr_client.start_recv_loop(self._on_final_rtasr_text)
                )
            else:
                self.rtasr_client = None
                return False
        return True

    async def _on_final_rtasr_text(self, json: json):
        """RTASR 回调：只发最终文本"""
        if json:
            # await self.websocket.send_text(text)
            await self.websocket.send_json(json)
            # print(text)

    async def _idle_checker(self):
        """3 秒无音频自动断开 RTASR"""
        while True:
            await asyncio.sleep(1)
            if self.rtasr_client and self.rtasr_client.is_connected:
                if asyncio.get_event_loop().time() - self._last_audio_t > RTASR_IDLE_TIMEOUT:
                    print(f"[User {self.user_id}] idle → close RTASR")
                    # await self.rtasr_client.send_end_frame()
                    await self.rtasr_client.close()
                    self.rtasr_client = None

class AudioManager:
    _sessions: Dict[str, AudioSession] = {}

    @classmethod
    def register(cls, user_id: str, session: AudioSession):
        cls._sessions[user_id] = session

    @classmethod
    def unregister(cls, user_id: str):
        cls._sessions.pop(user_id, None)

    @classmethod
    def get(cls, user_id: str) -> AudioSession:
        return cls._sessions.get(user_id)


@router.websocket("/ws/audio/{user_id}")
async def audio_ws_entry(websocket: WebSocket, user_id: str):
    """FastAPI 唯一入口：只负责握手 + 转发"""
    session = AudioSession(user_id, websocket)
    await session.start()
    try:
        while True:
            pcm_bytes = await websocket.receive_bytes()
            await session.handle_audio(pcm_bytes)
    except WebSocketDisconnect:
        print(f"[User {user_id}] websocket disconnected")
    finally:
        await session.close()


