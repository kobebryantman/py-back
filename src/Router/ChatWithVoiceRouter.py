# -*- coding:utf-8 -*-
"""
流式对话 + 语音合成
参考字节等大厂设计，同时返回文本和音频
基于 dify 流式对话接口
"""
import asyncio
import json
import base64
import logging
from typing import List, Any, Dict, AsyncGenerator, Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
from src.Pojo import User
from src.Router.userRouter import get_current_user
from src.Mysql.difySql import DifyConversation, DifyApiKey, DifyAppType
from src.Pojo.Dify import DifyChatRequest
from src.Utils.difyTools.difyClient import difyChat
from src.Utils.difyTools.apiType import requestMessageType, responseModeType
from src.Utils.aliyuntoken.gettoken import get_token
from src.Utils.quentts import (
    AliyunSpeechSynthesizer,
    SynthesisConfig,
    StreamingTTSService
)

router = APIRouter()

logger = logging.getLogger(__name__)

PUNCTUATION = {'，', '。', '！', '？', '\n', '.', ',', '!', '?'}

# TTS 配置
TTS_APPKEY = "8CZOFptN2IXOT1NZ"

class DifyConfig:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or "app-vhB816muxD6cyAhpL5mf9OEK"
        self.base_url = "http://localhost/v1"

# 文本广播器：将一个文本流广播到多个消费者
class TextBroadcaster:
    def __init__(self):
        self._queues = []
        self._closed = False
    
    def add_consumer(self) -> asyncio.Queue:
        queue = asyncio.Queue()
        self._queues.append(queue)
        return queue
    
    async def broadcast(self, text: str):
        if self._closed:
            return
        for queue in self._queues:
            await queue.put(text)
    
    async def close(self):
        self._closed = True
        for queue in self._queues:
            await queue.put(None)  # 结束标记

async def _sse_event_generator(
    event: str,
    data: Dict[str, Any]
) -> Dict[str, str]:
    return {
        "event": event,
        "data": json.dumps(data, ensure_ascii=False)
    }

def _build_dify_files(files: list) -> list:
    dify_files = []
    for file_item in files or []:
        file_id = getattr(file_item, "id", None) or (file_item.get("id") if isinstance(file_item, dict) else None)
        if not file_id:
            continue
        file_type = getattr(file_item, "type", None) or (file_item.get("type") if isinstance(file_item, dict) else None)
        mime_type = getattr(file_item, "mime_type", None) or (file_item.get("mime_type") if isinstance(file_item, dict) else None)
        if not file_type:
            if mime_type and mime_type.startswith("image/"):
                file_type = "image"
            else:
                file_type = "document"
        dify_files.append({
            "type": file_type,
            "transfer_method": "local_file",
            "upload_file_id": file_id
        })
    return dify_files

