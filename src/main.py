from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from tortoise.contrib.fastapi import register_tortoise
from fastapi.middleware.cors import CORSMiddleware
import logging
from src.Router.userRouter import router as userRouter
from src.Router.questionsRouter import router as questionsRouter
from src.Router.ChatRouter import router as chatRouter
from src.Router.resumeRouter import router as resumeRouter
from src.Router.activityRouter import router as activityRouter
from src.Router.assessmentRouter import router as assessmentRouter
from src.Router.commentRouter import router as commentRouter
from src.Router.messageRouter import router as messageRouter
from src.Router.fileRouter import router as fileRouter
from src.Mysql.config import TORTOISE_ORM
from src.Router.audioRouter import  audio_ws_entry
from src.Router.recordRouter import router as recordRouter
from src.Router.roomRouter import router as roomRouter
from src.Router.difyRouter import router as difyRouter
from src.Router.ChatWithVoiceRouter import router as chatWithVoiceRouter
from src.Router.statisticsRouter import router as statisticsRouter
from src.Router.interviewRouter import router as interviewRouter
from src.Router.postRouter import router as postRouter
from src.Router.visualInterviewRouter import router as visualInterviewRouter
from src.Router.enterpriseRouter import router as enterpriseRouter


# 配置全局日志，方便调试语音流
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)

app = FastAPI()

# 跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(userRouter, prefix="/api", tags=["users"])
app.include_router(questionsRouter, prefix="/api", tags=["questions"])
app.include_router(chatRouter, prefix="/api",tags=["chat"])
app.include_router(resumeRouter, prefix="/api", tags=["resumes"])
app.include_router(activityRouter, prefix="/api", tags=["activities"])
app.include_router(assessmentRouter, prefix="/api", tags=["assessments"])
app.include_router(commentRouter, prefix="/api", tags=["comments"])
app.include_router(messageRouter, prefix="/api", tags=["messages"])
app.include_router(recordRouter, prefix="/api", tags=["records"])
app.include_router(fileRouter, prefix="/api/files", tags=["files"])
app.include_router(roomRouter, prefix="/api", tags=["rooms"])
app.include_router(difyRouter, prefix="/api", tags=["dify"])
app.include_router(chatWithVoiceRouter, prefix="/api", tags=["chat-with-voice"])
app.include_router(statisticsRouter, prefix="/api", tags=["statistics"])
app.include_router(interviewRouter, prefix="/api", tags=["interview-records"])
app.include_router(postRouter, prefix="/api", tags=["posts"])
app.include_router(visualInterviewRouter, prefix="/api", tags=["visual-interview"])
app.include_router(enterpriseRouter, prefix="/api", tags=["enterprise"])



# 手动注册 WebSocket
app.websocket("/ws/audio/{user_id}")(audio_ws_entry)

@app.get("/")
def read_root():
    return {"message": "Welcome to the FastAPI application!"}

# 注册 Tortoise ORM
register_tortoise(
    app,
    config=TORTOISE_ORM,
    generate_schemas=True,  # 自动建表
    add_exception_handlers=True,
)
