from typing import Dict, Any, List, Optional, Callable
from openai import AsyncOpenAI

from src.Utils.llmInterface.llmVisualInterface  import LLMStrategy

def append_history(promit, history: Optional[List[Dict[str, str]]]) -> List[Dict[str, str]]:
    msgs = [{"role": "system", "content": promit}]
    if history:
        msgs.extend(history)
    return msgs

class StreamOpenaiInterface(LLMStrategy):
    def __init__(self, model, api_key: str, base_url: str, tools:Optional[Any], temperature: float = 0.6, max_tokens: Optional[int] = None):
        self.model = model
        self.client=AsyncOpenAI(api_key, base_url)
        self.tools = tools
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.stream = True

    async def chat(self, messages: str, promit: str, stream: str = True, **kwargs) -> Dict[str, Any]:
        completion = await self.client.completions.create(
            model = self.model,
            instructions = promit,
            input = messages
        )
        async def generator():
            async for chunk in completion:
                delta = chunk.choices[0].delta  # 流式片段
                if delta.content:
                    yield delta.content
        return generator()
    async def chatFlow(self, messages: List[Dict],stream: str = True, callback: Optional[Callable[[str], None]] = None, **kwargs) -> Dict[str, Any]:
        completion = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            stream=True,
            tools=self.tools,
        )
        async def generator():
            async for chunk in completion:
                delta = chunk.choices[0].delta  # 流式片段
                if delta.content:
                    yield delta.content
                    if callback:
                        callback(delta.content)
        return generator()

    def chatWithImage(self, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        pass