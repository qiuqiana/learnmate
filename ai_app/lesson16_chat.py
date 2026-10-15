import os
import httpx
from pyexpat.errors import messages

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
        timeout=60.0
    )

    response.raise_for_status()

    data = response.json()
    choice = data["choices"][0]
    answer = choice["message"]["content"]

    if not isinstance(answer,str) or answer == "":
        raise ValueError("模型没有返回有效的回答文本。")

    if choice.get("finish_reason") == "length":
        print("提示：回答达到了输出长度上限，可能不完整。")

    return answer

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
            answer = ask_model(api_key,request_messages)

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