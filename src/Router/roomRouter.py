from typing import Optional, List
from fastapi import APIRouter, HTTPException, Depends, Query, Body
from fastapi import status
import logging
from datetime import datetime
from tortoise.expressions import Q
from ..Mysql.roomSql import Room, RoomParticipant, RoomStatus, RoomType, RoomMessage, ParticipantRole as DbParticipantRole
from ..Mysql.userSql import User
from ..Mysql.interviewHistorySql import InterviewHistory
from ..Pojo.Room import (
    RoomCreateRequest, RoomJoinRequest, RoomUpdateRequest,
    RoomInfo, RoomDetail, RoomCreateResponse, RoomJoinResponse, 
    RoomListResponse, RoomParticipantInfo, RoomVerifyResponse,
    RoomStatus as RoomStatusEnum, ParticipantRole,
    ScreenShareRequest, ScreenShareResponse
)
from ..Utils.jwt import get_current_user

router = APIRouter()

# ==================== 辅助函数 ====================
# 根据房间号获取房间
async def get_room_by_room_id(room_id: str) -> Optional[Room]:
    return await Room.filter(room_id=room_id).first()

# 获取房间参与者信息列表
async def get_room_participants_info(room: Room) -> List[RoomParticipantInfo]:
    participants = await RoomParticipant.filter(room=room).all()
    result = []
    for p in participants:
        user = await User.filter(id=p.user_id).first()
        result.append(RoomParticipantInfo(
            user_id=p.user_id,
            username=user.username if user else None,
            avatar_url=user.avatar_url if user else None,
            role=ParticipantRole(p.role),
            is_online=p.is_online,
            joined_at=p.joined_at,
            peer_id=p.peer_id,
            is_screen_sharing=p.is_screen_sharing,
            has_camera=p.has_camera,
            has_microphone=p.has_microphone
        ))
    return result

# 构建房间信息响应
async def build_room_info(room: Room, current_user_id: Optional[int] = None) -> RoomInfo:
    host = await User.filter(id=room.host_id).first()  # 获取房主信息
    current_count = await RoomParticipant.filter(room=room, is_online=True).count() # 统计当前在线人数
    is_screen_sharing = room.screen_sharer_id is not None # 检查是否有人正在屏幕共享
    
    return RoomInfo(
        id=room.id,
        room_id=room.room_id,
        title=room.title,
        description=room.description,
        host_id=room.host_id,
        host_name=host.username if host else None,
        host_avatar=host.avatar_url if host else None,
        room_type=RoomType(room.room_type),
        max_participants=room.max_participants,
        status=RoomStatusEnum(room.status),
        current_participants=current_count,
        has_password=room.password is not None and len(room.password) > 0,
        created_at=room.created_at,
        started_at=room.started_at,
        ended_at=room.ended_at,
        screen_sharer_id=room.screen_sharer_id,
        screen_share_started_at=room.screen_share_started_at,
        is_screen_sharing=is_screen_sharing
    )

# 构建房间详细信息响应(包含参与者列表)
async def build_room_detail(room: Room, current_user_id: Optional[int] = None) -> RoomDetail:
    room_info = await build_room_info(room, current_user_id)
    participants = await get_room_participants_info(room)
    # 检查当前用户角色
    is_host = current_user_id == room.host_id
    is_interviewer = is_host  # 房主就是面试官
    is_interviewee = False
    my_role = None
    
    if current_user_id:
        participant = await RoomParticipant.filter(
            room=room, 
            user_id=current_user_id
        ).first()
        if participant:
            my_role = ParticipantRole(participant.role)
            is_interviewee = participant.role == ParticipantRole.INTERVIEWEE.value
            is_interviewer = participant.role == ParticipantRole.INTERVIEWER.value
    
    return RoomDetail(
        **room_info.model_dump(),
        participants=participants,
        is_host=is_host,
        is_interviewer=is_interviewer,
        is_interviewee=is_interviewee,
        my_role=my_role
    )

