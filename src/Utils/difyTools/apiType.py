from dataclasses import dataclass
from typing import Dict, Optional, List, Any, Union
from enum import Enum

class responseModeType(Enum):
    BLOCKING = "blocking"
    STREAMING = "streaming"

class EventType(Enum):
    MESSAGE = "message"
    AGENT_MESSAGE = "agent_message"
    MESSAGE_END = "message_end"
    WORKFLOW_STARTED = "workflow_started"
    WORKFLOW_FINISHED = "workflow_finished"
    NODE_STARTED = "node_started"
    NODE_FINISHED = "node_finished"
    TEXT_CHUNK = "text_chunk"
    ERROR = "error"

@dataclass
class requestMessageType:
    input: Dict[str, str]
    user: str
    query: Optional[str] = None
    response_mode: responseModeType = responseModeType.STREAMING
    conversation_id: Optional[str] = None

@dataclass
class responseMessageType:
    output: Dict[str, str]
    user: str
    query: Optional[str] = None
    response_mode: responseModeType = responseModeType.STREAMING

@dataclass
class conversationRequestMessageType:
    session_id: str
    user: str

@dataclass
class fileUploadRequestType:
    file: Any
    user: str

@dataclass
class createdByType:
    id: str
    user: str

@dataclass
class usageType:
    prompt_tokens: int
    prompt_unit_price: str
    prompt_price_unit: str
    prompt_price: str
    completion_tokens: int
    completion_unit_price: str
    completion_price_unit: str
    completion_price: str
    total_tokens: int
    total_price: str
    currency: str
    latency: float

@dataclass
class messageEndMetadata:
    annotation_reply: Optional[str]
    retriever_resources: List[Dict[str, Any]]
    usage: usageType

@dataclass
class nodeStartedDataType:
    id: str
    node_id: str
    node_type: str
    title: str
    index: int
    predecessor_node_id: Optional[str]
    inputs: Optional[Dict[str, Any]]
    created_at: int
    extras: Dict[str, Any]
    parallel_id: Optional[str]
    parallel_start_node_id: Optional[str]
    parent_parallel_id: Optional[str]
    parent_parallel_start_node_id: Optional[str]
    iteration_id: Optional[str]
    loop_id: Optional[str]
    parallel_run_id: Optional[str]
    agent_strategy: Optional[str]

@dataclass
class nodeFinishedDataType:
    id: str
    node_id: str
    node_type: str
    title: str
    index: int
    predecessor_node_id: Optional[str]
    inputs: Optional[Dict[str, Any]]
    process_data: Optional[Dict[str, Any]]
    outputs: Dict[str, Any]
    status: str
    error: Optional[str]
    elapsed_time: float
    execution_metadata: Dict[str, Any]
    created_at: int
    finished_at: int
    files: List[Any]
    parallel_id: Optional[str]
    parallel_start_node_id: Optional[str]
    parent_parallel_id: Optional[str]
    parent_parallel_start_node_id: Optional[str]
    iteration_id: Optional[str]
    loop_id: Optional[str]

@dataclass
class workflowStartedDataType:
    id: str
    workflow_id: str
    status: str
    outputs: Dict[str, Any]
    error: str
    elapsed_time: float
    total_tokens: int
    total_steps: int
    created_by: createdByType
    created_at: int
    finished_at: int
    exceptions_count: int
    files: List[Any]

@dataclass
class workflowFinishedDataType:
    id: str
    workflow_id: str
    status: str
    outputs: Dict[str, Any]
    error: str
    elapsed_time: float
    total_tokens: int
    total_steps: int
    created_by: createdByType
    created_at: int
    finished_at: int
    exceptions_count: int
    files: List[Any]

@dataclass
class textChunkDataType:
    text: str

@dataclass
class conversationMessageType:
    id: str
    conversation_id: str
    parent_message_id: str
    inputs: Dict[str, Any]
    query: str
    answer: str
    message_files: List[Any]
    feedback: Optional[Any]
    retriever_resources: List[Dict[str, Any]]
    created_at: int
    agent_thoughts: List[Any]
    status: str
    error: Optional[str]

@dataclass
class messagesResponseType:
    limit: int
    has_more: bool
    data: List[conversationMessageType]

@dataclass
class fileUploadResponseType:
    id: str
    name: str
    size: int
    mime_type: str
    created_by: str
    created_at: int

@dataclass
class chatFlowBlockingResponseType:
    result: str
    message_id: str
    conversation_id: str
    created_at: int
    metadata: messageEndMetadata

@dataclass
class workFlowBlockingResponseType:
    result: str
    workflow_run_id: str
    task_id: str
    data: Dict[str, Any]
    created_at: int
    status: str

@dataclass
class workflowStartedEvent:
    event: str
    conversation_id: str
    message_id: str
    created_at: int
    task_id: str
    workflow_run_id: str
    data: workflowStartedDataType

@dataclass
class workflowFinishedEvent:
    event: str
    conversation_id: str
    message_id: str
    created_at: int
    task_id: str
    workflow_run_id: str
    data: workflowFinishedDataType

@dataclass
class nodeStartedEvent:
    event: str
    conversation_id: str
    message_id: str
    created_at: int
    task_id: str
    workflow_run_id: str
    data: nodeStartedDataType

@dataclass
class nodeFinishedEvent:
    event: str
    conversation_id: str
    message_id: str
    created_at: int
    task_id: str
    workflow_run_id: str
    data: nodeFinishedDataType

@dataclass
class messageEvent:
    event: str
    conversation_id: str
    message_id: str
    created_at: int
    task_id: str
    id: str
    answer: str
    from_variable_selector: Optional[List[str]]

@dataclass
class messageEndEvent:
    event: str
    conversation_id: str
    message_id: str
    created_at: int
    task_id: str
    id: str
    metadata: messageEndMetadata
    files: List[Any]

@dataclass
class textChunkEvent:
    event: str
    conversation_id: str
    message_id: str
    created_at: int
    task_id: str
    workflow_run_id: str
    data: textChunkDataType

@dataclass
class errorEvent:
    event: str
    message: str
    code: Optional[str]

ChatFlowStreamEvent = Union[
    workflowStartedEvent,
    workflowFinishedEvent,
    nodeStartedEvent,
    nodeFinishedEvent,
    messageEvent,
    messageEndEvent,
    textChunkEvent,
    errorEvent
]

WorkFlowStreamEvent = Union[
    workflowStartedEvent,
    workflowFinishedEvent,
    nodeStartedEvent,
    nodeFinishedEvent,
    textChunkEvent,
    errorEvent
]
