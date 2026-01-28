from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from src.Router.userRouter import get_current_user
from src.Services.MessageService import MessageService
from src.Pojo.Message import MessageCreate, MessageRead, MessageStats
from src.Mysql.userSql import User

router = APIRouter()


@router.post("/messages/", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
async def create_message(
    message_data: MessageCreate,
    current_user: User = Depends(get_current_user)
):
    message = await MessageService.create_message(
        sender_id=current_user.id,
        receiver_id=message_data.receiver_id,
        message_type=message_data.message_type,
        subject=message_data.subject,
        content=message_data.content
    )
    return MessageRead.model_validate(message)


@router.get("/messages/me", response_model=List[MessageRead])
async def get_my_messages(
    is_read: bool = None,
    current_user: User = Depends(get_current_user)
):
    messages = await MessageService.get_user_messages(current_user.id, is_read)
    return [MessageRead.model_validate(message) for message in messages]


@router.get("/messages/me/stats", response_model=MessageStats)
async def get_my_message_stats(
    current_user: User = Depends(get_current_user)
):
    stats = await MessageService.get_user_message_stats(current_user.id)
    return stats


@router.put("/messages/{message_id}/read", response_model=MessageRead)
async def mark_message_as_read(
    message_id: int,
    current_user: User = Depends(get_current_user)
):
    message = await MessageService.mark_message_as_read(message_id)
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    if message.receiver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only mark your own messages as read"
        )
    return MessageRead.model_validate(message)
