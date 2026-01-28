from abc import ABC, abstractmethod
from typing import List, Dict, Any

class LLMStrategy(ABC):
    @abstractmethod
    def chat(self, messages: str, promit: str, **kwargs) -> Dict[str, Any]:
        pass

    @abstractmethod
    def chatFlow(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        pass

    @abstractmethod
    def chatWithImage(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        pass

    # @abstractmethod
    # def chat(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
    #     pass
    #
    # @abstractmethod
    # def chat(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
    #     pass
    #
    # @abstractmethod
    # def chat(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
    #     pass
    #
    # @abstractmethod
    # def chat(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
    #     pass
    #
    # @abstractmethod
    # def chat(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
    #     pass
