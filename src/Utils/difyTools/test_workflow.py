import asyncio
import json
from difyClient import difyChat
from apiType import requestMessageType, responseModeType

class Config:
    api_key = "app-V9zSsTZgVP0u6DZ3Ln7Kl8ab"
    base_url = "http://localhost/v1"

async def test_workflow_streaming():
    client = difyChat(Config())
    
    try:
        request = requestMessageType(
            input={"query": "你好，请介绍一下你自己"},
            response_mode=responseModeType.STREAMING,
            user="test_user"
        )
        
        print("开始流式 Workflow 测试...")
        print("-" * 50)
        
        async for chunk in client.workFlowStreaming(request):
            event = chunk.get('event')
            print(f"Event: {event}")
            
            if event == 'text_chunk':
                content = chunk.get('data', {}).get('text', '')
                print(content, end='', flush=True)
            elif event == 'node_started':
                print(f"节点开始: {chunk.get('data', {}).get('node_id', '')}")
            elif event == 'node_finished':
                print(f"节点完成: {chunk.get('data', {}).get('node_id', '')}")
                outputs = chunk.get('data', {}).get('outputs', {})
                if outputs:
                    print(f"节点输出: {outputs}")
            elif event == 'workflow_finished':
                print("\n" + "-" * 50)
                print("Workflow 执行完成")
                metadata = chunk.get('data', {})
                print(f"总输出: {metadata.get('outputs', {})}")
            print()
        
        print("-" * 50)
        print("测试成功！")
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.close()

if __name__ == "__main__":
    asyncio.run(test_workflow_streaming())
