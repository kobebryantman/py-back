# dify_client.py
from __future__ import annotations
import json
import asyncio
import httpx
from datetime import timedelta
from pathlib import Path
from typing import AsyncGenerator, Dict, Any, Optional

from apiType import (
    WorkflowRunBlockingResp,
    WorkflowRunStatusResp,
    WorkflowLogsResp,
    AppInfoResp,
    AppParametersResp,
    AppSiteResp,
    ChunkCompletionResponseBody,
    Status,
)

DEFAULT_BASE_URL = "http://localhost/v1"
TIMEOUT = timedelta(seconds=120)


class DifyError(RuntimeError):
    pass


class DifyClient:
    """全功能异步 Dify 客户端"""
    def __init__(self, api_key: str, base_url: str = DEFAULT_BASE_URL) -> None:
        self.client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            timeout=httpx.Timeout(TIMEOUT.total_seconds()),
            headers={"Authorization": f"Bearer {api_key}"},
        )

    async def aclose(self) -> None:
        await self.client.aclose()

    # ---- 文件 ----
    async def upload_file(self, file_path: Path, user: str) -> Dict[str, Any]:
        with open(file_path, "rb") as f:
            resp = await self.client.post(
                "/files/upload",
                files={"file": (file_path.name, f)},
                data={"user": user},
            )
        resp.raise_for_status()
        return resp.json()

    # ---- 运行 ----
    async def stream_run(
        self, inputs: Dict[str, Any], user: str, workflow_id: Optional[str] = None
    ) -> AsyncGenerator[ChunkCompletionResponseBody, None]:
        body = {"inputs": inputs, "response_mode": "streaming", "user": user}
        if workflow_id:
            body["workflow_id"] = workflow_id
        async with self.client.stream("POST", "/workflows/run", json=body) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                line = line.strip()
                if line.startswith("data:"):
                    yield json.loads(line[5:])

    async def stream_text(self, inputs: Dict[str, Any], user: str, workflow_id: Optional[str] = None) -> AsyncGenerator[str, None]:
        async for ev in self.stream_run(inputs, user, workflow_id):
            if ev.get("event") == "text_chunk":
                text: str = ev.get("data", {}).get("text", "")
                if text:
                    yield text

    async def run_blocking(self, inputs: Dict[str, Any], user: str, workflow_id: Optional[str] = None) -> WorkflowRunBlockingResp:
        body = {"inputs": inputs, "response_mode": "blocking", "user": user, "workflow_id": workflow_id}
        resp = await self.client.post("/workflows/run", json=body)
        resp.raise_for_status()
        return WorkflowRunBlockingResp(**resp.json())

    # ---- 查询 ----
    async def get_run_status(self, run_id: str) -> WorkflowRunStatusResp:
        resp = await self.client.get(f"/workflows/run/{run_id}")
        resp.raise_for_status()
        return WorkflowRunStatusResp(**resp.json())

    async def stop_run(self, task_id: str, user: str) -> Dict[str, Any]:
        resp = await self.client.post(f"/workflows/tasks/{task_id}/stop", json={"user": user})
        resp.raise_for_status()
        return resp.json()

    # ---- 日志 ----
    async def logs(self, page: int = 1, limit: int = 20, status: Optional[Status] = None, keyword: Optional[str] = None) -> WorkflowLogsResp:
        params: Dict[str, Any] = {"page": page, "limit": limit}
        if status:
            params["status"] = status
        if keyword:
            params["keyword"] = keyword
        resp = await self.client.get("/workflows/logs", params=params)
        resp.raise_for_status()
        return WorkflowLogsResp(**resp.json())

    # ---- 元信息 ----
    async def app_info(self) -> AppInfoResp:
        resp = await self.client.get("/info")
        resp.raise_for_status()
        return AppInfoResp(**resp.json())

    async def app_parameters(self) -> AppParametersResp:
        resp = await self.client.get("/parameters")
        resp.raise_for_status()
        return AppParametersResp(**resp.json())

    async def app_site(self) -> AppSiteResp:
        resp = await self.client.get("/site")
        resp.raise_for_status()
        return AppSiteResp(**resp.json())


# ==========================
# 极简使用示例
# ==========================
async def example() -> None:
    client = DifyClient(api_key="app-xxx")

    # 1. 流式打印文本
    print("=== 流式文本 ===")
    async for delta in client.stream_text({"city": "上海"}, user="demo"):
        print(delta, end="", flush=True)
    print("\n=== 完成 ===")

    # 2. 阻塞模式
    ret = await client.run_blocking({"city": "北京"}, user="demo")
    print(ret)

    # 3. 查询运行状态
    status = await client.get_run_status("your-run-id")
    print(status)

    await client.aclose()


if __name__ == "__main__":
    asyncio.run(example())