import json
import logging
from datetime import datetime
from typing import AsyncGenerator, Dict, Any, Optional
from ..Mysql.userSql import User
from src.Utils.jwt import get_current_user
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

from src.Pojo.Dify import (
    DifyChatRequest,
    DifyConversationCreate,
    DifyConversationListOut,
    DifyConversationOut,
    DifyErrorResponse,
    DifySSEEvent,
    DifyWorkflowRequest
)
from src.Mysql.difySql import DifyAppType, DifyConversation, DifyApiKey
from src.Mysql.interviewRecordSql import InterviewRecord
from src.Utils.difyTools.difyClient import difyChat

router = APIRouter()
logger = logging.getLogger(__name__)


class DifyConfig:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or "app-vhB816muxD6cyAhpL5mf9OEK"
        self.base_url = "http://localhost/v1"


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


async def _stream_chat_reply(
    user_id: int,
    query: str,
    inputs: Dict[str, str],
    conversation_id: Optional[str],
    files: list,
    api_key: Optional[str] = None
) -> AsyncGenerator[Dict[str, str], None]:
    config = DifyConfig(api_key)
    client = difyChat(config)
    current_conversation_id = conversation_id
    dify_files = _build_dify_files(files)
    record_written = False

    try:
        from src.Utils.difyTools.apiType import requestMessageType, responseModeType

        request = requestMessageType(
            input=inputs,
            query=query,
            response_mode=responseModeType.STREAMING,
            user=str(user_id)
        )

        async for chunk in client.chatFlowStreaming(
            request,
            conversation_id=current_conversation_id,
            files=dify_files
        ):
            event = chunk.get('event')

            if event == 'message':
                answer = chunk.get('answer', '')
                current_conversation_id = chunk.get(
                    'conversation_id',
                    current_conversation_id
                )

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
                
                if current_conversation_id:
                    try:
                        record = await InterviewRecord.get_or_none(
                            conversation=current_conversation_id,
                            user_id=user_id
                        )
                        if not record:
                            record = await InterviewRecord.create(
                                user_id=user_id,
                                conversation=current_conversation_id,
                                start_time=datetime.now(),
                                status="completed"
                            )
                            record_written = True
                        else:
                            record_written = True
                    except Exception:
                        pass
                
                yield await _sse_event_generator(
                    "message_end",
                    {
                        "conversation_id": current_conversation_id,
                        "usage": usage
                    }
                )

            elif event == 'workflow_started':
                yield await _sse_event_generator(
                    "workflow_started",
                    {"data": chunk.get('data', {})}
                )

            elif event == 'workflow_finished':
                yield await _sse_event_generator(
                    "workflow_finished",
                    {"data": chunk.get('data', {})}
                )

            elif event == 'node_started':
                yield await _sse_event_generator(
                    "node_started",
                    {"data": chunk.get('data', {})}
                )

            elif event == 'node_finished':
                yield await _sse_event_generator(
                    "node_finished",
                    {"data": chunk.get('data', {})}
                )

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
        
        if current_conversation_id and not record_written:
            try:
                record = await InterviewRecord.get_or_none(
                    conversation=current_conversation_id,
                    user_id=user_id
                )
                if not record:
                    record = await InterviewRecord.create(
                        user_id=user_id,
                        conversation=current_conversation_id,
                        start_time=datetime.now(),
                        status="completed"
                    )
            except Exception:
                pass

        yield await _sse_event_generator(
            "done",
            {
                "status": "finished",
                "conversation_id": current_conversation_id
            }
        )

    except Exception as e:
        yield await _sse_event_generator(
            "error",
            {"error": str(e)}
        )

    finally:
        await client.close()


async def _stream_workflow_reply(
    user_id: int,
    inputs: Dict[str, str],
    workflow_id: Optional[str],
    timeout: int,
    api_key: Optional[str] = None
) -> AsyncGenerator[Dict[str, str], None]:
    client = difyChat(DifyConfig(api_key))

    try:
        from src.Utils.difyTools.apiType import requestMessageType, responseModeType

        request = requestMessageType(
            input=inputs,
            response_mode=responseModeType.STREAMING,
            user=str(user_id)
        )

        async for chunk in client.workFlowStreaming(
            request,
            workflow_id=workflow_id,
            timeout=timeout
        ):
            event = chunk.get('event')

            if event == 'workflow_started':
                yield await _sse_event_generator(
                    "workflow_started",
                    {"data": chunk.get('data', {})}
                )

            elif event == 'workflow_finished':
                yield await _sse_event_generator(
                    "workflow_finished",
                    {"data": chunk.get('data', {})}
                )

            elif event == 'node_started':
                yield await _sse_event_generator(
                    "node_started",
                    {"data": chunk.get('data', {})}
                )

            elif event == 'node_finished':
                yield await _sse_event_generator(
                    "node_finished",
                    {"data": chunk.get('data', {})}
                )

            elif event == 'text_chunk':
                text = chunk.get('data', {}).get('text', '')
                yield await _sse_event_generator(
                    "text_chunk",
                    {"text": text}
                )

        yield await _sse_event_generator(
            "done",
            {"status": "finished"}
        )

    except Exception as e:
        yield await _sse_event_generator(
            "error",
            {"error": str(e)}
        )

    finally:
        await client.close()


