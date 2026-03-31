import json
from fastapi import APIRouter, Depends, HTTPException, Body
from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel

from src.Mysql.interviewRecordSql import InterviewRecord
from src.Mysql.interviewScoreSql import InterviewScore
from src.Mysql.difySql import DifyConversation, DifyApiKey, DifyAppType
from src.Router.userRouter import get_current_user
from src.Mysql.userSql import User
from src.Utils.difyTools.difyClient import difyChat

router = APIRouter()

class DifyConfig:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or "app-vhB816muxD6cyAhpL5mf9OEK"
        self.base_url = "http://localhost/v1"

class InterviewReviewUpdate(BaseModel):
    totalScore: float
    fieldScores: Dict[str, float]
    evaluationComments: str

class InterviewEvaluationRequest(BaseModel):
    workflow_id: Optional[str] = None
    api_key_id: Optional[int] = 3
    timeout: int = 300

@router.get("/interview/records", response_model=List[Dict[str, Any]])
async def get_interview_records(current_user: User = Depends(get_current_user)):
    """
    获取用户的面试记录列表
    """
    records = await InterviewRecord.filter(user_id=current_user.id).order_by("-created_at").all()
    
    result = []
    for record in records:
        # 获取对话标题作为职位/主题
        position = "未知岗位"
        if record.conversation:
            conv = await DifyConversation.get_or_none(conversation_id=record.conversation)
            if conv and conv.title:
                position = conv.title
        
        # 获取评分详情
        score_detail = {}
        feedback_text = None
        score_record = await InterviewScore.get_or_none(interview_id=record.id)
        if score_record:
            score_detail = {
                "技术能力": score_record.technical_score or 0,
                "沟通能力": score_record.communication_score or 0,
                "解决问题能力": score_record.logic_score or 0,
                "情绪": score_record.emotion_score or 0,
                "视频表现": score_record.video_expression_score or 0,
                "语音清晰度": score_record.audio_clarity_score or 0
            }
            feedback_text = score_record.feedback_text
            # Merge extra fields if any
            if score_record.extra:
                if isinstance(score_record.extra, dict):
                    score_detail.update(score_record.extra)
        
        result.append({
            "id": record.id,
            "date": record.created_at.strftime("%Y-%m-%d"),
            "position": position,
            "jobId": record.job_id,
            "totalScore": record.total_score or 0,
            "fieldScores": score_detail,
            "conversation_id": record.conversation,
            "conversationId": record.conversation,
            "startTime": record.start_time,
            "endTime": record.end_time,
            "feedback": feedback_text
        })
        
    return result

@router.post("/interview/records", response_model=Dict[str, Any])
async def create_interview_record(
    record_data: dict = Body(...),
    current_user: User = Depends(get_current_user)
):
    """
    创建面试记录
    """
    job_id = record_data.get("job_id")
    conversation = record_data.get("conversation")
    start_time = record_data.get("start_time")
    end_time = record_data.get("end_time")

    new_record = await InterviewRecord.create(
        user_id=current_user.id,
        job_id=job_id,
        conversation=conversation,
        start_time=datetime.fromisoformat(start_time) if start_time else None,
        end_time=datetime.fromisoformat(end_time) if end_time else None,
        status="completed"
    )

    return {
        "id": new_record.id,
        "status": "created",
        "message": "面试记录创建成功"
    }

@router.get("/interview/records/{record_id}", response_model=Dict[str, Any])
async def get_interview_record_detail(
    record_id: int, 
    current_user: User = Depends(get_current_user)
):
    """
    获取单条面试记录详情
    """
    record = await InterviewRecord.get_or_none(id=record_id, user_id=current_user.id)
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
        
    # 获取对话标题
    position = "未知岗位"
    if record.conversation:
        conv = await DifyConversation.get_or_none(conversation_id=record.conversation)
        if conv and conv.title:
            position = conv.title
            
    # 获取评分详情
    score_record = await InterviewScore.get_or_none(interview_id=record.id)
    score_detail = {}
    feedback_text = None
    if score_record:
        score_detail = {
            "技术能力": score_record.technical_score or 0,
            "沟通能力": score_record.communication_score or 0,
            "解决问题能力": score_record.logic_score or 0,
            "情绪": score_record.emotion_score or 0,
            "视频表现": score_record.video_expression_score or 0,
            "语音清晰度": score_record.audio_clarity_score or 0
        }
        feedback_text = score_record.feedback_text
        # Merge extra fields if any
        if score_record.extra:
            if isinstance(score_record.extra, dict):
                score_detail.update(score_record.extra)
        
    return {
        "id": record.id,
        "date": record.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "position": position,
        "jobId": record.job_id,
        "totalScore": record.total_score or 0,
        "fieldScores": score_detail,
        "feedback": feedback_text,
        "conversation_id": record.conversation,
        "startTime": record.start_time,
        "endTime": record.end_time
    }