# ==================== API 路由 ====================
# 创建面试房间 - 当前用户成为面试官
@router.post("/room/create", response_model=RoomCreateResponse)
async def create_room(request: RoomCreateRequest, current_user: User = Depends(get_current_user)):
    try:
        # 生成唯一房间号
        room_id = await Room.generate_unique_room_id()
        # 创建房间
        room = await Room.create(
            room_id=room_id,
            title=request.title or f"{current_user.username or current_user.email}的面试间",
            description=request.description,
            host_id=current_user.id,
            room_type=RoomType.INTERVIEW.value,
            max_participants=2,  # 固定两人
            password=request.password,
            mediasoup_room_id=f"room_{room_id}"
        )
        
        # 将创建者添加为面试官
        await RoomParticipant.create(
            room=room,
            user_id=current_user.id,
            role=ParticipantRole.INTERVIEWER.value,
            is_online=True
        )
        room_detail = await build_room_detail(room, current_user.id)
        return RoomCreateResponse(
            success=True,
            message="面试房间创建成功，您是面试官",
            data=room_detail
        )
    except Exception as e:
        logging.exception("创建房间时发生未知错误")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建房间失败: {str(e)}"
        )

# 结束面试（仅面试官）
@router.delete("/room/{room_id}")
async def end_interview(
    room_id: str,
    record_data: Optional[dict] = Body(None),
    current_user: User = Depends(get_current_user)
):
    room = await get_room_by_room_id(room_id)
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="房间不存在"
        )
    if room.host_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有面试官可以结束面试"
        )

    # 获取面试者信息（在删除房间前）
    interviewee_participant = await RoomParticipant.filter(
        room=room,
        role=DbParticipantRole.INTERVIEWEE.value
    ).first()

    interviewee_user = None
    if interviewee_participant:
        interviewee_user = await User.filter(id=interviewee_participant.user_id).first()

    # 创建真实面试记录
    history_record = None
    try:
        history_record = await InterviewHistory.create(
            interviewer_id=current_user.id,
            interviewee_id=interviewee_participant.user_id if interviewee_participant else None,
            candidate_name=record_data.get("candidate_name") if record_data else (interviewee_user.username if interviewee_user else "未知面试者"),
            position_title=record_data.get("position", "面试") if record_data else (room.title or "面试"),
            start_time=room.started_at or datetime.now(),
            end_time=datetime.now(),
            result="pending"
        )
    except Exception as e:
        logging.warning(f"创建面试记录失败: {e}")

    room.status = RoomStatus.ENDED.value
    room.ended_at = datetime.now()
    await room.save()
    # 将所有参与者标记为离线
    await RoomParticipant.filter(room=room, is_online=True).update(
        is_online=False, left_at=datetime.now()
    )
    # 删除会议记录和相关数据
    # 1. 先删除所有参与者记录
    await RoomParticipant.filter(room=room).delete()
    # 2. 删除所有会议消息记录（如果有的话）
    await RoomMessage.filter(room=room).delete()
    # 3. 最后删除会议记录
    await room.delete()

    return {
        "success": True,
        "message": "面试已结束",
        "record_id": history_record.id if history_record else None
    }

