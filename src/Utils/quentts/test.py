# -*- coding:utf-8 -*-
"""
阿里云 TTS 测试示例
使用你提供的 appkey: 8CZOFptN2IXOT1NZ
"""
import asyncio
from src.Utils.quentts.audiohander import FileSink, ProcessingPipeline, QueueSink
from src.Utils.quentts.interface import SpeechSynthesizer, SynthesisConfig
from src.Utils.quentts.adapter import AliyunSpeechSynthesizer
import queue

class TTSService:
    def __init__(self, synthesizer: SpeechSynthesizer):
        self.synthesizer = synthesizer

    def generate_to_file(self, text: str, filepath: str, config: SynthesisConfig):
        """生成语音到文件"""
        file_sink = FileSink(filepath)
        pipeline = ProcessingPipeline(sinks=[file_sink])
        self.synthesizer.start_synthesis(text, config, pipeline)

    def generate_to_queue(self, text: str, config: SynthesisConfig):
        """生成语音到队列（用于流式传输）"""
        audio_queue = queue.Queue()
        queue_sink = QueueSink(audio_queue)
        pipeline = ProcessingPipeline(sinks=[queue_sink])
        self.synthesizer.start_synthesis(text, config, pipeline)
        return audio_queue

# 实际上全部都只进行到了只输出裸pcm，目前并没有生成wav文件
async def test_file_output():
    """测试：生成语音到文件"""
    print("=== 测试：生成语音到文件 ===")

    token = "28006849dc2b4db18e2b71c99cc0d5f5"  # 需要替换为实际的 token
    appkey = "8CZOFptN2IXOT1NZ"

    synthesizer = AliyunSpeechSynthesizer(
        token=token,
        appkey=appkey,
        url="wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
        format="pcm",
        sample_rate=16000
    )
    tts_service = TTSService(synthesizer)
    config = SynthesisConfig(
        voice="xiaoyun",  # 先使用官方示例的音色测试
        volume=50,
        speech_rate=0,
        pitch_rate=0
    )
    text = "你好，欢迎使用阿里云语音合成服务。这是一个测试示例。"
    filepath = "output_test.wav" #TODO

    print(f"开始合成语音: {text}")
    tts_service.generate_to_file(text, filepath, config)
    # 等待合成完成
    await asyncio.sleep(5)
    print(f"语音已保存到: {filepath}")


async def test_stream_output():
    """测试：流式输出（用于 SSE）"""
    print("\n=== 测试：流式输出 ===")

    token = "28006849dc2b4db18e2b71c99cc0d5f5"  # 需要替换为实际的 token
    appkey = "8CZOFptN2IXOT1NZ"

    synthesizer = AliyunSpeechSynthesizer(
        token=token,
        appkey=appkey,
        url="wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
        format="wav",
        sample_rate=16000
    )

    tts_service = TTSService(synthesizer)

    config = SynthesisConfig(
        voice="ailun",  # 先使用官方示例的音色测试
        volume=50,
        speech_rate=0,
        pitch_rate=0
    )

    text = "这是一个流式语音合成的测试示例。"
    audio_queue = tts_service.generate_to_queue(text, config)

    print(f"开始流式合成: {text}")

    chunk_count = 0
    while True:
        chunk = audio_queue.get()
        if chunk is None:  # 结束标记
            break
        chunk_count += 1
        print(f"收到音频块 {chunk_count}: {len(chunk)} bytes")

    print(f"流式合成完成，共 {chunk_count} 个音频块")


def test_sync_usage():
    """同步使用示例（在 FastAPI 等框架中使用）"""
    print("\n=== 同步使用示例 ===")

    token = "28006849dc2b4db18e2b71c99cc0d5f5"  # 需要替换为实际的 token
    appkey = "8CZOFptN2IXOT1NZ"

    synthesizer = AliyunSpeechSynthesizer(
        token=token,
        appkey=appkey,
        url="wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
        format="wav",
        sample_rate=16000
    )

    tts_service = TTSService(synthesizer)

    config = SynthesisConfig(
        voice="ailun",  # 先使用官方示例的音色测试
        volume=50,
        speech_rate=0,
        pitch_rate=0
    )

    text = "这是一个同步调用的测试示例。"
    filepath = "output_sync.wav"

    print(f"开始合成: {text}")
    tts_service.generate_to_file(text, filepath, config)

    print(f"语音已保存到: {filepath}")


if __name__ == "__main__":
    import sys

    # if len(sys.argv) > 1:
    #     test_type = sys.argv[1]
    #     if test_type == "file":
    #         asyncio.run(test_file_output())
    #     elif test_type == "stream":
    #         asyncio.run(test_stream_output())
    #     elif test_type == "sync":
    #         test_sync_usage()
    #     else:
    #         print("用法: python test.py [file|stream|sync]")
    # else:
    #     print("阿里云 TTS 测试示例")
    #     print("\n使用方法:")
    #     print("  python test.py file    - 测试生成语音到文件")
    #     print("  python test.py stream  - 测试流式输出")
    #     print("  python test.py sync    - 测试同步调用")
    #     print("\n注意: 请先将 'your_token_here' 替换为实际的阿里云 Token")
    #     print("\n音色示例:")
    #     print("  ailun         - 艾伦（官方示例使用）")
    #     print("  zhimi_qinggan - 知米_多情感")
    #     print("  xiaoyun       - 小云（女声）")
    #     print("  xiaogang      - 小刚（男声）")

    asyncio.run(test_stream_output())
    # asyncio.run(test_file_output())
