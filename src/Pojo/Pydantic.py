from pydantic import BaseModel
from typing import Optional


class AudioChunkMeta(BaseModel):
    id: str              # chunk 唯一 ID
    sample_rate: int     # 采样率，例如 16000
    format: str          # 音频编码格式，例如 pcm_s16le
    duration_ms: Optional[int] = None  #（可选）此段音频长度
    seq: Optional[int] = None          #（可选）顺序编号