@router.post("/room/join", response_model=RoomJoinResponse)
async def join_room(request: RoomJoinRequest, current_user: User = Depends(get_current_user)):
    """
    加入面试房间 - 作为面试者
    """
    # 查找房间
    room = await get_room_by_room_id(request.room_id)
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="房间不存在"
        )
    # 检查房间状态
    if room.status == RoomStatus.ENDED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="面试已结束"
        )
    # 检查密码
    if room.password and room.password != request.password:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="房间密码错误"
        )
    # 检查是否已满员（2人限制）
    current_count = await RoomParticipant.filter(room=room, is_online=True).count()
    # 检查用户是否已在房间中
    existing_participant = await RoomParticipant.filter(
        room=room, 
        user_id=current_user.id
    ).first()
    if existing_participant:
        # 如果已存在但离线，更新为在线
        if not existing_participant.is_online:
            existing_participant.is_online = True
            existing_participant.left_at = None
            await existing_participant.save()
        room_detail = await build_room_detail(room, current_user.id)
        return RoomJoinResponse(
            success=True,
            message="欢迎回到面试房间",
            data=room_detail
        )
    # 新参与者 - 检查是否已满
    if current_count >= 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="面试间已满（限2人）"
        )
    # 检查是否已经有面试者了
    existing_interviewee = await RoomParticipant.filter(
        room=room,
        role=ParticipantRole.INTERVIEWEE.value,
        is_online=True
    ).first()
    if existing_interviewee and request.role == ParticipantRole.INTERVIEWEE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该房间已有面试者"
        )
    # 添加到房间作为面试者
    await RoomParticipant.create(
        room=room,
        user_id=current_user.id,
        role=ParticipantRole.INTERVIEWEE.value,
        is_online=True
    )
    # 如果房间在等待中且人数达到2人，自动开始面试
    if room.status == RoomStatus.WAITING.value and current_count + 1 >= 2:
        room.status = RoomStatus.ACTIVE.value
        room.started_at = datetime.now()
        await room.save()
    room_detail = await build_room_detail(room, current_user.id)
    return RoomJoinResponse(
        success=True,
        message="成功加入面试，您是面试者",
        data=room_detail
    )

# 离开面试房间
@router.post("/room/leave")
async def leave_room(request: dict, current_user: User = Depends(get_current_user)):
    room_id = request.get("room_id")
    room = await get_room_by_room_id(room_id)
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="房间不存在"
        )
    participant = await RoomParticipant.filter(
        room=room,
        user_id=current_user.id,
        is_online=True
    ).first()
    
    if not participant:
        return {"success": True, "message": "您不在该房间中"}
    # 标记为离线
    participant.is_online = False
    participant.left_at = datetime.now()
    
    # 如果正在屏幕共享，停止共享
    if participant.is_screen_sharing:
        participant.is_screen_sharing = False
        participant.screen_producer_id = None
        room.screen_sharer_id = None
        room.screen_share_started_at = None
        await room.save()
    await participant.save()
    # 如果是面试官离开，结束面试
    if participant.role == ParticipantRole.INTERVIEWER.value:
        room.status = RoomStatus.ENDED.value
        room.ended_at = datetime.now()
        await room.save()
        
        # 将所有参与者标记为离线
        await RoomParticipant.filter(room=room, is_online=True).update(
            is_online=False, left_at=datetime.now()
        )
        # 删除会议记录和相关数据
        # 1. 删除所有参与者记录
        await RoomParticipant.filter(room=room).delete()
        # 2. 删除所有会议消息记录（如果有的话）
        await RoomMessage.filter(room=room).delete()
        # 3. 删除会议记录
        await room.delete()
        return {"success": True, "message": "面试已结束（面试官离开）"}
    # 检查是否还有人在线
    online_count = await RoomParticipant.filter(room=room, is_online=True).count()
    if online_count == 0 and room.status != RoomStatus.ENDED.value:
        room.status = RoomStatus.ENDED.value
        room.ended_at = datetime.now()
        await room.save()
        # 所有用户都已离开，删除会议记录和相关数据
        # 1. 删除所有参与者记录
        await RoomParticipant.filter(room=room).delete()
        # 2. 删除所有会议消息记录（如果有的话）
        await RoomMessage.filter(room=room).delete()
        # 3. 删除会议记录
        await room.delete()
        return {"success": True, "message": "会议已结束并清理"}
    return {"success": True, "message": "已离开面试房间"}