async def _stream_chat_with_voice(
    user_id: int,
    query: str,
    inputs: Dict[str, str],
    conversation_id: Optional[str],
    files: list,
    api_key: str,
    enable_voice: bool = True
) -> AsyncGenerator[Dict[str, str], None]:
    """
    流式返回文本和音频
    
    事件类型:
    - message: 文本内容
    - audio: 音频内容 (base64 编码)
    - message_end: 消息结束
    - done: 完成
    - error: 错误
    """
    
    logger.info(f"[DEBUG] 开始处理请求: user_id={user_id}, query={query}, enable_voice={enable_voice}")
    
    # 初始化 TTS 服务
    tts_service = None
    if enable_voice:
        logger.info("[DEBUG] 初始化 TTS 服务")
        # 动态获取 Token
        tts_token, _ = get_token()
        if not tts_token:
            logger.error("[ERROR] 获取阿里云 TTS Token 失败，将禁用语音功能")
        else:
            synthesizer = AliyunSpeechSynthesizer(
                token=tts_token,
                appkey=TTS_APPKEY,
                url="wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
                format="wav",
                sample_rate=16000
            )
            
            tts_config = SynthesisConfig(
                voice="zhimi_emo",
                volume=50,
                speech_rate=0,
                pitch_rate=0
            )
            
            tts_service = StreamingTTSService(
                synthesizer=synthesizer,
                config=tts_config,
                min_chunk_size=5,  # 降低最小块大小以提高响应速度
                max_buffer_size=100,
                flush_timeout=0.5
            )
    
    # 初始化 Dify 客户端
    logger.info(f"[DEBUG] 初始化 Dify 客户端: api_key={api_key}")
    config = DifyConfig(api_key)
    client = difyChat(config)
    current_conversation_id = conversation_id
    dify_files = _build_dify_files(files)
    
    try:
        request = requestMessageType(
            input=inputs,
            query=query,
            response_mode=responseModeType.STREAMING,
            user=str(user_id)
        )
        
        logger.info(f"[DEBUG] 创建请求: {request}")
        
        if enable_voice and tts_service:
            logger.info("[DEBUG] 启用语音模式")
            
            # 创建文本广播器
            broadcaster = TextBroadcaster()
            
            # 消费者1：文本输出
            text_queue = broadcaster.add_consumer()
            
            # 消费者2：TTS 输入
            tts_queue = broadcaster.add_consumer()
            
            # 任务1：从 Dify 读取文本并广播
            async def read_and_broadcast():
                nonlocal current_conversation_id
                logger.info("[DEBUG] 开始从 Dify 读取文本")
                chunk_count = 0
                async for chunk in client.chatFlowStreaming(
                    request,
                    conversation_id=current_conversation_id,
                    files=dify_files
                ):
                    chunk_count += 1
                    event = chunk.get('event')
                    logger.info(f"[DEBUG] 收到 Dify chunk #{chunk_count}: event={event}")
                    
                    if event == 'message':
                        answer = chunk.get('answer', '')
                        current_conversation_id = chunk.get(
                            'conversation_id',
                            current_conversation_id
                        )
                        logger.info(f"[DEBUG] 广播文本: {answer[:50]}... (len={len(answer)})")
                        
                        # 广播文本
                        await broadcaster.broadcast(answer)
                    
                    elif event == 'message_end':
                        metadata = chunk.get('metadata', {})
                        usage = metadata.get('usage', {})
                        current_conversation_id = chunk.get(
                            'conversation_id',
                            current_conversation_id
                        )
                        logger.info(f"[DEBUG] message_end: conversation_id={current_conversation_id}")
                        
                        # 保存对话到数据库
                        if current_conversation_id:
                            db_conv = await DifyConversation.get_or_none(
                                conversation_id=current_conversation_id
                            )
                            if not db_conv:
                                await DifyConversation.create(
                                    user_id=user_id,
                                    conversation_id=current_conversation_id,
                                    title=query[:50] if query else "",
                                    app_type=DifyAppType.CHAT
                                )
                                logger.info(f"[DEBUG] 创建对话记录: {current_conversation_id}")
                
                logger.info("[DEBUG] Dify 流读取完成，关闭广播器")
                await broadcaster.close()
            
            # 任务2：处理文本输出
            async def process_text_output():
                nonlocal current_conversation_id
                logger.info("[DEBUG] 开始处理文本输出")
                sentence_buffer = ""
                text_count = 0
                while True:
                    text = await text_queue.get()
                    if text is None:  # 结束标记
                        logger.info("[DEBUG] 收到文本结束标记")
                        break
                    
                    sentence_buffer += text
                    text_count += 1
                    logger.info(f"[DEBUG] 收到文本块 #{text_count}: {text[:50]}... (len={len(text)})")
                    
                    # 按标点符号切分句子
                    for ch in text:
                        if ch in PUNCTUATION:
                            sentences = []
                            current = ""
                            for c in sentence_buffer:
                                current += c
                                if c in PUNCTUATION:
                                    sentences.append(current)
                                    current = ""
                            
                            sentence_buffer = current
                            for s in sentences:
                                s = s.strip()
                                if s:
                                    event = await _sse_event_generator(
                                        "message",
                                        {"content": s, "type": "text"}
                                    )
                                    logger.info(f"[DEBUG] 发送文本事件: {s[:50]}...")
                                    yield event
                
                # 发送剩余内容
                if sentence_buffer.strip():
                    event = await _sse_event_generator(
                        "message",
                        {"content": sentence_buffer.strip(), "type": "text"}
                    )
                    logger.info(f"[DEBUG] 发送剩余文本: {sentence_buffer.strip()[:50]}...")
                    yield event
                
                event = await _sse_event_generator(
                    "message_end",
                    {
                        "conversation_id": current_conversation_id,
                        "usage": {}
                    }
                )
                logger.info("[DEBUG] 发送 message_end 事件")
                yield event
            
            # 任务3：处理 TTS
            async def process_tts():
                logger.info("[DEBUG] 开始处理 TTS")
                audio_count = 0
                
                try:
                    # 创建文本流生成器
                    async def text_stream_for_tts():
                        total_tts_len = 0
                        tts_chunk_idx = 0
                        while True:
                            text = await tts_queue.get()
                            if text is None:  # 结束标记
                                logger.info(f"[DEBUG] TTS 收到结束标记, 总文本长度={total_tts_len}")
                                break
                            tts_chunk_idx += 1
                            total_tts_len += len(text)
                            logger.info(f"[DEBUG] TTS 收到文本块 #{tts_chunk_idx}: {text[:50]}... (len={len(text)})")
                            yield text
                    
                    # 启动 TTS
                    audio_stream = tts_service.stream_text_to_audio(text_stream_for_tts())
                    
                    # 输出音频
                    async for audio_chunk in audio_stream:
                        if not audio_chunk:
                            logger.warning("[WARN] 收到空 audio_chunk，跳过")
                            continue
                        audio_count += 1
                        audio_len = len(audio_chunk)
                        audio_base64 = base64.b64encode(audio_chunk).decode('utf-8')
                        event = await _sse_event_generator(
                            "audio",
                            {
                                "content": audio_base64,
                                "type": "audio",
                                # 这里传输的是阿里云返回的裸 PCM 数据
                                "format": "pcm",
                                "sample_rate": 16000
                            }
                        )
                        logger.info(f"[DEBUG] 发送音频块 #{audio_count}, raw_size={audio_len}, base64_len={len(audio_base64)}")
                        yield event
                except Exception as e:
                    logger.error(f"[ERROR] TTS 处理失败: {e}")
                    # TTS 失败不影响文本输出，只记录错误
                    # 发送一个音频错误事件通知前端
                    yield await _sse_event_generator(
                        "audio_error",
                        {"error": str(e), "message": "语音合成失败，但文本显示正常"}
                    )
            
            # 并发执行
            logger.info("[DEBUG] 启动并发任务")
            read_task = asyncio.create_task(read_and_broadcast())
            
            # 创建输出队列
            output_queue = asyncio.Queue()
            
            # 启动文本和音频处理任务
            async def text_output_wrapper():
                logger.info("[DEBUG] 启动文本输出包装器")
                async for event in process_text_output():
                    await output_queue.put(event)
                await output_queue.put({"event": "text_done"})
                logger.info("[DEBUG] 文本输出包装器完成")
            
            async def audio_output_wrapper():
                logger.info("[DEBUG] 启动音频输出包装器")
                async for event in process_tts():
                    await output_queue.put(event)
                await output_queue.put({"event": "audio_done"})
                logger.info("[DEBUG] 音频输出包装器完成")
            
            text_output_task = asyncio.create_task(text_output_wrapper())
            audio_output_task = asyncio.create_task(audio_output_wrapper())
            
            # 等待读取完成
            await read_task
            
            # 等待输出完成
            text_done = False
            audio_done = False
            output_count = 0
            
            while not text_done or not audio_done:
                event = await output_queue.get()
                output_count += 1
                logger.info(f"[DEBUG] 输出事件 #{output_count}: {event.get('event')}")
                
                if event.get("event") == "text_done":
                    text_done = True
                    logger.info("[DEBUG] 文本输出完成")
                elif event.get("event") == "audio_done":
                    audio_done = True
                    logger.info("[DEBUG] 音频输出完成")
                else:
                    yield event
            
            await text_output_task
            await audio_output_task
            
        else:
            logger.info("[DEBUG] 禁用语音模式，只返回文本")
            
            # 只返回文本
            chunk_count = 0
            async for chunk in client.chatFlowStreaming(
                request,
                conversation_id=current_conversation_id
            ):
                chunk_count += 1
                event = chunk.get('event')
                logger.info(f"[DEBUG] 收到 Dify chunk #{chunk_count}: event={event}")
                
                if event == 'message':
                    answer = chunk.get('answer', '')
                    current_conversation_id = chunk.get(
                        'conversation_id',
                        current_conversation_id
                    )
                    logger.info(f"[DEBUG] 发送文本: {answer[:50]}...")
                    
                    yield await _sse_event_generator(
                        "message",
                        {"content": answer, "type": "text"}
                    )
                
                elif event == 'message_end':
                    metadata = chunk.get('metadata', {})
                    usage = metadata.get('usage', {})
                    current_conversation_id = chunk.get(
                        'conversation_id',
                        current_conversation_id
                    )
                    logger.info(f"[DEBUG] message_end: conversation_id={current_conversation_id}")
                    
                    # 保存对话到数据库
                    if current_conversation_id:
                        db_conv = await DifyConversation.get_or_none(
                            conversation_id=current_conversation_id
                        )
                        if not db_conv:
                            await DifyConversation.create(
                                user_id=user_id,
                                conversation_id=current_conversation_id,
                                title=query[:50] if query else "",
                                app_type=DifyAppType.CHAT
                            )
                            logger.info(f"[DEBUG] 创建对话记录: {current_conversation_id}")
                    
                    yield await _sse_event_generator(
                        "message_end",
                        {
                            "conversation_id": current_conversation_id,
                            "usage": usage
                        }
                    )
        
        # 结束事件
        event = await _sse_event_generator(
            "done",
            {
                "status": "finished",
                "conversation_id": current_conversation_id
            }
        )
        logger.info("[DEBUG] 发送 done 事件")
        yield event
        
    except Exception as e:
        logger.error(f"[ERROR] 处理请求时发生错误: {e}", exc_info=True)
        yield await _sse_event_generator(
            "error",
            {"error": str(e)}
        )
    finally:
        logger.info("[DEBUG] 清理资源")
        await client.close()
        
        if tts_service:
            await tts_service.stop()

