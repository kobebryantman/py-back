from .userRouter import router as user_router
from .questionsRouter import router as questions_router
from .recordRouter import router as record_router
from .resumeRouter import router as resume_router
from .aiRouter import router as ai_router
from .audioRouter import router as audio_router
from .recommendRouter import router as recommend_router
from .testRouter import router as test_router
from .ChatRouter import router as chat_router
from .activityRouter import router as activity_router
from .assessmentRouter import router as assessment_router
from .commentRouter import router as comment_router
from .messageRouter import router as message_router

__all__ = [
    "user_router",
    "questions_router",
    "record_router",
    "resume_router",
    "ai_router",
    "audio_router",
    "recommend_router",
    "test_router",
    "chat_router",
    "activity_router",
    "assessment_router",
    "comment_router",
    "message_router"
]