# 开始/停止屏幕共享
@router.post("/room/{room_id}/screen-share", response_model=ScreenShareResponse)
async def screen_share(room_id: str, request: ScreenShareRequest, current_user: User = Depends(get_current_user)):
    room = await get_room_by_room_id(room_id)
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="房间不存在"
        )
    
    participant = await RoomParticipant.filter(
        room=room,
        user_id=current_user.id,
        is_online=True
    ).first()
    
    if not participant:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="您不在该面试房间中"
        )
    
    if request.action == "start":
        # 检查是否有人正在共享
        if room.screen_sharer_id and room.screen_sharer_id != current_user.id:
            sharer = await User.filter(id=room.screen_sharer_id).first()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{sharer.username if sharer else '其他用户'}正在屏幕共享"
            )
        
        # 开始屏幕共享
        participant.is_screen_sharing = True
        participant.screen_producer_id = request.producer_id
        await participant.save()
        
        room.screen_sharer_id = current_user.id
        room.screen_share_started_at = datetime.now()
        await room.save()
        
        return ScreenShareResponse(
            success=True,
            message="屏幕共享已开始",
            is_sharing=True,
            screen_sharer_id=current_user.id,
            screen_sharer_name=current_user.username
        )
    
    elif request.action == "stop":
        # 停止屏幕共享
        participant.is_screen_sharing = False
        participant.screen_producer_id = None
        await participant.save()
        
        room.screen_sharer_id = None
        room.screen_share_started_at = None
        await room.save()
        
        return ScreenShareResponse(
            success=True,
            message="屏幕共享已停止",
            is_sharing=False
        )
    
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="无效的操作，请使用 start 或 stop"
        )

@router.get("/room/{room_id}/screen-share/status")
async def get_screen_share_status(room_id: str, current_user: User = Depends(get_current_user)):
    """
    获取屏幕共享状态
    """
    room = await get_room_by_room_id(room_id)
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="房间不存在"
        )
    
    sharer_name = None
    if room.screen_sharer_id:
        sharer = await User.filter(id=room.screen_sharer_id).first()
        sharer_name = sharer.username if sharer else None
    
    return {
        "is_sharing": room.screen_sharer_id is not None,
        "screen_sharer_id": room.screen_sharer_id,
        "screen_sharer_name": sharer_name,
        "started_at": room.screen_share_started_at
    }

# 获取等待中的面试房间列表 TODO
@router.get("/room/list", response_model=RoomListResponse)
async def list_rooms(
        status: Optional[str] = Query(None, description="房间状态过滤"),
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(10, ge=1, le=50, description="每页数量"),
        current_user: User = Depends(get_current_user)
):
    query = Q(room_type=RoomType.INTERVIEW.value)
    if status:
        query &= Q(status=status)
    else:
        query &= Q(status=RoomStatus.WAITING.value)
    total = await Room.filter(query).count()
    rooms = await Room.filter(query).offset((page - 1) * page_size).limit(page_size).all()
    room_list = []
    for room in rooms:
        room_info = await build_room_info(room, current_user.id)
        room_list.append(room_info)
    
    return RoomListResponse(
        success=True,
        message="获取成功",
        data=room_list,
        total=total
    )

# 获取我的面试房间
@router.get("/room/my")
async def my_rooms(
    current_user: User = Depends(get_current_user)
):
    # 我创建的面试（作为面试官）
    created_rooms = await Room.filter(
        host_id=current_user.id,
        room_type=RoomType.INTERVIEW.value
    ).all()
    
    # 我参与的面试（作为面试者）
    participations = await RoomParticipant.filter(
        user_id=current_user.id
    ).prefetch_related("room").all()
    
    participated_rooms = []
    for p in participations:
        if p.room and p.room.host_id != current_user.id:
            participated_rooms.append(p.room)
    
    created_list = [await build_room_info(r, current_user.id) for r in created_rooms]
    participated_list = [await build_room_info(r, current_user.id) for r in participated_rooms]
    
    return {
        "success": True,
        "data": {
            "as_interviewer": created_list,  # 作为面试官
            "as_interviewee": participated_list  # 作为面试者
        }
    }

