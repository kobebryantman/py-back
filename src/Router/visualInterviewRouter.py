from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from datetime import datetime, timedelta

from ..Mysql.interviewScheduleSql import InterviewSchedule, InterviewScheduleStatus
from ..Mysql.interviewHistorySql import InterviewHistory
from ..Mysql.userSql import User
from ..Pojo.VisualInterview import (
    ScheduleCreateRequest, ScheduleResponse, EvaluateRequest,
    HistoryResponse, StatsResponse
)
from ..Utils.jwt import get_current_user
from ..Mysql.roomSql import Room, RoomType, RoomParticipant, ParticipantRole

router = APIRouter()

EXPIRED_HOURS = 1  # 超过预定时间1小时未开始，自动删除

# 1. 创建面试日程
@router.post("/visual-interview/schedule", response_model=ScheduleResponse)
async def create_schedule(request: ScheduleCreateRequest, current_user: User = Depends(get_current_user)):
    # 自动生成 Room
    room_id = await Room.generate_unique_room_id()
    # 创建房间 (状态为 WAITING)
    room = await Room.create(
        room_id=room_id,
        title=f"{request.position}面试 - {request.candidate_name}",
        description=f"面试官: {current_user.username}",
        host_id=current_user.id,
        room_type=RoomType.INTERVIEW.value,
        max_participants=2,
        mediasoup_room_id=f"room_{room_id}",
        status="waiting"
    )
    await RoomParticipant.create(
        room=room,
        user_id=current_user.id,
        role=ParticipantRole.INTERVIEWER.value,
        is_online=True
    )

    schedule = await InterviewSchedule.create(
        interviewer_id=current_user.id,
        interviewee_id=request.interviewee_id,
        candidate_name=request.candidate_name,
        position=request.position,
        start_time=request.start_time,
        duration=request.duration,
        room_id=room_id,
        status=InterviewScheduleStatus.SCHEDULED.value
    )

    return ScheduleResponse(
        id=schedule.id,
        candidate_name=schedule.candidate_name,
        position=schedule.position,
        start_time=schedule.start_time,
        status=schedule.status,
        room_id=room_id,
        interviewer_name=current_user.username
    )

# 2. 获取面试日程列表 (Dashboard -> Upcoming Meetings)
@router.get("/visual-interview/schedule/list", response_model=List[ScheduleResponse])
async def list_schedules(current_user: User = Depends(get_current_user)):
    # 清理过期日程：预定时间超过1小时未开始的，自动删除
    now = datetime.now()
    expired_cutoff = now - timedelta(hours=EXPIRED_HOURS)

    # 查找所有未开始的日程
    all_pending = await InterviewSchedule.filter(
        status__in=[InterviewScheduleStatus.SCHEDULED.value, "waiting"]
    ).all()

    for schedule in all_pending:
        if schedule.start_time:
            # 统一为无时区的时间比较
            schedule_time = schedule.start_time.replace(tzinfo=None) if schedule.start_time.tzinfo else schedule.start_time
            if schedule_time < expired_cutoff:
                # 删除关联的房间和参与者
                if schedule.room_id:
                    room = await Room.filter(room_id=schedule.room_id).first()
                    if room:
                        await RoomParticipant.filter(room=room).delete()
                        await room.delete()
                # 删除日程
                await schedule.delete()

    # 查询当前用户的面试日程（作为面试官）
    schedules = await InterviewSchedule.filter(
        interviewer_id=current_user.id,
        status__in=[InterviewScheduleStatus.SCHEDULED.value, "waiting"]
    ).order_by("start_time").all()

    # 也可以加上作为面试者的查询
    if current_user.id:
        interviewee_schedules = await InterviewSchedule.filter(
            interviewee_id=current_user.id,
             status__in=[InterviewScheduleStatus.SCHEDULED.value, "waiting"]
        ).order_by("start_time").all()
        schedules.extend(interviewee_schedules)

    # 去重并按时间排序
    unique_schedules = {s.id: s for s in schedules}.values()
    sorted_schedules = sorted(unique_schedules, key=lambda x: x.start_time)

    result = []
    for s in sorted_schedules:
        interviewer = await User.filter(id=s.interviewer_id).first()
        result.append(ScheduleResponse(
            id=s.id,
            candidate_name=s.candidate_name,
            position=s.position,
            start_time=s.start_time,
            status=s.status,
            room_id=s.room_id,
            interviewer_name=interviewer.username if interviewer else "Unknown"
        ))
    return result

# 3. 提交面试评价 (生成历史记录)
@router.post("/visual-interview/evaluate")
async def evaluate_interview(request: EvaluateRequest, current_user: User = Depends(get_current_user)):
    schedule = await InterviewSchedule.filter(id=request.schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    
    if schedule.interviewer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only interviewer can evaluate")
        
    # 创建历史记录
    history = await InterviewHistory.create(
        schedule_id=schedule.id,
        interviewer_id=current_user.id,
        interviewee_id=schedule.interviewee_id,
        position_title=request.position_title or schedule.position,
        candidate_name=request.candidate_name or schedule.candidate_name,
        score=request.score,
        result=request.result,
        evaluation_tags=request.tags,
        comments=request.comments,
        start_time=schedule.start_time, # 简单起见使用预约时间
        end_time=datetime.now()
    )
    
    # 更新日程状态
    schedule.status = InterviewScheduleStatus.COMPLETED.value
    await schedule.save()
    
    # 如果关联了 Room，也可以更新 Room 状态
    if schedule.room_id:
        room = await Room.filter(room_id=schedule.room_id).first()
        if room:
            room.status = "ended"
            room.ended_at = datetime.now()
            await room.save()
            
    return {"success": True, "history_id": history.id}

# 4. 获取历史记录列表 (Dashboard -> History)
@router.get("/visual-interview/history/list", response_model=List[HistoryResponse])
async def list_history(current_user: User = Depends(get_current_user)):
    try:
        # 作为面试官的历史
        histories = await InterviewHistory.filter(interviewer_id=current_user.id).order_by("-created_at").all()

        result = []
        for h in histories:
            is_reviewed = h.score is not None and h.score > 0
            result.append({
                "id": h.id,
                "candidate_name": h.candidate_name or "Unknown",
                "position": h.position_title or "Unknown",
                "score": float(h.score or 0),
                "result": h.result or "pending",
                "tags": h.evaluation_tags if isinstance(h.evaluation_tags, list) else [],
                "date": h.created_at,
                "summary": h.comments,
                "reviewed": is_reviewed
            })
        return result
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Failed to list history: {str(e)}")

# 5. 获取统计数据 (Dashboard -> Stats)
@router.get("/visual-interview/stats", response_model=StatsResponse)
async def get_stats(current_user: User = Depends(get_current_user)):
    # 待筛选/待面试 (Scheduled)
    pending_count = await InterviewSchedule.filter(
        interviewer_id=current_user.id,
        status=InterviewScheduleStatus.SCHEDULED.value
    ).count()
    
    # 总面试数 (Completed)
    total_interviews = await InterviewHistory.filter(interviewer_id=current_user.id).count()
    
    # 通过率
    pass_count = await InterviewHistory.filter(
        interviewer_id=current_user.id,
        result="pass"
    ).count()
    
    pass_rate = 0.0
    if total_interviews > 0:
        pass_rate = round((pass_count / total_interviews) * 100, 1)
        
    return StatsResponse(
        pending_count=pending_count,
        pass_rate=pass_rate,
        total_interviews=total_interviews
    )
