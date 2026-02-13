# -*- coding:utf-8 -*-
"""
流式文本缓冲区
用于管理流式文本输入，支持实时 TTS 合成
"""
import asyncio
from typing import Optional
from collections import deque


class TextBuffer:
    """文本缓冲区，用于流式文本处理"""
    
    def __init__(
        self,
        min_chunk_size: int = 10,
        max_buffer_size: int = 100,
        flush_timeout: float = 0.5
    ):
        self.min_chunk_size = min_chunk_size
        self.max_buffer_size = max_buffer_size
        self.flush_timeout = flush_timeout
        
        self._buffer = ""
        self._queue = asyncio.Queue()
        self._is_running = False
        self._last_flush_time = 0
        self._flush_task: Optional[asyncio.Task] = None
        
    async def add_text(self, text: str) -> None:
        """添加文本到缓冲区"""
        if not text:
            return
            
        self._buffer += text
        self._last_flush_time = asyncio.get_event_loop().time()
        
        # 检查标点符号
        PUNCTUATION = {'，', '。', '！', '？', '\n', '.', ',', '!', '?', ':', '：', ';', '；'}
        
        # 尝试按标点分割并刷新
        start_idx = 0
        last_flush_idx = 0
        
        for i, char in enumerate(self._buffer):
            if char in PUNCTUATION:
                # 找到一个完整句子，刷新它（包含标点）
                chunk = self._buffer[start_idx:i+1]
                await self._queue.put(chunk)
                start_idx = i + 1
                last_flush_idx = start_idx
                self._last_flush_time = asyncio.get_event_loop().time()
        
        # 移除已刷新的部分
        if last_flush_idx > 0:
            self._buffer = self._buffer[last_flush_idx:]
            
        # 如果剩余部分仍然太长（超过最大缓冲），强制刷新
        if len(self._buffer) >= self.max_buffer_size:
            await self._flush(force=True)
            return
            
        if self._flush_task is None or self._flush_task.done():
            self._flush_task = asyncio.create_task(self._auto_flush())
    
    async def _auto_flush(self) -> None:
        """自动刷新任务"""
        while self._is_running:
            await asyncio.sleep(0.1)
            
            if not self._buffer:
                continue
                
            current_time = asyncio.get_event_loop().time()
            if current_time - self._last_flush_time >= self.flush_timeout:
                # 超时强制刷新
                await self._flush(force=True)
    
    async def _flush(self, force: bool = False) -> None:
        """刷新缓冲区"""
        if not self._buffer:
            return
            
        if force or len(self._buffer) >= self.min_chunk_size:
            chunk = self._buffer
            self._buffer = ""
            await self._queue.put(chunk)
            self._last_flush_time = asyncio.get_event_loop().time()
    
    async def get_chunk(self) -> Optional[str]:
        """获取文本块"""
        return await self._queue.get()
    
    async def finalize(self) -> None:
        """完成输入，刷新剩余内容"""
        self._is_running = False
        if self._flush_task:
            self._flush_task.cancel()
            try:
                await self._flush_task
            except asyncio.CancelledError:
                pass
        
        if len(self._buffer) > 0:
            await self._queue.put(self._buffer)
            self._buffer = ""
        
        await self._queue.put(None)
    
    def clear(self) -> None:
        """清空缓冲区"""
        self._buffer = ""
        self._is_running = False
        if self._flush_task:
            self._flush_task.cancel()
    
    def start(self) -> None:
        """启动缓冲区"""
        self._is_running = True
        self._buffer = ""
        self._last_flush_time = asyncio.get_event_loop().time()
    
    def __aiter__(self):
        """支持异步迭代"""
        return self
    
    async def __anext__(self):
        chunk = await self._queue.get()
        if chunk is None:
            raise StopAsyncIteration
        return chunk
