import requests
import json

BASE_URL = "http://localhost:8000"

def test_get_conversations():
    print("测试获取对话列表...")
    try:
        response = requests.get(f"{BASE_URL}/api/dify/conversations")
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")
    except Exception as e:
        print(f"错误: {e}")

def test_create_conversation():
    print("\n测试创建对话...")
    try:
        data = {
            "title": "测试对话",
            "app_type": "chat",
            "app_id": ""
        }
        response = requests.post(f"{BASE_URL}/api/dify/conversations", json=data)
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")
    except Exception as e:
        print(f"错误: {e}")

def test_chat_blocking():
    print("\n测试同步对话...")
    try:
        data = {
            "query": "你好，请介绍一下你自己",
            "inputs": {},
            "response_mode": "blocking",
            "conversation_id": None,
            "files": []
        }
        response = requests.post(f"{BASE_URL}/api/dify/chat/blocking", json=data)
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")
    except Exception as e:
        print(f"错误: {e}")

def test_chat_streaming():
    print("\n测试流式对话...")
    try:
        data = {
            "query": "你好",
            "inputs": {},
            "response_mode": "streaming",
            "conversation_id": None,
            "files": []
        }
        response = requests.post(f"{BASE_URL}/api/dify/chat", json=data, stream=True)
        print(f"状态码: {response.status_code}")
        print("SSE 事件流:")
        for line in response.iter_lines():
            if line:
                line = line.decode('utf-8')
                print(line)
    except Exception as e:
        print(f"错误: {e}")

def test_workflow_blocking():
    print("\n测试同步工作流...")
    try:
        data = {
            "inputs": {},
            "response_mode": "blocking",
            "workflow_id": None,
            "timeout": 300
        }
        response = requests.post(f"{BASE_URL}/api/dify/workflow/blocking", json=data)
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")
    except Exception as e:
        print(f"错误: {e}")

def test_workflow_streaming():
    print("\n测试流式工作流...")
    try:
        data = {
            "inputs": {},
            "response_mode": "streaming",
            "workflow_id": None,
            "timeout": 300
        }
        response = requests.post(f"{BASE_URL}/api/dify/workflow", json=data, stream=True)
        print(f"状态码: {response.status_code}")
        print("SSE 事件流:")
        for line in response.iter_lines():
            if line:
                line = line.decode('utf-8')
                print(line)
    except Exception as e:
        print(f"错误: {e}")

if __name__ == "__main__":
    print("=" * 50)
    print("Dify 接口测试")
    print("=" * 50)
    
    test_get_conversations()
    test_create_conversation()
    test_chat_blocking()
    test_chat_streaming()
    test_workflow_blocking()
    test_workflow_streaming()
    
    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)
