#! /usr/bin/env python
# coding=utf-8
import os
import time
import json
import sys
from aliyunsdkcore.client import AcsClient
from aliyunsdkcore.request import CommonRequest
from dotenv import load_dotenv

def get_token():
    """
    获取阿里云 Access Token
    :return: token string, expireTime int
    """
    # 加载 .env 文件
    # 尝试加载当前目录及上级目录的 .env 文件
    load_dotenv()

    # 如果没有加载到，尝试指定路径（相对于当前文件）
    if not os.getenv('ALIYUN_AK_ID'):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # 向上找 3 层到 py-back 根目录
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
        env_path = os.path.join(project_root, '.env')
        if os.path.exists(env_path):
            load_dotenv(env_path)

    access_key_id = os.getenv('ALIYUN_AK_ID')
    access_key_secret = os.getenv('ALIYUN_AK_SECRET')

    if not access_key_id or not access_key_secret:
        print("错误: 未找到 ALIYUN_AK_ID 或 ALIYUN_AK_SECRET 环境变量。")
        print("请在 .env 文件中配置这些变量，或者直接设置环境变量。")
        return None, None

    # 创建AcsClient实例
    client = AcsClient(
       access_key_id,
       access_key_secret,
       "cn-shanghai"
    )

    # 创建request，并设置参数。
    request = CommonRequest()
    request.set_method('POST')
    request.set_domain('nls-meta.cn-shanghai.aliyuncs.com')
    request.set_version('2019-02-28')
    request.set_action_name('CreateToken')

    try: 
       response = client.do_action_with_exception(request)
       # print(response)

       jss = json.loads(response)
       if 'Token' in jss and 'Id' in jss['Token']:
          token = jss['Token']['Id']
          expireTime = jss['Token']['ExpireTime']
          return token, expireTime
       else:
          print("获取Token失败: " + str(response))
          return None, None
    except Exception as e:
       print(e)
       return None, None

if __name__ == "__main__":
    token, expire_time = get_token()
    if token:
        print("token = " + token)
        print("expireTime = " + str(expire_time))
