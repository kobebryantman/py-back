import asyncio
from difyClient import difyChat
from apiType import requestMessageType, responseModeType, conversationRequestMessageType

class Config:
    api_key = "app-pqWazkKLm6rF05bbwZ5VyeIy"
    base_url = "http://localhost/v1"

async def test_get_conversation():
    client = difyChat(Config())
    conversation_id = None
    
    try:
        print("步骤1: 创建对话...")
        request = requestMessageType(
            input={},
            query="你好，请介绍一下你自己",
            response_mode=responseModeType.BLOCKING,
            user="test_user"
        )
        
        result = await client.chatFlow(request)
        conversation_id = result.get('conversation_id')
        print(f"对话创建成功，ID: {conversation_id}")
        print(f"AI回复: {result.get('answer')}")
        print("-" * 50)
        
        print("\n步骤2: 继续对话...")
        request2 = requestMessageType(
            input={},
            query="你能做什么？",
            response_mode=responseModeType.BLOCKING,
            user="test_user"
        )
        
        result2 = await client.chatFlow(request2, conversation_id=conversation_id)
        print(f"AI回复: {result2.get('answer')}")
        print("-" * 50)
        
        print("\n步骤3: 获取对话历史...")
        conv_request = conversationRequestMessageType(
            session_id=conversation_id,
            user="test_user"
        )
        
        messages = await client.getConversationMessages(conv_request)
        print(f"对话消息数量: {len(messages.get('data', []))}")
        print("\n对话历史:")
        for i, msg in enumerate(messages.get('data', []), 1):
            print(f"\n消息 {i}:")
            print(f"  ID: {msg.get('id')}")
            print(f"  用户问题: {msg.get('query')}")
            print(f"  AI回复: {msg.get('answer')}")
            print(f"  创建时间: {msg.get('created_at')}")
        
        print("\n" + "=" * 50)
        print("获取对话内容测试成功！")
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.close()

if __name__ == "__main__":
    asyncio.run(test_get_conversation())
