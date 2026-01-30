# ---------- dependencies ----------
import asyncio
import json
from typing import List, Any, Dict
from fastapi.responses import StreamingResponse
from fastapi import APIRouter, Depends, HTTPException
from sse_starlette.sse import EventSourceResponse
from src.Pojo import User
from src.Router.userRouter import get_current_user
from src.Mysql.chatModelSql  import ChatSession, ChatMessage, MessageRole
from src.Pojo.ChatModel import SessionCreate, MessageCreate, SessionOut, ChatRequest  # 你已有的 pydantic
from src.Utils.llmInterface.llmFactory import LLMBuilder

router = APIRouter()

PUNCTUATION = {'，', '。', '！', '？', '\n', '.', ',', '!', '?'}

# 通用提取 chunk 中文本内容，兼容 OpenAI自定义格式
def _extract_text_from_chunk(chunk: Any) -> str:
    if chunk is None:
        return ""
    if isinstance(chunk, str):
        return chunk
    if isinstance(chunk, bytes):
        try:
            return chunk.decode("utf-8", errors="ignore")
        except:
            return str(chunk)
    if isinstance(chunk, dict):
        for key in ("text", "content", "delta", "message"):
            if key in chunk:
                return _extract_text_from_chunk(chunk[key])
        if "choices" in chunk and isinstance(chunk["choices"], list):
            result = []
            for c in chunk["choices"]:
                if isinstance(c, dict):
                    result.append(_extract_text_from_chunk(c.get("delta") or c.get("message") or c.get("text")))
            return "".join(result)
        try:
            return json.dumps(chunk, ensure_ascii=False)
        except:
            return str(chunk)
    return str(chunk)

# 同步生成器包装为异步生成器
async def _wrap_sync_gen(sync_gen):
    for item in sync_gen:
        yield item

# 包装并创建生成器
async def stream_reply(session_id: int, query: str, config: dict, history: List[Dict]):
    # 初始化 KimiChat
    builder = LLMBuilder()
    builder.with_provider("kimi-k2-turbo-preview", config)
    kimi = builder.build()
    #记录用户消息（失败不影响主逻辑）
    try:
        await ChatMessage.create(
            session_id=session_id,
            role=MessageRole.USER,
            content={"text": query, "type": "user_input"},
            token_in=0,
            token_out=0,
        )
    except:
        pass
    # 获取生成器和新历史
    gen = await kimi.chatFlow(history, stream = True)
    # 适配同步 / 异步生成器
    if hasattr(gen, "__aiter__"):
        async_gen = gen
    elif hasattr(gen, "__iter__"):
        async_gen = _wrap_sync_gen(gen)
    else:
        async def single():
            yield gen
        async_gen = single()
    message_buffer = []
    sentence_buffer = ""
    try:
        async for raw_chunk in async_gen:
            text = _extract_text_from_chunk(raw_chunk)
            if not text:
                continue
            message_buffer.append(text)
            sentence_buffer += text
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
                            yield {
                                "event": "message",
                                "data": json.dumps({"content": s, "type": "text"}, ensure_ascii=False)
                            }
                    break
    except asyncio.CancelledError:
        raise
    except Exception as e:
        yield {
            "event": "error",
            "data": json.dumps({"error": str(e)}, ensure_ascii=False)
        }
    finally:
        if hasattr(async_gen, "aclose"):
            try:
                await async_gen.aclose()
            except:
                pass
    if sentence_buffer.strip():
        yield {
            "event": "message",
            "data": json.dumps({"content": sentence_buffer, "type": "text"}, ensure_ascii=False)
        }
    # 保存完整 assistant 回复
    full_text = "".join(message_buffer)
    try:
        await ChatMessage.create(
            session_id=session_id,
            role=MessageRole.ASSISTANT,
            content={"text": full_text, "type": "assistant_reply"},
            token_in=0,
            token_out=0,
        )
    except:
        pass
    # 结束事件
    yield {
        "event": "done",
        "data": json.dumps({"status": "finished"}, ensure_ascii=False)
    }

@router.post("/chat", summary="流式对话")
async def chat(req: ChatRequest):
    """
    SSE 流式返回，event=message
    """
    session = await ChatSession.get_or_none(id=req.session_id)
    if not session:
        raise HTTPException(404, "session not found")
    # 把从数据库读的历史拼成 List[dict]
    history = [
        {"role": m.role.value, "content": m.content["text"]}
        async for m in ChatMessage.filter(session_id=req.session_id).order_by("created_at")
    ]
    history.append({"role": "user", "content": req.message.content.text})
    config = {
        'api_key': "sk-j8quLgvjg0iMarCYt3xPUJcNsQVMqgOkLsMMS7VoJTPIkw7m",
        'base_url': "https://api.moonshot.cn/v1"
    }
    return EventSourceResponse(
        stream_reply(
            session_id=req.session_id,
            query=req.message.content.text,
            config=config,
            history=history
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

# 创建会话
@router.post("/sessions", response_model=SessionOut)
async def create_session(
    body: SessionCreate,
    user: User = Depends(get_current_user)  # ← 复用现成的依赖
):
    session = await ChatSession.create(
        user_id=user.id,           # 外键直接绑当前登录用户
        title=body.title,
        model_name=body.model_name,
        temperature=body.temperature,
        top_p=body.top_p,
        max_tokens=body.max_tokens,
    )
    return SessionOut.model_validate(session)

