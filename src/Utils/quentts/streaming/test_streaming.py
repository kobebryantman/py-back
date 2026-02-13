# -*- coding:utf-8 -*-
"""
流式 TTS 测试示例
模拟流式文本输入，实时转换为音频
"""
import asyncio
from src.Utils.quentts import (
    AliyunSpeechSynthesizer,
    SynthesisConfig,
    StreamingTTSService
)


def _write_pcm_to_wav(filepath: str, pcm_data: bytes, sample_rate: int = 16000, num_channels: int = 1, bits_per_sample: int = 16) -> None:
    """
    将裸 PCM 数据封装为标准 WAV 文件，方便系统播放器播放。
    默认假定阿里云返回 16kHz / 16bit / mono。
    """
    import wave

    with wave.open(filepath, "wb") as wf:
        wf.setnchannels(num_channels)
        wf.setsampwidth(bits_per_sample // 8)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_data)


async def test_streaming_tts():
    """测试流式 TTS"""
    print("=== 测试流式 TTS ===")
    
    token = "1e229be285204793946984c7e7429556"
    appkey = "8CZOFptN2IXOT1NZ"
    
    if token == "your_token_here":
        print("\n错误: 请先将 'your_token_here' 替换为实际的阿里云 Token!")
        print("Token 获取方式: https://help.aliyun.com/document_detail/72153.html")
        return
    
    synthesizer = AliyunSpeechSynthesizer(
        token=token,
        appkey=appkey,
        url="wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
        format="wav",
        sample_rate=16000
    )
    
    config = SynthesisConfig(
        voice="zhimi_emo",
        volume=50,
        speech_rate=0,
        pitch_rate=0
    )
    
    tts_service = StreamingTTSService(
        synthesizer=synthesizer,
        config=config,
        min_chunk_size=10,
        max_buffer_size=100,
        flush_timeout=0.5
    )
    
    async def text_stream_generator():
        """模拟流式文本生成器"""
        text = "这是一个流式语音合成的测试示例。我们会逐字逐句地将文本转换为语音。"
        
        for char in text:
            yield char
            await asyncio.sleep(0.05)
    
    try:
        print("开始流式 TTS...")

        audio_stream = tts_service.stream_text_to_audio(text_stream_generator())

        chunk_count = 0
        total_bytes = 0
        pcm_collector = bytearray()

        async for audio_chunk in audio_stream:
            chunk_count += 1
            total_bytes += len(audio_chunk)
            pcm_collector.extend(audio_chunk)
            print(f"收到音频块 {chunk_count}: {len(audio_chunk)} bytes (总计: {total_bytes} bytes)")

        print(f"\n流式 TTS 完成！")
        print(f"总共 {chunk_count} 个音频块，{total_bytes} bytes")

        output_path = "output_streaming.wav"
        _write_pcm_to_wav(output_path, bytes(pcm_collector), sample_rate=16000)
        print(f"音频已保存到 WAV 文件: {output_path} (16kHz, 16bit, mono)")

    finally:
        await tts_service.stop()


async def test_streaming_tts_with_dify_style():
    """测试流式 TTS（类似 Dify 的流式返回）"""
    print("\n=== 测试流式 TTS（Dify 风格）===")
    
    token = "your_token_here"
    appkey = "8CZOFptN2IXOT1NZ"
    
    if token == "your_token_here":
        print("\n错误: 请先将 'your_token_here' 替换为实际的阿里云 Token!")
        print("Token 获取方式: https://help.aliyun.com/document_detail/72153.html")
        return
    
    synthesizer = AliyunSpeechSynthesizer(
        token=token,
        appkey=appkey,
        url="wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
        format="wav",
        sample_rate=16000
    )
    
    config = SynthesisConfig(
        voice="ailun",
        volume=50,
        speech_rate=0,
        pitch_rate=0
    )
    
    tts_service = StreamingTTSService(
        synthesizer=synthesizer,
        config=config,
        min_chunk_size=10,
        max_buffer_size=100,
        flush_timeout=0.5
    )
    
    async def dify_style_text_stream():
        """模拟 Dify 风格的文本流"""
        chunks = [
            "你好，",
            "我是",
            "一个",
            "AI",
            "助手。",
            "我",
            "可以",
            "帮助",
            "你",
            "解决",
            "各种",
            "问题。",
            "请问",
            "有什么",
            "可以",
            "帮到",
            "你的",
            "吗？"
        ]
        
        for chunk in chunks:
            yield chunk
            await asyncio.sleep(0.1)
    
    audio_file = open("output_dify_style.wav", "wb")
    
    try:
        print("开始 Dify 风格流式 TTS...")
        
        audio_stream = tts_service.stream_text_to_audio(dify_style_text_stream())
        
        chunk_count = 0
        total_bytes = 0
        
        async for audio_chunk in audio_stream:
            chunk_count += 1
            total_bytes += len(audio_chunk)
            audio_file.write(audio_chunk)
            print(f"收到音频块 {chunk_count}: {len(audio_chunk)} bytes")
        
        print(f"\n流式 TTS 完成！")
        print(f"总共 {chunk_count} 个音频块，{total_bytes} bytes")
        print(f"音频已保存到: output_dify_style.wav")
        
    finally:
        audio_file.close()
        await tts_service.stop()


async def test_manual_text_input():
    """测试手动文本输入"""
    print("\n=== 测试手动文本输入 ===")
    
    token = "your_token_here"
    appkey = "8CZOFptN2IXOT1NZ"
    
    if token == "your_token_here":
        print("\n错误: 请先将 'your_token_here' 替换为实际的阿里云 Token!")
        print("Token 获取方式: https://help.aliyun.com/document_detail/72153.html")
        return
    
    synthesizer = AliyunSpeechSynthesizer(
        token=token,
        appkey=appkey,
        url="wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
        format="wav",
        sample_rate=16000
    )
    
    config = SynthesisConfig(
        voice="ailun",
        volume=50,
        speech_rate=0,
        pitch_rate=0
    )
    
    tts_service = StreamingTTSService(
        synthesizer=synthesizer,
        config=config,
        min_chunk_size=10,
        max_buffer_size=100,
        flush_timeout=0.5
    )
    
    audio_file = open("output_manual.wav", "wb")
    
    try:
        print("开始手动文本输入...")
        
        audio_stream = tts_service.stream_text_to_audio(asyncio.sleep(0))
        
        texts = [
            "这是第一句话。",
            "这是第二句话。",
            "这是第三句话。",
            "这是第四句话。",
            "这是第五句话。"
        ]
        
        async def process_audio():
            chunk_count = 0
            total_bytes = 0
            async for audio_chunk in audio_stream:
                chunk_count += 1
                total_bytes += len(audio_chunk)
                audio_file.write(audio_chunk)
                print(f"收到音频块 {chunk_count}: {len(audio_chunk)} bytes")
            
            print(f"\n总共 {chunk_count} 个音频块，{total_bytes} bytes")
        
        audio_task = asyncio.create_task(process_audio())
        
        for text in texts:
            print(f"输入: {text}")
            await tts_service.add_text(text)
            await asyncio.sleep(0.2)
        
        await tts_service.finalize()
        await audio_task
        
        print(f"\n音频已保存到: output_manual.wav")
        
    finally:
        audio_file.close()
        await tts_service.stop()


if __name__ == "__main__":
    # import sys
    #
    # if len(sys.argv) > 1:
    #     test_type = sys.argv[1]
    #     if test_type == "basic":
    #         asyncio.run(test_streaming_tts())
    #     elif test_type == "dify":
    #         asyncio.run(test_streaming_tts_with_dify_style())
    #     elif test_type == "manual":
    #         asyncio.run(test_manual_text_input())
    #     else:
    #         print("用法: python test_streaming.py [basic|dify|manual]")
    # else:
    #     print("流式 TTS 测试示例")
    #     print("\n使用方法:")
    #     print("  python test_streaming.py basic  - 基础流式 TTS 测试")
    #     print("  python test_streaming.py dify   - Dify 风格流式 TTS 测试")
    #     print("  python test_streaming.py manual - 手动文本输入测试")
    #     print("\n注意: 请先将 'your_token_here' 替换为实际的阿里云 Token")
    #     print("Token 获取方式: https://help.aliyun.com/document_detail/72153.html")
    #     print("\n流式 TTS 特性:")
    #     print("  - 支持流式文本输入（逐字/逐句）")
    #     print("  - 实时音频输出")
    #     print("  - 文本缓冲区管理")
    #     print("  - 自动刷新机制")
    asyncio.run(test_streaming_tts())