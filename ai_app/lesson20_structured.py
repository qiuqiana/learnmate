import asyncio
import json
import os
import httpx

from pydantic import ValidationError
from ai_app.lesson20_validation import StudyPlan

URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-flash"

async def create_study_plan(client,api_key,goal):
    schema_text = json.dumps(  #将这个 Python 字典转成 JSON 字符串，以便放进提示词
        StudyPlan.model_json_schema(), #会根据你的数据模型生成 JSON Schema，其中包含字段类型、必填字段、长度和数值限制等
        ensure_ascii=False
    )

    headers = {
        "Authorization":f"Bearer {api_key}",
        "Content-Type":"application/json"
    }

    payload = {
        "model":MODEL,
        "messages":[
            {
                "role": "system",
                "content": (
                    "你是一名学习计划助手。"
                    "根据用户目标和给定的 JSON Schema 制定计划。"
                    "只输出一个 JSON 对象，不要输出 Markdown 代码围栏"
                    "或其他解释文字。"
                )
            },
            {
                "role": "user",
                "content": (
                    f"学习目标：{goal}\n"
                    "请制定2至3个具体学习步骤。\n"
                    f"输出须符合以下 JSON Schema：\n{schema_text}"
                )
            }
        ],
        "response_format": {"type": "json_object"}, #用于要求模型输出 JSON 对象,不等于字段校验
        "thinking": {"type": "disabled"},
        "stream": False,
        "max_tokens": 1024
    }

    response = await client.post(
        URL,
        headers=headers,
        json=payload
    )

    response.raise_for_status()
    data = response.json()
    choice = data["choices"][0]

    if choice.get("finish_reason") != "stop":
        raise ValueError(f"生成未正常完成：{choice.get('finish_reason')}")

    content = choice["message"]["content"]

    if not isinstance(content,str) or content.strip() == "":
        raise ValueError("模型没有返回有效正文。")

    return StudyPlan.model_validate_json(content)

async def main():
    goal = input("你想学习什么：").strip()

    if goal == "":
        print("学习目标不能为空。")
        return

    api_key = os.getenv("DEEPSEEK_API_KEY","").strip()

    if api_key == "":
        print("尚未配置 DEEPSEEK_API_KEY。")
        return

    timeout = httpx.Timeout(60.0,connect=10.0)

    try:
        async with httpx.AsyncClient(timeout = timeout) as client:
            print("正在生成学习计划......")
            plan = await create_study_plan(client,api_key,goal)
    except httpx.HTTPStatusError as error:
        print(f"API 请求失败：{error.response.status_code}")
        return
    except httpx.RequestError as error:
        print(f"网络请求失败：{error}")
        return
    except ValidationError as error:
        print("模型回答未通过数据校验：")
        print(error)
        return
    except (ValueError, KeyError, IndexError, TypeError) as error:
        print(f"响应处理失败：{error}")
        return

    print("\n学习计划校验通过：")
    print(plan.model_dump_json(indent=2))

    total_minutes = 0
    for step in plan.steps:
        print(f"-{step.title}:\n{step.minutes} 分钟")
        total_minutes += step.minutes

    print(f"计划总时长：{total_minutes} 分钟")

if __name__ == "__main__":
    asyncio.run(main())