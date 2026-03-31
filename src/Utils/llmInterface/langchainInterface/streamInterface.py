from typing import Dict, List, Any, Optional, Callable, AsyncGenerator
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.callbacks import AsyncCallbackHandler
from src.Utils.llmInterface.llmVisualInterface import LLMStrategy


class TokenStreamingHandler(AsyncCallbackHandler):
    """
    LangChain 异步回调处理器，用于流式输出。
    """

    def __init__(self, callback: Optional[Callable[[str], None]] = None):
        self.callback = callback
        self.content = ""

    async def on_llm_new_token(self, token: str, **kwargs):
        """每次收到新 token 时调用。"""
        self.content += token
        if self.callback:
            self.callback(token)


class StreamLangChainInterface(LLMStrategy):
    """
    LangChain 流式接口封装，支持工具调用和流式输出。
    """

    def __init__(
        self,
        model: str,
        api_key: str = None,
        base_url: str = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        timeout: Optional[float] = None,
        tools: Optional[Any] = None,
        **kwargs
    ):
        """
        初始化流式 LangChain 接口。

        Args:
            model: 模型名称
            api_key: API 密钥
            base_url: API base URL
            temperature: 生成温度
            max_tokens: 最大 token 数
            timeout: 超时时间
            tools: 工具列表（用于函数调用）
            **kwargs: 其他参数
        """
        self.model = model
        self.tools = tools
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.kwargs = kwargs

        self.client = ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            streaming=True,
            **kwargs
        )

    def _convert_messages(self, messages: List[Dict[str, str]]) -> List[BaseMessage]:
        """将通用消息格式转换为 LangChain 消息格式。"""
        result = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            if role == "system":
                result.append(SystemMessage(content=content))
            elif role == "user":
                result.append(HumanMessage(content=content))
            elif role == "assistant":
                result.append(HumanMessage(content=content))
            else:
                result.append(HumanMessage(content=content))

        return result

    async def chat(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        stream: bool = True,
        callback: Optional[Callable[[str], None]] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        流式对话。

        Args:
            prompt: 用户输入
            system_prompt: 系统提示词
            stream: 是否流式（默认 True）
            callback: 回调函数

        Yields:
            流式文本片段
        """
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        handler = TokenStreamingHandler(callback)

        async for chunk in self.client.astream(
            messages,
            config={"callbacks": [handler]}
        ):
            if chunk.content:
                yield chunk.content

    async def chatFlow(
        self,
        messages: List[Dict[str, str]],
        stream: bool = True,
        callback: Optional[Callable[[str], None]] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        多轮流式对话。

        Args:
            messages: 消息列表
            stream: 是否流式
            callback: 回调函数

        Yields:
            流式文本片段
        """
        langchain_messages = self._convert_messages(messages)
        handler = TokenStreamingHandler(callback)

        if stream:
            async for chunk in self.client.astream(
                langchain_messages,
                config={"callbacks": [handler]}
            ):
                if chunk.content:
                    yield chunk.content
        else:
            response: ChatResult = await self.client.ainvoke(langchain_messages)
            if response.content:
                yield response.content

    def chatWithImage(self, messages: List[Dict], **kwargs) -> str:
        """多模态对话（暂不支持）。"""
        raise NotImplementedError(
            "StreamLangChainInterface 暂不支持 chatWithImage 方法。"
        )
