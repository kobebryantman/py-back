from typing import List, Optional
import queue
import threading
from .interface import AudioStreamHandler

class StreamProcessor:
    """中间件处理器，用于链式调用"""
    def process(self, chunk: bytes) -> bytes:
        return chunk

class FileSink(AudioStreamHandler):
    """文件接收器"""

    def __init__(self, filepath: str):
        self.filepath = filepath

    def on_data_received(self, audio_chunk: bytes) -> None:
        with open(self.filepath, 'ab') as f:
            f.write(audio_chunk)

    def on_completed(self) -> None:
        print(f"音频合成完成，已保存到: {self.filepath}")

    def on_error(self, error_msg: str) -> None:
        print(f"文件写入错误: {error_msg}")


class QueueSink(AudioStreamHandler):
    """队列接收器 (用于异步任务队列)"""

    def __init__(self, queue_obj, maxsize: int = 100):
        self.queue = queue_obj
        self.maxsize = maxsize

    def on_data_received(self, audio_chunk: bytes) -> None:
        try:
            if self.queue.qsize() < self.maxsize:
                self.queue.put(audio_chunk, block=False)
            else:
                print(f"警告: 队列已满 ({self.queue.qsize()}/{self.maxsize})，丢弃音频块")
        except queue.Full:
            print(f"警告: 队列已满，丢弃音频块")

    def on_completed(self) -> None:
        self.queue.put(None, block=False)

    def on_error(self, error_msg: str) -> None:
        print(f"队列错误: {error_msg}")


class SSESink(AudioStreamHandler):
    """SSE 接收器 (用于 Server-Sent Events)"""

    def __init__(self, response_generator):
        self.response_generator = response_generator

    def on_data_received(self, audio_chunk: bytes) -> None:
        import base64
        data = base64.b64encode(audio_chunk).decode('utf-8')
        self.response_generator.put(f"data: {data}\n\n")

    def on_completed(self) -> None:
        self.response_generator.put("data: [DONE]\n\n")

    def on_error(self, error_msg: str) -> None:
        self.response_generator.put(f"event: error\ndata: {error_msg}\n\n")


# 组合模式：你可以把多个处理器串起来
class ProcessingPipeline(AudioStreamHandler):
    def __init__(self, sinks: List[AudioStreamHandler], processors: Optional[List[StreamProcessor]] = None):
        self.sinks = sinks
        self.processors = processors or []

    def on_data_received(self, audio_chunk: bytes) -> None:
        # 先处理
        processed_chunk = audio_chunk
        for processor in self.processors:
            processed_chunk = processor.process(processed_chunk)
        # 再分发给所有接收器
        for sink in self.sinks:
            sink.on_data_received(processed_chunk)

    def on_completed(self) -> None:
        for sink in self.sinks:
            sink.on_completed()

    def on_error(self, error_msg: str) -> None:
        for sink in self.sinks:
            sink.on_error(error_msg)
