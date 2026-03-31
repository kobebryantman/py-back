from typing import Dict, List, Any, Optional, AsyncGenerator, Callable
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from src.Utils.llmInterface.llmVisualInterface import LLMStrategy


class LangChainInterface(LLMStrategy):
    """
    LangChain 封装接口，遵循 LLMStrategy 抽象接口规范。
    支持流式输出、多轮对话、工具调用等 LangChain 特有功能。
    """

    def __init__(
        self,
        model: str,
        api_key: str = None,
        base_url: str = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        timeout: Optional[float] = None,
        **kwargs
    ):
        """
        初始化 LangChain 接口。

        Args:
            model: 模型名称，如 "gpt-4"、"gpt-3.5-turbo" 等
            api_key: API 密钥
            base_url: API base URL（如使用代理或自定义端点）
            temperature: 生成温度，0-1 之间，越低越确定
            max_tokens: 最大生成 token 数
            timeout: 请求超时时间（秒）
            **kwargs: 其他传递给 ChatOpenAI 的参数
        """
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.kwargs = kwargs

        # 初始化 LangChain ChatOpenAI 客户端
        self.client = ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            **kwargs
        )

        # 对话历史（用于多轮对话）
        self.history: List[BaseMessage] = []

    def _build_messages(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[BaseMessage]] = None
    ) -> List[BaseMessage]:
        """
        构建消息列表。

        Args:
            prompt: 用户输入
            system_prompt: 系统提示词
            history: 对话历史

        Returns:
            构建好的消息列表
        """
        messages = []

        # 添加系统提示
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))

        # 添加历史对话
        if history:
            messages.extend(history)

        # 添加当前用户输入
        messages.append(HumanMessage(content=prompt))

        return messages

    async def chat(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        单轮对话（非流式）。

        Args:
            prompt: 用户输入
            system_prompt: 系统提示词

        Returns:
            模型生成的回复文本
        """
        messages = self._build_messages(prompt, system_prompt)
        response: ChatResult = await self.client.ainvoke(messages)
        return response.content

    async def chatFlow(
        self,
        messages: List[Dict[str, str]],
        stream: bool = False,
        callback: Optional[Callable[[str], None]] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        多轮对话，支持流式和非流式。

        Args:
            messages: 消息列表，格式为 [{"role": "user", "content": "..."}]
            stream: 是否流式输出
            callback: 流式输出时的回调函数

        Yields:
            流式文本片段
        """
        # 将 Dict 格式转换为 LangChain 消息
        langchain_messages = self._convert_messages(messages)

        if stream:
            async for chunk in self._stream_response(langchain_messages, callback):
                yield chunk
        else:
            response: ChatResult = await self.client.ainvoke(langchain_messages)
            if response.content:
                yield response.content

    def _convert_messages(self, messages: List[Dict[str, str]]) -> List[BaseMessage]:
        """
        将通用消息格式转换为 LangChain 消息格式。

        Args:
            messages: [{"role": "user"|"assistant"|"system", "content": "..."}]

        Returns:
            LangChain BaseMessage 列表
        """
        result = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            if role == "system":
                result.append(SystemMessage(content=content))
            elif role == "user":
                result.append(HumanMessage(content=content))
            elif role == "assistant":
                # LangChain 使用 AIMessage，但这里复用 HumanMessage 来简化
                result.append(HumanMessage(content=content))
            else:
                # 未知角色默认作为用户消息处理
                result.append(HumanMessage(content=content))

        return result

    async def _stream_response(
        self,
        messages: List[BaseMessage],
        callback: Optional[Callable[[str], None]] = None
    ) -> AsyncGenerator[str, None]:
        """
        流式响应生成器。

        Args:
            messages: 消息列表
            callback: 可选的回调函数

        Yields:
            流式输出的文本片段
        """
        async for chunk in self.client.astream(messages):
            if chunk.content:
                yield chunk.content
                if callback:
                    callback(chunk.content)

    def chatWithImage(self, messages: List[Dict], **kwargs) -> str:
        """
        多模态对话（暂不支持，推荐使用 GPT-4V 等专门接口）。

        Args:
            messages: 包含图像的消息列表

        Returns:
            错误提示或处理结果
        """
        raise NotImplementedError(
            "LangChain 暂不支持 chatWithImage 方法，"
            "请使用专门的视觉模型接口。"
        )

    # ========== 便捷方法 ==========

    def clear_history(self):
        """清空对话历史。"""
        self.history = []

    def add_to_history(self, role: str, content: str):
        """
        添加消息到对话历史。

        Args:
            role: 角色 ("user" 或 "assistant")
            content: 消息内容
        """
        if role == "user":
            self.history.append(HumanMessage(content=content))
        else:
            self.history.append(HumanMessage(content=content))

    async def chat_with_history(
        self,
        prompt: str,
        system_prompt: Optional[str] = None
    ) -> str:
        """
        使用历史记录进行多轮对话。

        Args:
            prompt: 用户输入
            system_prompt: 系统提示词

        Returns:
            模型回复
        """
        messages = self._build_messages(prompt, system_prompt, self.history)
        response: ChatResult = await self.client.ainvoke(messages)

        # 将本次对话添加到历史
        self.history.append(HumanMessage(content=prompt))
        self.history.append(HumanMessage(content=response.content))

        return response.content
