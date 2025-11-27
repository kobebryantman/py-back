from typing import List, Dict, Tuple, Optional
from openai import OpenAI

class KimiChat:
    """
    高度封装的 Kimi 多轮对话客户端
    usage:
        bot = KimiChat(api_key="xxx", system="你是一名面试官")
        reply, history = bot.chat("请问我一个问题")
        # 存库/续聊
        reply, history = bot.chat("我的答案是……", history=history)
    """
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
    ):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.system: str = system or self.DEFAULT_SYSTEM
        self.temperature = temperature
        self.max_tokens = max_tokens

    def _build_messages(self, history: Optional[List[Dict[str, str]]]) -> List[Dict[str, str]]:
        """把头 + 历史拼成 openai 格式"""
        msgs = [{"role": "system", "content": self.system}]
        if history:
            msgs.extend(history)
        return msgs

    def chat(
        self,
        query: str,
        history: Optional[List[Dict[str, str]]] = None,
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Tuple[str, List[Dict[str, str]]]:
        """
        发送一句话，返回 (回复内容, 新的历史记录)
        """
        history = history or []
        # 用户问题
        history.append({"role": "user", "content": query})

        completion = self.client.chat.completions.create(
            model=self.MODEL,
            messages=self._build_messages(history),
            temperature=temperature or self.temperature,
            max_tokens=max_tokens or self.max_tokens,
        )
        reply = completion.choices[0].message.content

        # 助手回答
        history.append({"role": "assistant", "content": reply})
        return reply, history


# ------------------- 快速测试 -------------------
if __name__ == "__main__":
    bot = KimiChat(api_key="sk-j8quLgvjg0iMarCYt3xPUJcNsQVMqgOkLsMMS7VoJTPIkw7m")
    ans, hist = bot.chat("你好，我叫李雷，1+1等于多少？")
    print(ans)
    ans, hist = bot.chat("那 1+2 呢？", hist)
    print(ans)