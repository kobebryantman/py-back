import asyncio
import sys
sys.path.insert(0, 'D:/store/code/visual-interview/visual-interview-back/py-back/src')
from Utils.difyTools.difyClient import difyChat
from Utils.difyTools.apiType import requestMessageType, responseModeType

class Config:
    api_key = "app-pqWazkKLm6rF05bbwZ5VyeIy"
    base_url = "http://localhost/v1"

async def test_chatflow_streaming():
    client = difyChat(Config())
    conversation_id = None
    
    try:
        questions = [
            "你好，请介绍一下你自己",
            "你能做什么？",
            "谢谢你的介绍"
        ]
        
        print("开始流式 ChatFlow 多轮对话测试...")
        print("=" * 50)
        
        for i, question in enumerate(questions, 1):
            print(f"\n第 {i} 轮对话:")
            print(f"用户: {question}")
            print(f"对话ID: {conversation_id if conversation_id else '新对话'}")
            print("AI: ", end='', flush=True)
            
            request = requestMessageType(
                input={},
                query=question,
                response_mode=responseModeType.STREAMING,
                user="test_user"
            )
            
            async for chunk in client.chatFlowStreaming(request, conversation_id=conversation_id):
                event = chunk.get('event')
                print(chunk)
                if event == 'message':
                    content = chunk.get('answer', '')
                    print(content, end='', flush=True)
                elif event == 'message_end':
                    metadata = chunk.get('metadata', {})
                    conversation_id = chunk.get('conversation_id')
                    usage = metadata.get('usage', {})
                    print(f"\n[Tokens: {usage.get('total_tokens', 0)}]")
                    print(f"对话ID: {conversation_id}")
            
            print("-" * 50)
        
        print("\n" + "=" * 50)
        print("多轮对话测试成功！")
        print(f"最终对话ID: {conversation_id}")
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.close()

if __name__ == "__main__":
    asyncio.run(test_chatflow_streaming())
