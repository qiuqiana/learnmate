#连接失败、连接超时	--有限重试
#429 限流、500 服务错误、503 服务繁忙	--等待后有限重试
#400 参数错误、401 密钥错误、402 余额不足、响应 JSON 或字段错误	--直接报错
#读取响应超时   --直接报错，交给用户判断是否再次发送

import os
import httpx
import time

URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-flash"
SYSTEM_PROMPT = "你是一名 Python 学习助手，请用中文简洁准确地回答。"

def ask_model(api_key,messages):
    headers = {  #保存认证信息、内容类型等请求元信息。
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {  #保存模型名称、消息和生成参数等请求内容。
        "model": MODEL,
        "messages": messages,
        "thinking": {"type": "disabled"},
        "stream": False,
        "max_tokens": 256
    }

    response = httpx.post(
        URL,
        headers=headers,
        json=payload,
        timeout=httpx.Timeout(60.0,connect=10.0)
    )

    response.raise_for_status()

    data = response.json()
    choice = data["choices"][0]
    answer = choice["message"]["content"]

    if not isinstance(answer,str) or answer.strip() == "":
        raise ValueError("模型没有返回有效的回答文本。")

    if choice.get("finish_reason") == "length":
        print("提示：回答达到了输出长度上限，可能不完整。")

    return answer

def ask_model_with_retry(api_key,messages,max_attempts=3):
    if max_attempts < 1:
        raise ValueError("max_attempts 必须至少为1。")

    for attempt in range(1,max_attempts+1):
        try:
            return  ask_model(api_key,messages)
        except httpx.HTTPStatusError as error:
            if error.response.status_code not in (429,500,503):
                raise
            if attempt == max_attempts:
                raise
        except (httpx.ConnectError,httpx.ConnectTimeout):
            if attempt == max_attempts:
                raise

        wait_seconds = 2 ** (attempt - 1)
        print(f"第{attempt}次请求失败，"f"{wait_seconds}秒后重试。")
        time.sleep(wait_seconds)


def main():
    api_key = os.getenv("DEEPSEEK_API_KEY","").strip()

    if api_key == "":
        print("尚未配置 DEEPSEEK_API_KEY，请在当前终端设置密钥。")
        raise SystemExit(1)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    print("输入问题开始聊天，输入 q 退出。")

    while True:
        question = input("\n你：").strip()

        if question == "q":
            print("对话结束。")
            break

        if question == "":
            print("问题不能为空。")
            continue

        if question == "/clear":
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT}
            ]
            print("已清空对话历史。")
            continue

        request_messages = messages + [
            {"role": "user", "content": question}
        ]

        try:
            print("正在请求 DeepSeek……")
            answer = ask_model_with_retry(api_key,request_messages)

        except httpx.RequestError as error:
            print(f"网络请求失败：{error}")
            print("本轮未加入历史，可以重新输入。")
            continue
        except httpx.HTTPStatusError as error:
            print(f"API 请求失败：{error.response.status_code}")
            print("本轮未加入历史，可以重新输入。")
            continue
        except (ValueError, KeyError, IndexError, TypeError) as error:
            print(f"响应解析失败：{error}")
            print("本轮未加入历史，可以重新输入。")
            continue

        messages = request_messages + [
            {"role":"assistant","content":answer}
        ]

        print(f"\n助手：{answer}")
        print(f"当前历史消息数：{len(messages)}")

if __name__ == "__main__":
    main()