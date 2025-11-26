# src/api/audio_ws.py
from fastapi import WebSocket, WebSocketDisconnect
import asyncio
from typing import Dict, Optional
from ..Utils.sparkRtasrLlm import RTASRClient

active_connections: Dict[str, WebSocket] = {}
# 现在值可以是 None，表示当前没有实例
rtasr_clients: Dict[str, Optional[RTASRClient]] = {}
RTASR_IDLE_TIMEOUT = 3.0


async def audio_ws(websocket: WebSocket, user_id: str):
    await websocket.accept()
    active_connections[user_id] = websocket
    # 一开始没有实例
    rtasr_clients[user_id] = None
    last_audio_time = asyncio.get_event_loop().time()

    async def on_text(text: str):
        if user_id in active_connections:
            await active_connections[user_id].send_text(text)

    async def idle_checker():
        nonlocal last_audio_time
        while True:
            await asyncio.sleep(1)
            client = rtasr_clients[user_id]
            if client is not None and client.is_connected:
                if asyncio.get_event_loop().time() - last_audio_time > RTASR_IDLE_TIMEOUT:
                    print(f"[User {user_id}] idle → close RTASR")
                    await client.close()
                    rtasr_clients[user_id] = None   # 用完即弃

    idle_task = asyncio.create_task(idle_checker())

    try:
        while True:
            pcm_bytes = await websocket.receive_bytes()
            if not pcm_bytes or len(pcm_bytes) == 0:
                continue
            last_audio_time = asyncio.get_event_loop().time()
            client = rtasr_clients[user_id]

            # 需要时重新创建
            if client is None:
                client = RTASRClient(
                    app_id="765034aa",
                    access_key_id="709304ebd238b9e4c7dfbc19797adb49",
                    access_key_secret="MjIxOTBjNDRkMmEyZDAwYWVhYzBkNWRj",
                )
                rtasr_clients[user_id] = client

            if not client.is_connected:
                ok = await client.connect()
                if not ok:
                    # 连不上就当作失败，下次收到音频会再试
                    rtasr_clients[user_id] = None
                    continue
                # 启动接收协程
                client.recv_task = asyncio.create_task(
                    client.start_recv_loop(on_text)
                )
                print(f"[User {user_id}] RTASR re-created & connected")

            await client.send_audio_bytes(pcm_bytes)

    except WebSocketDisconnect:
        print(f"[User {user_id}] websocket disconnected")
    finally:
        idle_task.cancel()
        try:
            await idle_task
        except asyncio.CancelledError:
            pass

        # 清理
        client = rtasr_clients.pop(user_id, None)
        if client is not None and client.is_connected:
            await client.close()
        active_connections.pop(user_id, None)