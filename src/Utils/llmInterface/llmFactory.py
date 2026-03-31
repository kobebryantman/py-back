import asyncio
from typing import Optional
from .llmVisualInterface import LLMStrategy
from .openaiInterface.interface import OpenaiInterface
from .langchainInterface.interface import LangChainInterface
from .langchainInterface.streamInterface import StreamLangChainInterface


class LLMFactory:
    @staticmethod
    def create_strategy(provider: str, **config) -> LLMStrategy:
        strategies = {
            'openai': lambda: OpenaiInterface(config.get('api_key')),
            'kimi': lambda: OpenaiInterface(
                "kimi-k2-turbo-preview",
                api_key=config.get('api_key'),
                base_url=config.get('base_url')
            ),
            'langchain': lambda: LangChainInterface(
                model=config.get('model', 'gpt-4'),
                api_key=config.get('api_key'),
                base_url=config.get('base_url'),
                temperature=config.get('temperature', 0.7),
                max_tokens=config.get('max_tokens'),
                timeout=config.get('timeout')
            ),
            'langchain-stream': lambda: StreamLangChainInterface(
                model=config.get('model', 'gpt-4'),
                api_key=config.get('api_key'),
                base_url=config.get('base_url'),
                temperature=config.get('temperature', 0.7),
                max_tokens=config.get('max_tokens'),
                timeout=config.get('timeout'),
                tools=config.get('tools')
            ),
        }
        return strategies[provider]()


class LLMBuilder:
    def __init__(self):
        self.provider: Optional[str] = None
        self.config: dict = {}

    def build(self) -> LLMStrategy:
        strategy = LLMFactory.create_strategy(self.provider, **self.config)
        return strategy

    def with_provider(self, provider: str, config: dict) -> 'LLMBuilder':
        supported_providers = [
            'openai',
            'azure',
            'anthropic',
            'kimi',
            'langchain',
            'langchain-stream'
        ]
        if provider not in supported_providers:
            raise ValueError(f"Unsupported provider: {provider}")
        self.provider = provider
        self.config = config
        return self

    def with_model(self, model: str) -> 'LLMBuilder':
        """设置模型名称（适用于 langchain 系列）。"""
        self.config['model'] = model
        return self

    def with_temperature(self, temperature: float) -> 'LLMBuilder':
        """设置生成温度。"""
        self.config['temperature'] = temperature
        return self

    def with_max_tokens(self, max_tokens: int) -> 'LLMBuilder':
        """设置最大生成 token 数。"""
        self.config['max_tokens'] = max_tokens
        return self

    def with_base_url(self, base_url: str) -> 'LLMBuilder':
        """设置 API base URL。"""
        self.config['base_url'] = base_url
        return self

    def with_tools(self, tools: list) -> 'LLMBuilder':
        """设置工具列表（适用于 langchain-stream）。"""
        self.config['tools'] = tools
        return self


async def main():
    """示例用法。"""
    # 使用 LangChain 接口
    config = {
        'model': 'gpt-4',
        'api_key': 'your-api-key',
        'base_url': 'https://api.openai.com/v1',
        'temperature': 0.7
    }
    builder = LLMBuilder()
    builder.with_provider('langchain', config)
    llm = builder.build()

    # 单轮对话
    response = await llm.chat("你好，请介绍一下你自己", "你是一个有帮助的AI助手")
    print(f"单轮响应: {response}")

    # 多轮对话（流式）
    messages = [
        {"role": "system", "content": "你是一个有帮助的AI助手"},
        {"role": "user", "content": "你好"}
    ]
    stream_response = await llm.chatFlow(messages, stream=True)
    print("流式响应: ", end="")
    async for chunk in stream_response:
        print(chunk, end="", flush=True)
    print()


if __name__ == "__main__":
    asyncio.run(main())