from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from src.Mysql.activityLogSql import ActivityLog


class ActivityService:
    @staticmethod
    async def create_activity(
        user_id: int,
        activity_type: str,
        metadata: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> ActivityLog:
        activity = await ActivityLog.create(
            user_id=user_id,
            activity_type=activity_type,
            metadata=metadata,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        return activity

    @staticmethod
    async def get_user_activities(user_id: int, limit: int = 100) -> List[ActivityLog]:
        return await ActivityLog.filter(user_id=user_id).order_by("-activity_time").limit(limit)

    @staticmethod
    async def get_user_activity_stats(user_id: int) -> Dict[str, Any]:
        activities = await ActivityLog.filter(user_id=user_id)
        activity_types = {}
        for activity in activities:
            activity_types[activity.activity_type] = activity_types.get(activity.activity_type, 0) + 1

        recent_activities = await ActivityLog.filter(user_id=user_id).order_by("-activity_time").limit(10)
        recent_activities_read = [
            {
                "id": activity.id,
                "user_id": activity.user_id,
                "activity_type": activity.activity_type,
                "activity_time": activity.activity_time,
                "ip_address": activity.ip_address,
                "user_agent": activity.user_agent,
                "metadata": activity.metadata
            }
            for activity in recent_activities
        ]

        return {
            "total_activities": len(activities),
            "activity_types": activity_types,
            "recent_activities": recent_activities_read
        }

    @staticmethod
    async def get_daily_active_users(date: datetime) -> int:
        start_of_day = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)
        return await ActivityLog.filter(
            activity_time__gte=start_of_day,
            activity_time__lt=end_of_day
        ).distinct("user_id").count()