# 获取房间详情
@router.get("/room/{room_id}", response_model=RoomJoinResponse)
async def get_room_detail(room_id: str, current_user: User = Depends(get_current_user)):
    room = await get_room_by_room_id(room_id)
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="房间不存在"
        )
    
    room_detail = await build_room_detail(room, current_user.id)
    
    return RoomJoinResponse(
        success=True,
        message="获取成功",
        data=room_detail
    )

# 更新房间信息（仅面试官）
@router.put("/room/{room_id}")
async def update_room(
    room_id: str,
    request: RoomUpdateRequest,
    current_user: User = Depends(get_current_user)
):
    room = await get_room_by_room_id(room_id)
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="房间不存在"
        )
    
    if room.host_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有面试官可以修改房间信息"
        )
    
    if request.title is not None:
        room.title = request.title
    if request.description is not None:
        room.description = request.description
    if request.status is not None:
        room.status = request.status.value
        if request.status.value == RoomStatus.ACTIVE.value and not room.started_at:
            room.started_at = datetime.now()
        elif request.status.value == RoomStatus.ENDED.value:
            room.ended_at = datetime.now()
    
    await room.save()
    
    room_info = await build_room_info(room, current_user.id)
    
    return {
        "success": True,
        "message": "更新成功",
        "data": room_info
    }



# ==================== Mediasoup 验证接口 ====================

@router.get("/room/{room_id}/verify")
async def verify_room_for_mediasoup(
    room_id: str,
    user_id: int = Query(..., description="用户ID"),
    peer_id: str = Query(..., description="Mediasoup Peer ID")
):
    """
    验证房间是否有效（供 Mediasoup 服务调用）
    """
    room = await get_room_by_room_id(room_id)
    
    if not room:
        return RoomVerifyResponse(
            valid=False,
            message="房间不存在"
        )
    
    if room.status == RoomStatus.ENDED.value:
        return RoomVerifyResponse(
            valid=False,
            message="面试已结束"
        )
    
    # 检查用户是否是参与者
    participant = await RoomParticipant.filter(
        room=room,
        user_id=user_id,
        is_online=True
    ).first()
    
    if not participant:
        return RoomVerifyResponse(
            valid=False,
            message="用户未加入该面试房间"
        )
    
    # 更新 peer_id
    participant.peer_id = peer_id
    await participant.save()
    
    # 获取当前人数
    current_count = await RoomParticipant.filter(room=room, is_online=True).count()
    
    return RoomVerifyResponse(
        valid=True,
        room_id=room.room_id,
        mediasoup_room_id=room.mediasoup_room_id,
        message="验证通过",
        max_participants=room.max_participants,
        current_participants=current_count,
        my_role=ParticipantRole(participant.role)
    )

# 提交真实面试评价
@router.post("/room/interview-records/{record_id}/review")
async def review_real_interview_record(
    record_id: int,
    request: dict,
    current_user: User = Depends(get_current_user)
):
    """
    提交真实面试评价
    """
    record = await InterviewHistory.filter(id=record_id, interviewer_id=current_user.id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="面试记录不存在"
        )

    # 更新评价
    if request.get("score") is not None:
        record.score = float(request["score"])
    if request.get("result") is not None:
        record.result = request["result"]
    if request.get("tags") is not None:
        record.evaluation_tags = request["tags"]
    if request.get("comments") is not None:
        record.comments = request["comments"]

    await record.save()

    return {"success": True, "message": "评价已保存"}

@router.post("/room/{room_id}/update-media-status")
async def update_media_status(
    room_id: str,
    has_camera: bool = Query(...),
    has_microphone: bool = Query(...),
    current_user: User = Depends(get_current_user)
):
    """
    更新用户的媒体状态
    """
    room = await get_room_by_room_id(room_id)
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="房间不存在"
        )
    
    participant = await RoomParticipant.filter(
        room=room,
        user_id=current_user.id
    ).first()
    
    if not participant:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="您不在该房间中"
        )
    
    participant.has_camera = has_camera
    participant.has_microphone = has_microphone
    await participant.save()
    
    return {"success": True, "message": "媒体状态已更新"}
