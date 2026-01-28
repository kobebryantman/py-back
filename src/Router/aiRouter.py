from fastapi import APIRouter

router = APIRouter()

@router.get("/ai/test")
def test_ai():
    return {"message": "AI router is working"}
