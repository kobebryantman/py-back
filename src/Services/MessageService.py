from typing import List, Dict, Any, Optional
from src.Mysql.messageSql import Message


class MessageService:
    @staticmethod
    async def create_message(
        sender_id: Optional[int],
        receiver_id: int,
        message_type: str,
        content: str,
        subject: Optional[str] = None
    ) -> Message:
        message = await Message.create(
            sender_id=sender_id,
            receiver_id=receiver_id,
            message_type=message_type,
            subject=subject,
            content=content
        )
        return message

    @staticmethod
    async def get_user_messages(user_id: int, is_read: Optional[bool] = None) -> List[Message]:
        query = Message.filter(receiver_id=user_id)
        if is_read is not None:
            query = query.filter(is_read=is_read)
        return await query.order_by("-created_at")

    @staticmethod
    async def get_user_message_stats(user_id: int) -> Dict[str, Any]:
        messages = await Message.filter(receiver_id=user_id)
        unread_count = await Message.filter(receiver_id=user_id, is_read=False).count()
        message_types = {}
        
        for message in messages:
            message_types[message.message_type] = message_types.get(message.message_type, 0) + 1
        
        return {
            "total_messages": len(messages),
            "unread_messages": unread_count,
            "message_types": message_types
        }

    @staticmethod
    async def mark_message_as_read(message_id: int) -> Optional[Message]:
        message = await Message.get_or_none(id=message_id)
        if message:
            message.is_read = True
            await message.save()
        return message
