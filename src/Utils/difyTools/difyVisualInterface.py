from abc import ABC, abstractmethod
from typing import AsyncGenerator
from .apiType import requestMessageType, conversationRequestMessageType, chatFlowBlockingResponseType, workFlowBlockingResponseType, messagesResponseType, ChatFlowStreamEvent, WorkFlowStreamEvent

class difyVisualInterface(ABC):
    @abstractmethod
    async def chatFlow(self, request: requestMessageType, **kwargs) -> chatFlowBlockingResponseType:
        pass
    
    @abstractmethod
    async def chatFlowStreaming(self, request: requestMessageType, **kwargs) -> AsyncGenerator[ChatFlowStreamEvent, None]:
        pass
    
    @abstractmethod
    async def workFlow(self, request: requestMessageType, **kwargs) -> workFlowBlockingResponseType:
        pass
    
    @abstractmethod
    async def workFlowStreaming(self, request: requestMessageType, **kwargs) -> AsyncGenerator[WorkFlowStreamEvent, None]:
        pass

    @abstractmethod
    async def getConversation(self, request: conversationRequestMessageType, **kwargs) -> messagesResponseType:
        pass
