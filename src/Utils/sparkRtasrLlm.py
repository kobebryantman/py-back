# src/Utils/rtasr_client.py
import hashlib
import hmac
import base64
import json
import time
import threading
import urllib.parse
import uuid
import datetime
from websocket import create_connection, WebSocket
import asyncio

FIXED_PARAMS = {
    "audio_encode": "pcm_s16le",
    "lang": "autodialect",
    "samplerate": "16000"
}
AUDIO_FRAME_SIZE = 1280
FRAME_INTERVAL_MS = 40


class RTASRClient:
    def __init__(self, app_id: str = "", access_key_id: str = "", access_key_secret: str = ""):
        self.app_id = app_id
        self.access_key_id = access_key_id
        self.access_key_secret = access_key_secret
        self.base_ws_url = "wss://office-api-ast-dx.iflyaisol.com/ast/communicate/v1"
        self.ws: WebSocket = None
        self.is_connected = False
        self.recv_thread = None
        self.session_id = None

    def _generate_auth_params(self):
        auth_params = {
            "accessKeyId": self.access_key_id,
            "appId": self.app_id,
            "uuid": uuid.uuid4().hex,
            "utc": self._get_utc_time(),
            **FIXED_PARAMS
        }
        sorted_params = dict(sorted([(k, v) for k, v in auth_params.items()]))
        base_str = "&".join([f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(str(v), safe='')}" for k, v in sorted_params.items()])
        signature = hmac.new(self.access_key_secret.encode(), base_str.encode(), "sha1").digest()
        auth_params["signature"] = base64.b64encode(signature).decode()
        return auth_params

    def _get_utc_time(self):
        tz = datetime.timezone(datetime.timedelta(hours=8))
        now = datetime.datetime.now(tz)
        return now.strftime("%Y-%m-%dT%H:%M:%S%z")

    async def connect(self):
        try:
            params_str = urllib.parse.urlencode(self._generate_auth_params())
            url = f"{self.base_ws_url}?{params_str}"
            loop = asyncio.get_event_loop()
            self.ws = await loop.run_in_executor(None, lambda: create_connection(url, timeout=15, enable_multithread=True))
            self.is_connected = True

            handshake = json.loads(self.ws.recv())
            # print(f"[handshake] {handshake}")  # 先肉眼确认
            self.session_id = handshake.get("data", {}).get("sessionId")
            if not self.session_id:
                # print("[ERROR] 握手未返回 sessionId")
                return False

            return True
        except Exception as e:
            print(f"[RTASR] Connect failed: {e}")
            return False

    async def start_recv_loop(self, callback):
        loop = asyncio.get_event_loop()

        def recv_thread():
            while self.is_connected and self.ws:
                try:
                    msg = self.ws.recv()
                    if msg:
                        try:
                            # print(msg)
                            msg_json = json.loads(msg)
                            # print(msg_json)
                            if msg_json.get("msg_type") == "result" and msg_json.get("res_type") == "asr":
                            # if (msg_json.get("msg_type") == "result" and msg_json.get("res_type") == "asr" and  msg_json.get("data", {}).get("ls") is True):
                            #     text = self.extract_text_from_ast(msg_json)
                            #     if text:
                            #         asyncio.run_coroutine_threadsafe(callback(text), loop)
                                asyncio.run_coroutine_threadsafe(callback(msg_json), loop)
                        except:
                            pass
                except Exception:
                    self.is_connected = False
                    break

        self.recv_thread = threading.Thread(target=recv_thread, daemon=True)
        self.recv_thread.start()

    async def send_end_frame(self):
        if not self.is_connected or not self.ws or not self.session_id:
            print("[WARN] 发送结束帧条件不满足")
            return False
        payload = json.dumps({"end": True, "sessionId": self.session_id})
        print(f"[SND END] {payload}")
        # 确保 TEXT 帧
        self.ws.send(payload, opcode=0x1)
        # 再读 1 秒，看有没有 final
        await asyncio.sleep(1)
        return True

    async def send_audio_bytes(self, pcm_bytes: bytes):
        if not self.is_connected or not self.ws:
            return False
        total_len = len(pcm_bytes)
        start_time = time.time() * 1000
        frame_index = 0
        for offset in range(0, total_len, AUDIO_FRAME_SIZE):
            chunk = pcm_bytes[offset:offset + AUDIO_FRAME_SIZE]
            expected_time = start_time + frame_index * FRAME_INTERVAL_MS
            now = time.time() * 1000
            diff = expected_time - now
            if diff > 0:
                await asyncio.sleep(diff / 1000)
            self.ws.send_binary(chunk)
            frame_index += 1
        return True

    async def close(self):
        if self.is_connected and self.ws:
            self.is_connected = False
            try:
                if self.ws.connected:
                    self.ws.close()
            except:
                pass
        self.ws = None

    @staticmethod
    def extract_text_from_ast(msg_json: dict) -> str:
        try:
            text_segments = []
            for rt in msg_json.get("data", {}).get("cn", {}).get("st", {}).get("rt", []):
                for ws in rt.get("ws", []):
                    for cw in ws.get("cw", []):
                        text_segments.append(cw.get("w", ""))
            return "".join(text_segments)
        except:
            return ""


# ---------------- 测试 main ----------------
if __name__ == "__main__":
    import sys
    import os

    async def main():
        PCM_FILE = r"test_1.pcm"  # 留空，替换为你的本地 pcm 文件路径
        # PCM_FILE = r"output.pcm"  # 留空，替换为你的本地 pcm 文件路径
        if not os.path.exists(PCM_FILE):
            print("请指定 PCM 文件路径")
            return

        with open(PCM_FILE, "rb") as f:
            data = f.read()

        client = RTASRClient(app_id="765034aa", access_key_id="709304ebd238b9e4c7dfbc19797adb49", access_key_secret="MjIxOTBjNDRkMmEyZDAwYWVhYzBkNWRj")
        ok = await client.connect()
        if not ok:
            print("连接失败")
            return

        async def print_text(text):
            print(f"识别结果: {text}")

        await client.start_recv_loop(print_text)
        await client.send_audio_bytes(data)
        await client.send_end_frame()
        await asyncio.sleep(5)
        await client.close()

    asyncio.run(main())
