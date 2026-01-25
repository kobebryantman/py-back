import asyncio
from .llmVisualInterface  import LLMStrategy
from .openaiInterface.interface import OpenaiInterface
class LLMFactory:
    @staticmethod
    def create_strategy(provider: str, **config) -> LLMStrategy:
        strategies = {
            'openai': lambda: OpenaiInterface(config['api_key']),
            "kimi-k2-turbo-preview": lambda: OpenaiInterface("kimi-k2-turbo-preview" ,api_key=config['api_key'],base_url= config['base_url'])
            # 'azure': lambda: AzureOpenAIStrategy(config['api_key'], config['endpoint'], config['deployment'])
        }
        return strategies[provider]()


class LLMBuilder:
    def __init__(self):
        self.provider = None
        self.config = {}

    def build(self) ->LLMStrategy:
        strategy = LLMFactory.create_strategy(self.provider, **self.config)
        return strategy

    def with_provider(self, provider: str, config) -> 'LLMBuilder':
        supported_providers = ['openai', 'azure', 'anthropic',"kimi-k2-turbo-preview"]
        if provider not in supported_providers:
            raise ValueError(f"Unsupported provider: {provider}")
        self.provider = provider
        self.config = config
        return self

    # def with_retry(self, times: int = 3) -> 'LLMBuilder':
    #     self.features.append(('retry', times))
    #     return self


async def main():
    config = {'api_key': "sk-j8quLgvjg0iMarCYt3xPUJcNsQVMqgOkLsMMS7VoJTPIkw7m",
              'base_url': "https://api.moonshot.cn/v1"}
    builder = LLMBuilder()
    builder.with_provider("kimi-k2-turbo-preview", config)
    kimi = builder.build()
    # resource = await kimi.chat("你好", "你叫kimi")
    # print(resource)
    response = await kimi.chat("你好", "你叫kimi", stream = True)
    for chunk in response:
        print(chunk)
if __name__ == "__main__":
    asyncio.run(main())