@router.post("/dify/chat-with-voice", summary="流式对话+语音")
async def chat_with_voice(
    req: DifyChatRequest,
    enable_voice: bool = True,
    user: User = Depends(get_current_user)
):
    """
    SSE 流式返回，同时返回文本和音频
    
    事件类型:
    - message: 文本内容
    - audio: 音频内容 (base64 编码)
    - message_end: 消息结束
    - done: 完成
    - error: 错误
    
    前端使用示例:
    ```javascript
    const eventSource = new EventSource('/dify/chat-with-voice?enable_voice=true');
    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'text') {
            console.log('文本:', data.content);
            displayText(data.content);
        } else if (data.type === 'audio') {
            const audioData = base64ToArrayBuffer(data.content);
            playAudio(audioData);
        }
    };
    ```
    """
    logger.info(f"[DEBUG] 收到请求: query={req.query}, enable_voice={enable_voice}, user_id={user.id}")
    
    api_key = None
    
    if req.api_key_id:
        logger.info(f"[DEBUG] 使用指定的 API key: {req.api_key_id}")
        api_key_obj = await DifyApiKey.get_or_none(id=req.api_key_id)
        if not api_key_obj:
            logger.error(f"[ERROR] API key not found: {req.api_key_id}")
            raise HTTPException(
                status_code=404,
                detail="API key not found"
            )
        if not api_key_obj.is_active:
            logger.error(f"[ERROR] API key is not active: {req.api_key_id}")
            raise HTTPException(
                status_code=400,
                detail="API key is not active"
            )
        api_key = api_key_obj.api_key
    else:
        logger.info("[DEBUG] 使用默认的活跃 API key")
        api_key_obj = await DifyApiKey.filter(is_active=True).first()
        if not api_key_obj:
            logger.error("[ERROR] No active API key found")
            raise HTTPException(
                status_code=404,
                detail="No active API key found"
            )
        api_key = api_key_obj.api_key
    
    logger.info(f"[DEBUG] 使用 API key: {api_key}")
    
    return EventSourceResponse(
        _stream_chat_with_voice(
            user_id=user.id,
            query=req.query,
            inputs=req.inputs,
            conversation_id=req.conversation_id,
            files=req.files,
            api_key=api_key,
            enable_voice=enable_voice
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
