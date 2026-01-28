from typing import List, Dict, Any, Optional
from datetime import datetime
from src.Mysql.assessmentSql import Assessment


class AssessmentService:
    @staticmethod
    async def create_assessment(
        user_id: int,
        assessment_type: str,
        assessment_data: Dict[str, Any],
        related_id: Optional[int] = None,
        status: str = "completed"
    ) -> Assessment:
        assessment = await Assessment.create(
            user_id=user_id,
            assessment_type=assessment_type,
            related_id=related_id,
            status=status,
            assessment_data=assessment_data,
            completed_at=datetime.now() if status == "completed" else None
        )
        return assessment

    @staticmethod
    async def get_user_assessments(user_id: int, assessment_type: Optional[str] = None) -> List[Assessment]:
        query = Assessment.filter(user_id=user_id)
        if assessment_type:
            query = query.filter(assessment_type=assessment_type)
        return await query.order_by("-completed_at")

    @staticmethod
    async def get_user_assessment_stats(user_id: int) -> Dict[str, Any]:
        assessments = await Assessment.filter(user_id=user_id)
        assessment_types = {}
        scores = []
        
        for assessment in assessments:
            assessment_types[assessment.assessment_type] = assessment_types.get(assessment.assessment_type, 0) + 1
            if "score" in assessment.assessment_data:
                scores.append(assessment.assessment_data["score"])
        
        average_score = sum(scores) / len(scores) if scores else None
        
        return {
            "total_assessments": len(assessments),
            "assessment_types": assessment_types,
            "average_score": average_score
        }
