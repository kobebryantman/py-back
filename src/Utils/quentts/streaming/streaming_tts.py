# -*- coding:utf-8 -*-
"""
流式 TTS 服务
支持流式文本输入和流式音频输出
"""
import asyncio
from typing import AsyncGenerator, Optional
import queue
from .text_buffer import TextBuffer
from ..audiohander import QueueSink, ProcessingPipeline
from ..interface import SpeechSynthesizer, SynthesisConfig

# 耦合开启停止tts接口，wav生成，text流式接收
class StreamingTTSService:
    """流式 TTS 服务"""
    
    def __init__(
        self,
        synthesizer: SpeechSynthesizer,
        config: SynthesisConfig,
        min_chunk_size: int = 10,
        max_buffer_size: int = 100,
        flush_timeout: float = 0.5
    ):
        self.synthesizer = synthesizer
        self.config = config
        self.text_buffer = TextBuffer(
            min_chunk_size=min_chunk_size,
            max_buffer_size=max_buffer_size,
            flush_timeout=flush_timeout
        )
        self._audio_queue = queue.Queue()
        self._is_running = False
        self._synthesis_task: Optional[asyncio.Task] = None
        
    async def stream_text_to_audio(
        self,
        text_stream: AsyncGenerator[str, None]
    ) -> AsyncGenerator[bytes, None]:
        """将流式文本转换为流式音频"""
        self._is_running = True
        self.text_buffer.start()
        
        self._synthesis_task = asyncio.create_task(
            self._process_text_stream(text_stream)
        )
        
        try:
            while self._is_running:
                audio_chunk = await asyncio.get_event_loop().run_in_executor(
                    None, self._audio_queue.get
                )
                if audio_chunk is None:
                    break
                yield audio_chunk
        finally:
            await self.stop()
    
    async def _process_text_stream(
        self,
        text_stream: AsyncGenerator[str, None]
    ) -> None:
        """处理文本流，进行语音合成"""
        try:
            buffer_task = asyncio.create_task(self._process_buffer())
            
            async for text_chunk in text_stream:
                await self.text_buffer.add_text(text_chunk)
            
            await self.text_buffer.finalize()
            await buffer_task
            
        except Exception as e:
            print(f"文本流处理错误: {e}")
            self._audio_queue.put(None)
    
    async def _process_buffer(self) -> None:
        """处理文本缓冲区，进行语音合成"""
        try:
            async for text_chunk in self.text_buffer:
                if not text_chunk:
                    continue
                    
                audio_queue = queue.Queue()
                queue_sink = QueueSink(audio_queue)
                pipeline = ProcessingPipeline(sinks=[queue_sink])
                
                synthesis_task = asyncio.create_task(
                    self._run_synthesis(text_chunk, pipeline)
                )
                
                while True:
                    audio_chunk = await asyncio.get_event_loop().run_in_executor(
                        None, audio_queue.get
                    )
                    if audio_chunk is None:
                        break
                    self._audio_queue.put(audio_chunk)
                
                await synthesis_task

            # 正常处理完成后，向外部音频队列发送结束标记
            self._audio_queue.put(None)

        except Exception as e:
            print(f"缓冲区处理错误: {e}")
            self._audio_queue.put(None)
    
    async def _run_synthesis(
        self,
        text: str,
        pipeline: ProcessingPipeline
    ) -> None:
        """运行语音合成"""
        try:
            # 记录开始时间
            start_time = asyncio.get_event_loop().time()
            print(f"[DEBUG-TTS] 开始合成文本块: '{text[:20]}...' (len={len(text)})")
            
            # 使用 executor 运行同步的 SDK 调用，防止阻塞事件循环
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(
                None,
                lambda: self.synthesizer.start_synthesis(text, self.config, pipeline)
            )
            
            # 记录结束时间
            end_time = asyncio.get_event_loop().time()
            duration = end_time - start_time
            print(f"[DEBUG-TTS] 完成合成文本块: len={len(text)}, 耗时={duration:.3f}s")
            
        except Exception as e:
            print(f"语音合成错误: {e}")
            pipeline.on_error(str(e))
    
    async def stop(self) -> None:
        """停止服务"""
        self._is_running = False
        self.text_buffer.clear()
        
        if self._synthesis_task:
            self._synthesis_task.cancel()
            try:
                await self._synthesis_task
            except asyncio.CancelledError:
                pass
        
        # 清空音频队列
        while not self._audio_queue.empty():
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                break
    
    async def add_text(self, text: str) -> None:
        """添加文本（用于手动输入）"""
        await self.text_buffer.add_text(text)
    
    async def finalize(self) -> None:
        """完成输入"""
        await self.text_buffer.finalize()
