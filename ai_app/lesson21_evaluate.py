import asyncio
import json
import os
from datetime import datetime
from pathlib import Path

import httpx

from ai_app.lesson19_prompts import MODEL,ask_model
from ai_app.lesson21_dataset import load_dataset

CASE_LIMIT = 6
PROMPT_VERSIONS = ["v2","v3"]

async def main():
    base_directory = Path(__file__).resolve().parent

    try:
        dataset = load_dataset()
        cases = dataset.cases[:CASE_LIMIT] #表示取列表的前 CASE_LIMIT 项

        prompts = {}

        for version in PROMPT_VERSIONS:
            prompt_file = (base_directory / "prompts" / f"teacher_{version}.txt")

            prompt = prompt_file.read_text(encoding="utf-8").strip()

            if prompt == "":
                raise ValueError(f"{version} 提示词为空。")

            prompts[version] = prompt

    except (OSError,ValueError) as error:
        print("评测准备失败：",error)
        return

    api_key = os.getenv("DEEPSEEK_API_KEY","").strip()

    if api_key == "":
        print("尚未配置 DEEPSEEK_API_KEY。")
        return

    run_time = datetime.now().astimezone() #获取当前的本地时间，并且给它加上当前所在时区

    report = {
        "created_at": run_time.isoformat(),
        "dataset_version": dataset.version,
        "model": MODEL,
        "prompts": prompts,
        "generation_config": {
            "thinking": {"type": "disabled"},
            "stream": False,
            "max_tokens": 512
        },
        "planned_results": len(cases) * len(prompts),
        "results": []
    }

    report_directory = base_directory / "reports"
    report_directory.mkdir(parents=True,exist_ok=True)

    filename = run_time.strftime("lesson21_%Y%m%d_%H%M%S_%f.json")
    report_file = report_directory / filename

    timeout = httpx.Timeout(60.0,connect=10.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        for version in PROMPT_VERSIONS:
            for case in cases:
                print(f"\n正在测评：{version} / {case.case_id}")

                record = {"prompt_version": version,
                    "case_id": case.case_id,
                    "category": case.category,
                    "question": case.question,
                    "expected_checks": case.expected_checks,
                    "answer": None,
                    "finish_reason": None,
                    "error": None,
                    "auto_checks": {
                        "response_valid": False,
                        "finished_normally": False
                    },
                    "manual_review": {
                        "passed": None,
                        "notes": ""
                    }
                }

                try:
                    result = await ask_model(
                        client,
                        api_key,
                        case.question,
                        prompts[version]
                    )

                    record["answer"] = result["answer"]
                    record["finish_reason"] = result["finish_reason"]

                    record["auto_checks"]["response_valid"] = True
                    record["auto_checks"]["finished_normally"] = (result["finish_reason"] == "stop")

                    print("回答：",result["answer"])

                except(httpx.HTTPError,ValueError,KeyError,IndexError,TypeError) as error:
                    record["error"] = (f"{type(error).__name__}:{error}")
                    print("失败：",record["error"])

                report["results"].append(record)

                with report_file.open("w",encoding="utf-8") as file:
                    json.dump(report,file,ensure_ascii=False,indent=2)

    auto_pass_count = 0

    for record in report["results"]:
        if all(record["auto_checks"].values()):  #表示自动检查项必须全部为 True，才计入自动通过数量。
            auto_pass_count += 1

    print("\n本次已记录结果：", len(report["results"]))
    print("自动检查全部通过：", auto_pass_count)
    print("注意：自动检查通过不代表事实正确。")
    print("报告位置：", report_file)

if __name__ == "__main__":
    asyncio.run(main())