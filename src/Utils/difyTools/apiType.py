# dify_types.py
from __future__ import annotations
from typing import Literal, Dict, Any, List, Optional, Union, TypedDict

# ------------------------------------------------------------------#
# 通用字面量
# ------------------------------------------------------------------#
DocumentExt = Literal[
    "TXT", "MD", "MARKDOWN", "PDF", "HTML",
    "XLSX", "XLS", "DOCX", "CSV", "EML", "MSG",
    "PPTX", "PPT", "XML", "EPUB"
]
ImageExt   = Literal["JPG", "JPEG", "PNG", "GIF", "WEBP", "SVG"]
AudioExt   = Literal["MP3", "M4A", "WAV", "WEBM", "AMR"]
VideoExt   = Literal["MP4", "MOV", "MPEG", "MPGA"]
TransferMethod = Literal["remote_url", "local_file"]
ResponseMode   = Literal["streaming", "blocking"]
Status         = Literal["running", "succeeded", "failed", "stopped"]
EventType      = Literal[
    "workflow_started", "node_started", "text_chunk",
    "node_finished", "workflow_finished", "tts_message", "tts_message_end", "ping"
]

# ------------------------------------------------------------------#
# 请求 & 响应模型（TypedDict 版，可直接给 httpx 用）
# ------------------------------------------------------------------#
class FileBody(TypedDict, total=False):
    type: Union[DocumentExt, ImageExt, AudioExt, VideoExt, str]
    transfer_method: TransferMethod
    url: Optional[str]
    upload_file_id: Optional[str]


class WorkflowRunReq(TypedDict):
    inputs: Dict[str, Any]
    response_mode: ResponseMode
    user: str
    workflow_id: Optional[str] = None


class WorkflowRunBlockingResp(TypedDict):
    workflow_run_id: str
    task_id: str
    data: Dict[str, Any]   # 完整 data 块


class WorkflowRunStatusResp(TypedDict):
    id: str
    workflow_id: str
    status: Status
    inputs: Dict[str, Any]
    outputs: Optional[Dict[str, Any]]
    error: Optional[str]
    total_steps: int
    total_tokens: int
    created_at: int
    finished_at: int
    elapsed_time: float


class WorkflowLogsResp(TypedDict):
    page: int
    limit: int
    total: int
    has_more: bool
    data: List[Dict[str, Any]]


class AppInfoResp(TypedDict):
    name: str
    description: str
    tags: List[str]
    mode: Literal["workflow"]
    author_name: str


class AppParametersResp(TypedDict):
    user_input_form: List[Dict[str, Any]]
    file_upload: Dict[str, Any]
    system_parameters: Dict[str, Any]


class AppSiteResp(TypedDict):
    title: str
    icon_type: str
    icon: str
    icon_background: str
    icon_url: Optional[str]
    description: str
    copyright: str
    privacy_policy: str
    custom_disclaimer: str
    default_language: str
    show_workflow_steps: bool


# ------------------------------------------------------------------#
# SSE 事件相关
# ------------------------------------------------------------------#
class WorkflowStartedDataBody(TypedDict):
    id: str
    workflow_id: str
    created_at: int


class NodeStartedDataBody(TypedDict):
    id: str
    node_id: str
    node_type: str
    title: str
    index: int
    predecessor_node_id: str
    inputs: Dict[str, Any]
    created_at: int


class TextChunkDataBody(TypedDict):
    text: str
    from_variable_selector: List[str]


class NodeFinishedDataBody(TypedDict, total=False):
    id: str
    node_id: str
    index: int
    predecessor_node_id: Optional[str]
    inputs: Dict[str, Any]
    process_data: Optional[Dict[str, Any]]
    outputs: Optional[Dict[str, Any]]
    status: Status
    error: Optional[str]
    elapsed_time: Optional[float]
    execution_metadata: Optional[Dict[str, Any]]
    total_tokens: Optional[int]
    total_price: Optional[float]
    currency: Optional[str]
    created_at: int


class WorkflowFinishedDataBody(TypedDict, total=False):
    id: str
    workflow_id: str
    status: Status
    outputs: Optional[Dict[str, Any]]
    error: Optional[str]
    elapsed_time: Optional[float]
    total_tokens: Optional[int]
    total_steps: int
    created_at: int
    finished_at: int


class TTSMessageDataBody(TypedDict):
    task_id: str
    message_id: str
    audio: str
    created_at: int


class TTSMessageEndDataBody(TypedDict):
    task_id: str
    message_id: str
    audio: Literal[""]
    created_at: int


ChunkData = Union[
    WorkflowStartedDataBody,
    NodeStartedDataBody,
    TextChunkDataBody,
    NodeFinishedDataBody,
    WorkflowFinishedDataBody,
    TTSMessageDataBody,
    TTSMessageEndDataBody,
]


class ChunkCompletionResponseBody(TypedDict):
    event: EventType
    task_id: str
    workflow_run_id: str
    data: ChunkData