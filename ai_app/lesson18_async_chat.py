import asyncio
import os
from time import  perf_counter

import httpx

URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-flash"
SYSTEM_PROMPT = "你是一名 Python 学习助手，请用中文简洁准确地回答。"

async def ask_model(client, api_key, question):
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system","content": SYSTEM_PROMPT},
            {"role": "user", "content": question}
        ],
        "thinking": {"type": "disabled"},
        "stream": False,
        "max_tokens": 256
    }

    #await client.post()	异步发送请求并等待响应; 发送请求需要等待网络
    response = await client.post(
        URL,
        headers = headers,
        json = payload
    )

    #这些操作是在内存中处理已经收到的数据，不需要 await
    response.raise_for_status()
    data = response.json()
    choice = data["choices"][0]
    answer = choice["message"]["content"]

    if not isinstance(answer,str) or answer.strip() == "":
        raise ValueError("模型没有返回有效回答。")

    return{
        "answer":answer,
        "finish_reason": choice["finish_reason"]
    }

async def main():
    api_key = os.getenv("DEEPSEEK_API_KEY","").strip()

    if api_key == "":
        print("尚未配置 DEEPSEEK_API_KEY。")
        return

    questions = [
        "请用两句话解释 Python 列表。",
        "请用两句话解释 Python 字典。",
        "请用两句话解释 Python 元组。"
    ]

    timeout = httpx.Timeout(60.0,connect=10.0)
    start = perf_counter()

    #httpx.AsyncClient	异步 HTTP 客户端
    #async with	管理客户端生命周期，退出时关闭连接资源; 它允许进入和退出资源管理过程包含异步操作
    async with httpx.AsyncClient(timeout = timeout) as client:
        #收集各任务结果，包括失败任务的异常
        results = await asyncio.gather(
            ask_model(client,api_key,questions[0]),
            ask_model(client, api_key, questions[1]),
            ask_model(client, api_key, questions[2]),
            return_exceptions = True
            #因此 results 中每一项可能是：-成功时返回的字典。-失败时产生的异常对象。 程序再通过 isinstance() 区分处理。
            #这样，一个问题失败时，另一个问题的成功结果仍然可以展示
            #注意：异常被收集为结果，不代表失败的请求变成功了。
        )

    elapsed = perf_counter() - start

    #使用 zip() 将两个列表中相同位置的元素配对。gather() 按传入顺序返回结果，所以可以把问题和结果对应起来。
    for question,result in zip(questions,results):
        print(f"\n问题：{question}")

        if isinstance(result,httpx.HTTPStatusError):
            print(f"请求失败，状态码：{result.response.status_code}")
        elif isinstance(result,Exception):
            print(f"处理失败：{type(result).__name__}：{result}")
        else:
            print("回答：", result["answer"])
            print("结束原因：", result["finish_reason"])

    print(f"\n本批任务总耗时：{elapsed:.2f} 秒")

if __name__ == "__main__":
    asyncio.run(main())