@router.post("/interview/records/{record_id}/review")
async def review_interview_record(
    record_id: int,
    review: InterviewReviewUpdate,
    current_user: User = Depends(get_current_user)
):
    """
    提交面试评价
    """
    record = await InterviewRecord.get_or_none(id=record_id, user_id=current_user.id)
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")

    record.total_score = review.totalScore
    await record.save()

    score_record = await InterviewScore.get_or_none(interview_id=record.id)
    if not score_record:
        score_record = await InterviewScore.create(
            interview_id=record.id,
            user_id=current_user.id
        )

    # Update scores based on field names
    scores = review.fieldScores
    score_record.technical_score = scores.get("技术能力", scores.get("技术", 0))
    score_record.communication_score = scores.get("沟通能力", scores.get("沟通", 0))
    score_record.logic_score = scores.get("解决问题能力", scores.get("逻辑", 0))
    score_record.feedback_text = review.evaluationComments
    
    # Store extra fields in extra JSON column
    extra_fields = {}
    for key, value in scores.items():
        if key not in ["技术能力", "技术", "沟通能力", "沟通", "解决问题能力", "逻辑"]:
            extra_fields[key] = value
            
    if extra_fields:
        score_record.extra = extra_fields

    await score_record.save()

    return {"status": "success"}

@router.post("/interview/records/{record_id}/evaluation")
async def generate_interview_evaluation(
    record_id: int,
    payload: InterviewEvaluationRequest,
    current_user: User = Depends(get_current_user)
):
    record = await InterviewRecord.get_or_none(id=record_id, user_id=current_user.id)
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")

    score_record = await InterviewScore.get_or_none(interview_id=record.id)
    if score_record and score_record.feedback_text:
        return {"feedback": score_record.feedback_text, "generated": False}

    if not record.conversation:
        raise HTTPException(status_code=400, detail="缺少对话记录")

    chat_api_key = None
    workflow_api_key = None

    chat_key_obj = await DifyApiKey.get_or_none(id=2)
    if not chat_key_obj:
        raise HTTPException(status_code=404, detail="Chat API key not found")
    if not chat_key_obj.is_active:
        raise HTTPException(status_code=400, detail="Chat API key is not active")
    chat_api_key = chat_key_obj.api_key

    workflow_key_obj = await DifyApiKey.get_or_none(id=3)
    if not workflow_key_obj:
        raise HTTPException(status_code=404, detail="Workflow API key not found")
    if not workflow_key_obj.is_active:
        raise HTTPException(status_code=400, detail="Workflow API key is not active")
    workflow_api_key = workflow_key_obj.api_key

    chat_client = difyChat(DifyConfig(chat_api_key))
    try:
        from src.Utils.difyTools.apiType import requestMessageType, responseModeType, conversationRequestMessageType

        conv_request = conversationRequestMessageType(
            session_id=record.conversation,
            user=str(current_user.id)
        )
        messages = await chat_client.getConversationMessages(conv_request, limit=100)
        message_items = []
        if isinstance(messages, dict):
            message_items = messages.get("data") or []
        elif isinstance(messages, list):
            message_items = messages

        lines = []
        for item in message_items:
            if not isinstance(item, dict):
                continue
            user_text = item.get("query") or item.get("message") or item.get("content") or (item.get("inputs") or {}).get("query") or ""
            ai_text = item.get("answer") or item.get("output") or item.get("result") or ""
            if user_text:
                lines.append(f"用户: {user_text}")
            if ai_text:
                lines.append(f"AI: {ai_text}")
        transcript = "\n".join(lines)
    finally:
        await chat_client.close()

    workflow_client = difyChat(DifyConfig(workflow_api_key))
    try:
        from src.Utils.difyTools.apiType import requestMessageType, responseModeType

        workflow_request = requestMessageType(
            input={"all_analysis": transcript},
            response_mode=responseModeType.BLOCKING,
            user=str(current_user.id)
        )
        result = await workflow_client.workFlow(
            workflow_request,
            workflow_id=payload.workflow_id,
            timeout=payload.timeout
        )
    finally:
        await workflow_client.close()

    feedback_text = ""
    if isinstance(result, dict):
        if isinstance(result.get("result"), str):
            feedback_text = result.get("result") or ""
        elif isinstance(result.get("data"), dict):
            outputs = result["data"].get("outputs")
            if isinstance(outputs, str):
                feedback_text = outputs
            elif isinstance(outputs, dict):
                for value in outputs.values():
                    if isinstance(value, str):
                        feedback_text = value
                        break
                if not feedback_text:
                    feedback_text = json.dumps(outputs, ensure_ascii=False)

    if not score_record:
        score_record = await InterviewScore.create(
            interview_id=record.id,
            user_id=current_user.id
        )
    score_record.feedback_text = feedback_text
    await score_record.save()

    return {"feedback": feedback_text, "generated": True}
