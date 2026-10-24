import asyncio
import json
import os
from pathlib import Path

import httpx

URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-flash"

async def ask_model(client, api_key, question,system_prompt):
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system","content": system_prompt},
            {"role": "user", "content": question}
        ],
        "thinking": {"type": "disabled"},
        "stream": False,
        "max_tokens": 512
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

    base_directory = Path(__file__).resolve().parent

    questions = [
        "请用两句话解释 Python 列表。",
        "我可以把列表作为字典的键吗？为什么？",
        "我要怎么写列表或者字典的类型提示"
    ]

    records = []
    timeout = httpx.Timeout(60.0,connect=10.0)

    #httpx.AsyncClient	异步 HTTP 客户端
    #async with	管理客户端生命周期，退出时关闭连接资源; 它允许进入和退出资源管理过程包含异步操作
    async with httpx.AsyncClient(timeout = timeout) as client:
        for version in ["v1","v2"]:
            prompt_file = (
                base_directory / "prompts" / f"teacher_{version}.txt"
            )
            #.read_text() 将提示词文件读取为字符串。
            system_prompt = prompt_file.read_text(
                encoding="utf-8"
            ).strip()

            for question in questions:
                print(f"\n===== {version} =====")
                print("问题：", question)

                record = {
                    "model":MODEL,
                    "prompt_version":version,
                    "system_prompt":system_prompt,
                    "question":question
                }

                try:
                    result = await ask_model(
                        client,
                        api_key,
                        question,
                        system_prompt
                    )

                    record["answer"] = result["answer"]
                    record["finish_reason"] = result["finish_reason"]

                    print("回答：",result["answer"])
                    print("结束原因：",result["finish_reason"])

                except(
                        httpx.HTTPError,
                        ValueError,
                        KeyError,
                        IndexError,
                        TypeError
                ) as error:
                    record["error"] = (f"{type(error).__name__}:{error}")
                    print("请求或解析失败：", record["error"])

                records.append(record)

    report_directory = base_directory / "reports"
    report_directory.mkdir(parents = True,exist_ok = True)

    report_file = report_directory / "lesson19_comparison.json"

    with report_file.open("w",encoding="utf-8") as file:
        json.dump(records,file ,ensure_ascii=False,indent=2)

    print(f"\n对比结果已保存：{report_file}")

if __name__ == "__main__":
    asyncio.run(main())