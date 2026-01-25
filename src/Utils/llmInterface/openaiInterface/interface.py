from typing import Dict, Any, List, Optional
from openai import AsyncOpenAI
from src.Utils.llmInterface.llmVisualInterface  import LLMStrategy

class OpenaiInterface(LLMStrategy):
    def __init__(self, model: str, api_key: str = None, base_url: str = None, temperature: float = 0.6, max_tokens: Optional[int] = None):
        self.model = model
        self.client=AsyncOpenAI(api_key=api_key, base_url=base_url)
        #self.tools = tools
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.stream = False
        self.history = []

    async def chat(self, messages: str, promit: str , **kwargs) -> Dict[str, Any]:
        completion = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": promit},
                {"role": "user", "content": messages}
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            stream=False
        )
        return completion.choices[0].message.content
    async def chatFlow(self, messages: str, **kwargs) -> Dict[str, Any]:
        completion = await self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": messages}],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            stream=False,
            #tools=self.tools,
        )
        reply = completion.choices[0].message.content
        self.history.append({"role": "assistant", "content": reply})
        return self.history

    def chatWithImage(self, messages: str, **kwargs) -> Dict[str, Any]:
        pass