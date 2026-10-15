import json
import  os
from random import choice

import httpx

URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-flash"

def main():
    api_key = os.getenv("DEEPSEEK_API_KEY","").strip()

    if api_key == "":
        print("尚未配置 DEEPSEEK_API_KEY，请在当前终端设置密钥。")
        raise SystemExit(1)

    #question = "请用三句话向 Python 初学者解释：什么是函数？"
    question = input("你想了解什么问题：").strip()

    if question == "":
        print("问题不能为空。")
        return

    headers = {
        "Authorization":f"Bearer {api_key}",  #接口规定的认证写法，与密钥之间有一个空格
        "Content-Type":"application/json"
    }

    payload = {
        "model":MODEL,  #指定使用的模型
        "messages":[  #本次发给模型的消息列表
            {
                "role":"system",
                "content": "你是一名 Python 学习助手，请用中文简洁准确地回答。"
            },
            {
                "role": "user",
                "content": question
            }
        ],
        "thinking": {"type": "disabled"}, #本次使用非思考模式
        "stream": False,                  #等待完整响应后，再读取结果
        "max_tokens": 256                 #限制最多生成的 Token 数量，不等同于字数
    }

    try:
        print("正在请求 DeepSeek，请稍候……")

        responses = httpx.post(URL,headers = headers,json = payload,timeout = 60.0)
        #headers=headers 传入请求头，json=payload 则由 HTTPX 将 Python 字典编码为 JSON 请求体。相关参数见 DeepSeek 对话补全文档。
        print("HTTP 状态码：",responses.status_code)
        responses.raise_for_status()

        data = responses.json()
        choice = data["choices"][0]
        answer = choice["message"]["content"]

        print()
        print("模型回答：")
        print(answer)
        print()
        print("结束原因：", choice["finish_reason"])

    except httpx.RequestError as error:
        print(f"网络请求未能正常完成：{error}")
        raise SystemExit(1)
    except httpx.HTTPStatusError as error:
        print(f"API 请求失败，状态码：{error.response.status_code}")
        print("错误详情：", error.response.text)
        raise SystemExit(1)
    except json.JSONDecodeError:
        print("响应内容不是合法 JSON。")
        raise SystemExit(1)
    except (KeyError,IndexError,TypeError):
        print("响应数据结构不符合预期。")
        raise SystemExit(1)

if __name__ == "__main__":
    main()