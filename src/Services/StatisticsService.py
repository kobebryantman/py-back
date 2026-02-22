from datetime import datetime, timedelta
from typing import Dict, Any, List
from tortoise.functions import Count, Sum, Avg
from src.Mysql.activityLogSql import ActivityLog
from src.Mysql.UserAnswerRecord import UserAnswerRecord
from src.Mysql.interviewRecordSql import InterviewRecord
from src.Mysql.interviewScoreSql import InterviewScore
from src.Mysql.questionSql import Question

class StatisticsService:
    @staticmethod
    async def get_user_activity_stats(user_id: int) -> Dict[str, Any]:
        """获取用户活跃度统计"""
        # 1. 计算总活跃天数
        # 由于 Tortoise ORM 对日期分组支持有限，这里先取所有日期再处理
        # 注意：数据量大时可能需要优化 SQL
        activities = await ActivityLog.filter(user_id=user_id).values("activity_time", "activity_type")
        
        active_dates = set()
        heatmap_data = {}
        
        for act in activities:
            date_str = act["activity_time"].strftime("%Y-%m-%d")
            active_dates.add(date_str)
            heatmap_data[date_str] = heatmap_data.get(date_str, 0) + 1
            
        # 2. 计算连续登录天数 (Streak)
        sorted_dates = sorted([datetime.strptime(d, "%Y-%m-%d").date() for d in active_dates])
        current_streak = 0
        max_streak = 0
        
        if sorted_dates:
            # 计算当前连续天数
            today = datetime.now().date()
            yesterday = today - timedelta(days=1)
            
            # 如果最后一次活跃是今天或昨天，才算在连续中
            if sorted_dates[-1] >= yesterday:
                current_streak = 1
                for i in range(len(sorted_dates) - 2, -1, -1):
                    if (sorted_dates[i+1] - sorted_dates[i]).days == 1:
                        current_streak += 1
                    else:
                        break
            
            # 计算最大连续天数
            temp_streak = 1
            max_streak = 1
            for i in range(1, len(sorted_dates)):
                if (sorted_dates[i] - sorted_dates[i-1]).days == 1:
                    temp_streak += 1
                else:
                    max_streak = max(max_streak, temp_streak)
                    temp_streak = 1
            max_streak = max(max_streak, temp_streak)

        # 3. 最近动态
        recent_logs = await ActivityLog.filter(user_id=user_id).order_by("-activity_time").limit(10).values()
        
        return {
            "total_active_days": len(active_dates),
            "current_streak": current_streak,
            "max_streak": max_streak,
            "activity_heatmap": heatmap_data,
            "recent_activities": [
                {
                    "type": log["activity_type"],
                    "time": log["activity_time"].strftime("%Y-%m-%d %H:%M"),
                    "detail": str(log.get("metadata") or log["activity_type"])
                }
                for log in recent_logs
            ]
        }

    @staticmethod
    async def get_question_stats(user_id: int) -> Dict[str, Any]:
        """获取题目练习统计"""
        # 1. 概览数据
        records = await UserAnswerRecord.filter(user_id=user_id).all()
        total_solved = len(records)
        correct_count = sum(1 for r in records if r.is_correct)
        total_duration = sum((r.duration_ms or 0) for r in records) // 1000 // 60  # 分钟
        
        # 2. 难度分布
        # 需要联表查询 Question
        difficulty_dist = {"easy": 0, "medium": 0, "hard": 0}
        
        # 获取所有做过的题目ID
        question_ids = [r.question_id for r in records]
        if question_ids:
            questions = await Question.filter(id__in=question_ids).values("id", "difficulty", "category")
            q_map = {q["id"]: q for q in questions}
            
            for r in records:
                q = q_map.get(r.question_id)
                if q and q["difficulty"]:
                    diff = q["difficulty"].lower()
                    if diff in difficulty_dist:
                        difficulty_dist[diff] += 1
        
        # 3. 能力雷达 (按分类统计正确率)
        category_stats = {}  # {category: [correct, total]}
        if question_ids:
            for r in records:
                q = q_map.get(r.question_id)
                if q and q["category"]:
                    cat = q["category"]
                    if cat not in category_stats:
                        category_stats[cat] = [0, 0]
                    category_stats[cat][1] += 1
                    if r.is_correct:
                        category_stats[cat][0] += 1
        
        radar_data = []
        for cat, stats in category_stats.items():
            rate = int((stats[0] / stats[1]) * 100) if stats[1] > 0 else 0
            radar_data.append({"name": cat, "value": rate, "max": 100})
            
        # 4. 近7天趋势
        today = datetime.now().date()
        daily_trend = []
        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            count = sum(1 for r in records if r.created_at.date() == date)
            daily_trend.append({
                "date": date.strftime("%m-%d"),
                "count": count
            })

        return {
            "overview": {
                "total_solved": total_solved,
                "total_correct": correct_count,
                "correct_rate": round(correct_count / total_solved, 2) if total_solved > 0 else 0,
                "total_duration_min": total_duration
            },
            "difficulty_distribution": difficulty_dist,
            "capability_radar": radar_data[:6],  # 只取前6个主要分类
            "daily_trend": daily_trend
        }

    @staticmethod
    async def get_interview_stats(user_id: int) -> Dict[str, Any]:
        """获取面试统计"""
        # 1. 概览
        interviews = await InterviewRecord.filter(user_id=user_id, status="completed").all()
        total_interviews = len(interviews)
        
        scores = await InterviewScore.filter(user_id=user_id).all()
        
        avg_score = 0
        if scores:
            # 计算所有维度分数的平均值
            total_points = 0
            count = 0
            for s in scores:
                # 简单平均，也可以加权
                points = [
                    s.communication_score or 0,
                    s.technical_score or 0,
                    s.logic_score or 0,
                    s.emotion_score or 0,
                    s.video_expression_score or 0,
                    s.audio_clarity_score or 0
                ]
                total_points += sum(points) / len(points)
                count += 1
            avg_score = round(total_points / count, 1) if count > 0 else 0

        # 2. 六维能力雷达
        dimension_avg = {
            "communication": 0.0,
            "technical": 0.0,
            "logic": 0.0,
            "emotion": 0.0,
            "video": 0.0,
            "audio": 0.0
        }
        
        if scores:
            for s in scores:
                dimension_avg["communication"] += s.communication_score or 0
                dimension_avg["technical"] += s.technical_score or 0
                dimension_avg["logic"] += s.logic_score or 0
                dimension_avg["emotion"] += s.emotion_score or 0
                dimension_avg["video"] += s.video_expression_score or 0
                dimension_avg["audio"] += s.audio_clarity_score or 0
            
            count = len(scores)
            for k in dimension_avg:
                dimension_avg[k] = round(dimension_avg[k] / count, 1)

        radar_data = [
            { "name": "沟通表达", "value": dimension_avg["communication"], "max": 100 },
            { "name": "技术深度", "value": dimension_avg["technical"], "max": 100 },
            { "name": "逻辑思维", "value": dimension_avg["logic"], "max": 100 },
            { "name": "情绪控制", "value": dimension_avg["emotion"], "max": 100 },
            { "name": "视频表现", "value": dimension_avg["video"], "max": 100 },
            { "name": "语音清晰", "value": dimension_avg["audio"], "max": 100 }
        ]

        # 3. 成绩趋势 (最近10次)
        # 按创建时间排序
        sorted_interviews = sorted(interviews, key=lambda x: x.created_at)
        recent_interviews = sorted_interviews[-10:]
        
        score_trend = []
        for iv in recent_interviews:
            # 找到对应的分数
            score_obj = next((s for s in scores if s.interview_id == iv.id), None)
            score_val = 0
            if score_obj:
                 points = [
                    score_obj.communication_score or 0,
                    score_obj.technical_score or 0,
                    score_obj.logic_score or 0,
                    score_obj.emotion_score or 0,
                    score_obj.video_expression_score or 0,
                    score_obj.audio_clarity_score or 0
                ]
                 score_val = round(sum(points) / len(points), 1)
            
            score_trend.append({
                "date": iv.created_at.strftime("%m-%d"),
                "score": score_val
            })

        return {
            "overview": {
                "total_interviews": total_interviews,
                "avg_score": avg_score,
                "avg_duration_min": 20  # 暂时硬编码，实际应从 start_time/end_time 计算
            },
            "dimension_radar": radar_data,
            "score_trend": score_trend
        }