@router.post("/dify/chat", summary="流式对话")
async def chat_streaming(
    req: DifyChatRequest,
    user: User = Depends(get_current_user)
):
    api_key = None
    
    if req.api_key_id:
        api_key_obj = await DifyApiKey.get_or_none(id=req.api_key_id)
        if not api_key_obj:
            raise HTTPException(
                status_code=404,
                detail="API key not found"
            )
        if not api_key_obj.is_active:
            raise HTTPException(
                status_code=400,
                detail="API key is not active"
            )
        api_key = api_key_obj.api_key
    else:
        api_key_obj = await DifyApiKey.filter(is_active=True).first()
        if not api_key_obj:
            raise HTTPException(
                status_code=404,
                detail="No active API key found"
            )
        api_key = api_key_obj.api_key
    
    return EventSourceResponse(
        _stream_chat_reply(
            user_id=user.id,
            query=req.query,
            inputs=req.inputs,
            conversation_id=req.conversation_id,
            files=req.files,
            api_key=api_key
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/dify/chat/blocking", summary="同步对话")
async def chat_blocking(
    req: DifyChatRequest,
    user: User = Depends(get_current_user)
):
    api_key = None
    
    if req.api_key_id:
        api_key_obj = await DifyApiKey.get_or_none(id=req.api_key_id)
        if not api_key_obj:
            raise HTTPException(
                status_code=404,
                detail="API key not found"
            )
        if not api_key_obj.is_active:
            raise HTTPException(
                status_code=400,
                detail="API key is not active"
            )
        api_key = api_key_obj.api_key
    else:
        api_key_obj = await DifyApiKey.filter(is_active=True).first()
        if not api_key_obj:
            raise HTTPException(
                status_code=404,
                detail="No active API key found"
            )
        api_key = api_key_obj.api_key
    
    config = DifyConfig(api_key)
    client = difyChat(config)
    current_conversation_id = req.conversation_id
    dify_files = _build_dify_files(req.files)

    try:
        from src.Utils.difyTools.apiType import requestMessageType, responseModeType

        request = requestMessageType(
            input=req.inputs,
            query=req.query,
            response_mode=responseModeType.BLOCKING,
            user=str(user.id)
        )

        result = await client.chatFlow(
            request,
            conversation_id=current_conversation_id,
            files=dify_files
        )

        current_conversation_id = result.get(
            'conversation_id',
            current_conversation_id
        )
        answer = result.get('answer', '')
        message_id = result.get('message_id', '')

        if current_conversation_id:
            try:
                record = await InterviewRecord.get_or_none(
                    conversation=current_conversation_id,
                    user_id=user.id
                )
                if not record:
                    record = await InterviewRecord.create(
                        user_id=user.id,
                        conversation=current_conversation_id,
                        start_time=datetime.now(),
                        status="completed"
                    )
            except Exception:
                pass

        if current_conversation_id:
            db_conv = await DifyConversation.get_or_none(
                conversation_id=current_conversation_id
            )
            if not db_conv:
                await DifyConversation.create(
                    user_id=user.id,
                    conversation_id=current_conversation_id,
                    title=req.query[:50] if req.query else "",
                    app_type=DifyAppType.CHAT
                )

        return {
            "answer": answer,
            "conversation_id": current_conversation_id,
            "message_id": message_id,
            "metadata": result.get('metadata', {})
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        await client.close()


@router.post("/dify/workflow", summary="流式工作流")
async def workflow_streaming(
    req: DifyWorkflowRequest,
    user: User = Depends(get_current_user)
):
    api_key = None
    if req.api_key_id:
        api_key_obj = await DifyApiKey.get_or_none(id=req.api_key_id)
        if not api_key_obj:
            raise HTTPException(
                status_code=404,
                detail="API key not found"
            )
        if not api_key_obj.is_active:
            raise HTTPException(
                status_code=400,
                detail="API key is not active"
            )
        api_key = api_key_obj.api_key
    else:
        api_key_obj = await DifyApiKey.filter(is_active=True).first()
        if not api_key_obj:
            raise HTTPException(
                status_code=404,
                detail="No active API key found"
            )
        api_key = api_key_obj.api_key

    return EventSourceResponse(
        _stream_workflow_reply(
            user_id=user.id,
            inputs=req.inputs,
            workflow_id=req.workflow_id,
            timeout=req.timeout,
            api_key=api_key
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/dify/workflow/blocking", summary="同步工作流")
async def workflow_blocking(
    req: DifyWorkflowRequest,
    user: User = Depends(get_current_user)
):
    api_key = None
    if req.api_key_id:
        api_key_obj = await DifyApiKey.get_or_none(id=req.api_key_id)
        if not api_key_obj:
            raise HTTPException(
                status_code=404,
                detail="API key not found"
            )
        if not api_key_obj.is_active:
            raise HTTPException(
                status_code=400,
                detail="API key is not active"
            )
        api_key = api_key_obj.api_key
    else:
        api_key_obj = await DifyApiKey.filter(is_active=True).first()
        if not api_key_obj:
            raise HTTPException(
                status_code=404,
                detail="No active API key found"
            )
        api_key = api_key_obj.api_key

    client = difyChat(DifyConfig(api_key))

    try:
        from src.Utils.difyTools.apiType import requestMessageType, responseModeType

        request = requestMessageType(
            input=req.inputs,
            response_mode=responseModeType.BLOCKING,
            user=str(user.id)
        )

        result = await client.workFlow(
            request,
            workflow_id=req.workflow_id,
            timeout=req.timeout
        )

        return {
            "result": result.get('result', ''),
            "workflow_run_id": result.get('workflow_run_id', ''),
            "task_id": result.get('task_id', ''),
            "data": result.get('data', {}),
            "status": result.get('status', '')
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        await client.close()


@router.get(
    "/dify/conversations",
    response_model=DifyConversationListOut,
    summary="获取对话列表"
)
async def get_conversations(
    user_id: int = 1,
    app_type: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    user: User = Depends(get_current_user)
):
    query = DifyConversation.filter(user_id=user_id)

    if app_type:
        query = query.filter(app_type=app_type)

    total = await query.count()
    conversations = await query.offset(offset).limit(limit).order_by(
        "-created_at"
    )

    return DifyConversationListOut(
        total=total,
        data=[
            DifyConversationOut.model_validate(conv)
            for conv in conversations
        ]
    )


@router.get(
    "/dify/conversations/{conversation_id}/messages",
    summary="获取对话消息"
)
async def get_conversation_messages(
    conversation_id: str,
    user_id: int = 1,
    limit: int = 20,
    offset: int = 0,
    user: User = Depends(get_current_user)
):
    conv = await DifyConversation.get_or_none(
        conversation_id=conversation_id,
        user_id=user_id
    )
    if not conv:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    client = difyChat(DifyConfig())
    try:
        from src.Utils.difyTools.apiType import conversationRequestMessageType

        request = conversationRequestMessageType(
            session_id=conversation_id,
            user=str(user_id)
        )

        messages = await client.getConversationMessages(
            request,
            limit=limit,
            offset=offset
        )
        return messages

    finally:
        await client.close()


@router.get("/dify/api-keys", summary="获取所有 API Key")
async def get_api_keys(
    user: User = Depends(get_current_user)
):
    api_keys = await DifyApiKey.all()
    return {
        "total": len(api_keys),
        "data": api_keys
    }


@router.post("/dify/api-keys", summary="创建 API Key")
async def create_api_key(
    api_key: str,
    description: str = "",
    app_type: DifyAppType = DifyAppType.CHAT,
    user: User = Depends(get_current_user)
):
    existing = await DifyApiKey.filter(api_key=api_key).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail="API key already exists"
        )
    
    new_key = await DifyApiKey.create(
        api_key=api_key,
        description=description,
        app_type=app_type,
        is_active=True
    )
    return new_key


@router.put("/dify/api-keys/{key_id}", summary="更新 API Key")
async def update_api_key(
    key_id: int,
    api_key: Optional[str] = None,
    description: Optional[str] = None,
    app_type: Optional[DifyAppType] = None,
    is_active: Optional[bool] = None,
    user: User = Depends(get_current_user)
):
    key_obj = await DifyApiKey.get_or_none(id=key_id)
    if not key_obj:
        raise HTTPException(
            status_code=404,
            detail="API key not found"
        )
    
    if api_key is not None:
        key_obj.api_key = api_key
    if description is not None:
        key_obj.description = description
    if app_type is not None:
        key_obj.app_type = app_type
    if is_active is not None:
        key_obj.is_active = is_active
    
    await key_obj.save()
    return key_obj


@router.delete("/dify/api-keys/{key_id}", summary="删除 API Key")
async def delete_api_key(
    key_id: int,
    user: User = Depends(get_current_user)
):
    key_obj = await DifyApiKey.get_or_none(id=key_id)
    if not key_obj:
        raise HTTPException(
            status_code=404,
            detail="API key not found"
        )
    
    await key_obj.delete()
    return {"message": "API key deleted successfully"}
