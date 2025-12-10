import asyncio
import json
from typing import List, Dict, Tuple, Optional, Callable, Iterator, Union
from openai import AsyncOpenAI

class KimiChat:
    MODEL = "kimi-k2-turbo-preview"
    DEFAULT_SYSTEM = (
        "你是 Kimi，由 Moonshot AI 提供的人工智能助手，你更擅长中文和英文的对话。你会为用户提供安全，有帮助，准确的回答。"
        "同时，你会拒绝一切涉及恐怖主义，种族歧视，黄色暴力等问题的回答。Moonshot AI 为专有名词，不可翻译成其他语言。"
    )

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.moonshot.cn/v1",
        system: Optional[str] = None,
        temperature: float = 0.6,
        max_tokens: Optional[int] = None,
        stream: bool = True
        # stream: bool = False
    ):
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.system: str = system or self.DEFAULT_SYSTEM
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.stream = stream

    def _build_messages(self, history: Optional[List[Dict[str, str]]]) -> List[Dict[str, str]]:
        """把头 + 历史拼成 openai 格式"""
        msgs = [{"role": "system", "content": self.system}]
        if history:
            msgs.extend(history)
        return msgs

    #返回fuinctioncalling json参数 input:Array[函数名，描述，工具代码]
    def functionCalling(self, params:List[Dict[str,str]])->List[Dict]:
        tools = []
        for item in params:
            tools.append({
                "type": "function",
                "function": {
                    "name": item["name"],
                    "description": item["description"],
                    "parameters": {
                        "properties": {
                            "language": {
                                "type": "string",
                                "enum": ["python", "javascript"]
                            },
                            "code": {
                                "type": "string",
                                "description": f"执行{item['description']}的代码"
                            }
                        },
                        "type": "object"
                    }
                }
            })
        return tools

    async def chat(
        self,
        query: str,
        callback: Optional[Callable[[str], None]] = None,
        history: Optional[List[Dict[str, str]]] = None,
        tools: Optional[List[Dict[str,any]]] = None
    ) -> Union[List[Dict[str, str]],Tuple[Iterator[str], List[Dict[str, str]]]]:
        history = history or []
        history.append({"role": "user", "content": query})
        completion =await self.client.chat.completions.create(
            model=self.MODEL,
            messages=self._build_messages(history),
            temperature=  self.temperature,
            max_tokens=  self.max_tokens,
            stream = self.stream,
            tools= tools,
        )
        if self.stream :
            async def generator():
                replys:List[str] = []
                async for chunk in completion:
                    delta = chunk.choices[0].delta  # 流式片段
                    if delta.content:
                        # print(delta.content, end="\n")
                        if callback:
                            callback(delta.content)
                        yield delta.content
                        replys.append(delta.content)
                reply = "".join(replys)
                history.append({"role": "assistant", "content": reply})
            return generator(), history
        else:
            reply = completion.choices[0].message.content
            history.append({"role": "assistant", "content": reply})
            return history



# ------------------- 快速测试 -------------------
async def main():
    bot = KimiChat(
        system="你是一名面试官，这次招聘的岗位是大模型算法，比较在意算法基础和项目经验。",
        api_key="sk-j8quLgvjg0iMarCYt3xPUJcNsQVMqgOkLsMMS7VoJTPIkw7m",
        stream=True
    )
    fun = [
        {"name": "run_code", "description": "执行代码", "code": "代码段"},
        {"name": "eval_expr", "description": "计算表达式,和算数", "code": "表达式：1+1 =2"},
    ]

    History = []

    while True:
        n = input("你：")    # 终端输入保持同步
        if n.strip() == "exit":
            break

        stream, History = await bot.chat(
            query=n,
            history=History,
            tools=bot.functionCalling(fun),
        )

        async for seg in stream:
            print(seg, end="", flush=True)

        print("\n历史轮数:", len(History))


if __name__ == "__main__":
    asyncio.run(main())