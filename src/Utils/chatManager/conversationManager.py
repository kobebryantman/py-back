from datetime import datetime, time
from typing import Dict, List, Optional, Union
from dataclasses import dataclass
from enum import Enum

SessionID = str
MessageContent = str
SystemPromptContent = str

class Role(Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

@dataclass
class MessageData:
    role: Role
    content: MessageContent
    timestamp: Optional[float] = None

@dataclass
class ConversationSession:
    session_id: SessionID
    messages: List[MessageData]
    system_prompt: SystemPromptContent
    created_at: datetime
    updated_at: datetime

class ConversationManager:
    def __init__(self):
        self._sessions: Dict[SessionID, ConversationSession] = {}

    def create_session(self,session_id: SessionID, system_prompt: SystemPromptContent = "") -> ConversationSession:
        session = ConversationSession(
            session_id=session_id,
            system_prompt=system_prompt,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        message = MessageData(role=Role.ASSISTANT, content=system_prompt, timestamp=time.time())
        session.messages.append(message)
        self._sessions[session_id] = session
        return session

    def add_message(self,
                    session_id: SessionID,
                    role: Union[Role, str],
                    content: MessageContent):
        if session_id not in self._sessions:
            raise KeyError(f"Session {session_id} not found")
        if isinstance(role, str):
            role = Role(role)
        message = MessageData(role=role, content=content, timestamp=time.time())
        session = self._sessions[session_id]
        session.messages.append(message)
        session.updated_at = datetime.now()