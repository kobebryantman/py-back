# -*- coding:utf-8 -*-
import asyncio
import json
import base64
import hmac
import hashlib
from urllib.parse import urlencode
from wsgiref.handlers import format_date_time
from datetime import datetime
from time import mktime
import ssl
import websockets
import os

STATUS_FIRST_FRAME = 0
STATUS_CONTINUE_FRAME = 1
STATUS_LAST_FRAME = 2

class AsyncTTSClient:
    def __init__(self, app_id, api_key, api_secret, vcn="x4_yezi", sample_rate=16000, file_path="output.pcm"):
        self.app_id = app_id
        self.api_key = api_key
        self.api_secret = api_secret
        self.vcn = vcn
        self.sample_rate = sample_rate
        self.file_path = file_path

        self.ws = None
        self._lock = asyncio.Lock()
        self._connected_event = asyncio.Event()

        # 删除旧文件
        if os.path.exists(self.file_path):
            os.remove(self.file_path)

    def _create_url(self):
        url = "wss://tts-api.xfyun.cn/v2/tts"
        now = datetime.now()
        date = format_date_time(mktime(now.timetuple()))

        signature_origin = f"host: ws-api.xfyun.cn\n"
        signature_origin += f"date: {date}\n"
        signature_origin += "GET /v2/tts HTTP/1.1"

        signature_sha = hmac.new(
            self.api_secret.encode("utf-8"),
            signature_origin.encode("utf-8"),
            digestmod=hashlib.sha256
        ).digest()
        signature_sha = base64.b64encode(signature_sha).decode("utf-8")

        authorization_origin = f'api_key="{self.api_key}", algorithm="hmac-sha256", headers="host date request-line", signature="{signature_sha}"'
        authorization = base64.b64encode(authorization_origin.encode("utf-8")).decode("utf-8")

        params = {
            "authorization": authorization,
            "date": date,
            "host": "ws-api.xfyun.cn"
        }
        return url + "?" + urlencode(params)

    async def connect(self):
        url = self._create_url()
        self.ws = await websockets.connect(url, ssl=ssl.SSLContext())
        self._connected_event.set()
        # 启动后台接收
        asyncio.create_task(self._recv_loop())

    async def _recv_loop(self):
        try:
            async for message in self.ws:
                try:
                    msg = json.loads(message)
                    if msg.get("code") != 0:
                        print("TTS Error:", msg.get("message"))
                        continue
                    audio_b64 = msg["data"]["audio"]
                    audio_bytes = base64.b64decode(audio_b64)
                    print(audio_bytes)
                    async with self._lock:
                        with open(self.file_path, "ab") as f:
                            f.write(audio_bytes)
                except Exception as e:
                    print("TTS recv exception:", e)
        except websockets.ConnectionClosed:
            print("TTS WS closed")

    async def send_text_chunk(self, text_chunk: str, first_frame=False):
        await self._connected_event.wait()
        status = STATUS_FIRST_FRAME if first_frame else STATUS_CONTINUE_FRAME
        payload = {
            "common": {"app_id": self.app_id},
            "business": {"aue": "raw", "auf": f"audio/L16;rate={self.sample_rate}", "vcn": self.vcn, "tte": "utf8"},
            "data": {"status": status, "text": base64.b64encode(text_chunk.encode("utf-8")).decode()}
        }
        await self.ws.send(json.dumps(payload))

    async def send_last_frame(self):
        payload = {
            "common": {"app_id": self.app_id},
            "business": {"aue": "raw", "auf": f"audio/L16;rate={self.sample_rate}", "vcn": self.vcn, "tte": "utf8"},
            "data": {"status": STATUS_LAST_FRAME, "text": ""}
        }
        await self.ws.send(json.dumps(payload))

    async def close(self):
        if self.ws:
            await self.ws.close()


# ==================== 测试 main ====================
async def main():
    tts = AsyncTTSClient(
        app_id="765034aa",
        api_key="709304ebd238b9e4c7dfbc19797adb49",
        api_secret="MjIxOTBjNDRkMmEyZDAwYWVhYzBkNWRj"
    )
    await tts.connect()

    # 模拟 LLM 流式输出
    text_chunks = ["你好，", "这是一个", "流式 TTS 异步测试。"]
    for i, chunk in enumerate(text_chunks):
        await tts.send_text_chunk(chunk, first_frame=(i == 0))
        await asyncio.sleep(0.5)

    await tts.send_last_frame()
    print("已发送完毕，等待音频生成完成...")

    # 等待几秒保证后台写文件完成
    await asyncio.sleep(2)
    await tts.close()

if __name__ == "__main__":
    asyncio.run(main())
