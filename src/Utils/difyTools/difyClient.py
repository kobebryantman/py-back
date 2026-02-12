import asyncio
import json
from typing import Any, AsyncGenerator, Optional
import httpx
from .apiType import (
    requestMessageType, conversationRequestMessageType, responseMessageType, responseModeType,
    chatFlowBlockingResponseType, workFlowBlockingResponseType, messagesResponseType,
    fileUploadResponseType, ChatFlowStreamEvent, WorkFlowStreamEvent
)
from .difyVisualInterface import difyVisualInterface

class difyChat(difyVisualInterface):
    def __init__(self, config: Any):
        self.api_key = config.api_key
        self.base_url = config.base_url
        self.client = httpx.AsyncClient(
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            timeout=60.0
        )

    def _clean_data(self, data: dict) -> dict:
        return {k: v for k, v in data.items() if v is not None}

    def _handle_error(self, error: Exception, api_name: str) -> Exception:
        if isinstance(error, httpx.HTTPStatusError):
            try:
                error_text = error.response.text
            except:
                error_text = "无法读取错误信息"
            return Exception(f"{api_name} API 请求失败: {error.response.status_code} - {error_text}")
        return Exception(f"{api_name} 网络请求失败: {str(error)}")

    async def _stream_response(self, url: str, data: dict) -> AsyncGenerator[dict, None]:
        async with self.client.stream('POST', url, json=data) as response:
            if response.status_code >= 400:
                error_text = await response.aread()
                raise httpx.HTTPStatusError(
                    f"HTTP {response.status_code}: {error_text.decode('utf-8', errors='ignore')}",
                    request=response.request,
                    response=response
                )
            async for line in response.aiter_lines():
                if line.strip() and line.startswith('data: '):
                    try:
                        yield json.loads(line[6:])
                    except json.JSONDecodeError:
                        continue

    async def chatFlow(self, request: requestMessageType, **kwargs) -> chatFlowBlockingResponseType:
        data = self._clean_data({
            "inputs": request.input,
            "query": request.query,
            "response_mode": request.response_mode.value,
            "user": request.user,
            "conversation_id": kwargs.get("conversation_id"),
            "files": kwargs.get("files", [])
        })
        try:
            response = await self.client.post(f"{self.base_url}/chat-messages", json=data)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise self._handle_error(e, "ChatFlow")

    async def chatFlowStreaming(self, request: requestMessageType, **kwargs) -> AsyncGenerator[ChatFlowStreamEvent, None]:
        data = self._clean_data({
            "inputs": request.input,
            "query": request.query,
            "response_mode": responseModeType.STREAMING.value,
            "user": request.user,
            "conversation_id": kwargs.get("conversation_id"),
            "files": kwargs.get("files", [])
        })
        try:
            async for chunk in self._stream_response(f"{self.base_url}/chat-messages", data):
                yield chunk
        except Exception as e:
            raise self._handle_error(e, "ChatFlow Streaming")

    async def workFlow(self, request: requestMessageType, **kwargs) -> dict:
        data = self._clean_data({
            "inputs": request.input,
            "response_mode": request.response_mode.value,
            "user": request.user,
            "workflow_id": kwargs.get("workflow_id"),
            "timeout": kwargs.get("timeout", 300)
        })
        try:
            response = await self.client.post(f"{self.base_url}/workflows/run", json=data)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise self._handle_error(e, "Workflow")

    async def workFlowStreaming(self, request: requestMessageType, **kwargs) -> AsyncGenerator[WorkFlowStreamEvent, None]:
        data = self._clean_data({
            "inputs": request.input,
            "response_mode": responseModeType.STREAMING.value,
            "user": request.user,
            "workflow_id": kwargs.get("workflow_id"),
            "timeout": kwargs.get("timeout", 300)
        })
        try:
            async for chunk in self._stream_response(f"{self.base_url}/workflows/run", data):
                yield chunk
        except Exception as e:
            raise self._handle_error(e, "Workflow Streaming")

    async def getConversation(self, request: conversationRequestMessageType, **kwargs) -> messagesResponseType:
        params = self._clean_data({
            "user": request.user,
            "conversation_id": request.session_id,
            "limit": kwargs.get("limit", 20)
        })
        try:
            response = await self.client.get(f"{self.base_url}/messages", params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise self._handle_error(e, "GetConversation")

    async def getConversationMessages(self, request: conversationRequestMessageType, **kwargs) -> messagesResponseType:
        params = self._clean_data({
            "user": request.user,
            "conversation_id": request.session_id,
            "limit": kwargs.get("limit", 20),
            "before_id": kwargs.get("before_id"),
            "after_id": kwargs.get("after_id"),
            "first_id": kwargs.get("first_id"),
            "last_id": kwargs.get("last_id")
        })
        try:
            response = await self.client.get(f"{self.base_url}/messages", params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise self._handle_error(e, "GetConversationMessages")

    async def uploadFile(self, file_path: str, user: str, **kwargs) -> fileUploadResponseType:
        try:
            with open(file_path, 'rb') as f:
                files = {'file': (file_path, f, 'application/octet-stream')}
                data = {'user': user, 'category': kwargs.get('category', 'image')}
                response = await self.client.post(
                    f"{self.base_url}/files/upload",
                    files=files,
                    data=data
                )
                response.raise_for_status()
                return response.json()
        except Exception as e:
            raise self._handle_error(e, "UploadFile")

    async def uploadFiles(self, file_paths: list, user: str, **kwargs) -> list:
        results = []
        for file_path in file_paths:
            result = await self.uploadFile(file_path, user, **kwargs)
            results.append(result)
        return results

    async def close(self):
        await self.client.aclose()
