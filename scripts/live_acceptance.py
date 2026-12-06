"""少量真实接口验收：RAG、计划、只读 Agent；记录 Token 用量，不记录密钥。"""
import asyncio
import json
from datetime import datetime, timezone

from learnmate.agent import run_agent
from learnmate.config import ROOT, Settings
from learnmate.schemas import ChatRequest, PlanRequest
from learnmate.service import Service


async def main():
    settings = Settings.from_env()
    if settings.mode != "live" or not settings.api_key:
        raise SystemExit("需要 live 配置与本地密钥")
    service = Service(settings)
    report = {"created_at": datetime.now(timezone.utc).isoformat(), "model": settings.model,
              "embedding": settings.embedding, "storage": "mysql", "checks": {}}
    try:
        answer = await service.chat(ChatRequest(question="Python 函数没有显式返回值时返回什么？请引用资料。"))
        report["checks"]["rag"] = {"answer": answer["answer"], "usage": answer["usage"],
            "citation_ids_valid": answer["citation_ids_valid"],
            "citations": answer["citations"], "manual_review": {"passed": None, "notes": "待核验事实与支撑关系"}}
        assert answer["citation_ids_valid"], "引用编号检查未通过"
        plan = await service.plan(PlanRequest(goal="已理解 Python 函数语法，练习位置参数和返回值", daily_minutes=60))
        report["checks"]["plan"] = {"payload": plan["payload"], "status": plan["status"]}
        assert sum(s["minutes"] for s in plan["payload"]["plan"]["steps"]) <= 60
        # 真实生成的计划只作为待确认草案，不自动确认写入。
        agent = await run_agent(service, "请调用统计工具，告诉我当前累计学习多少分钟，不要新增或修改记录。")
        report["checks"]["agent"] = agent
        assert any(s["tool"] == "study_statistics" for s in agent["steps"]), "模型未实际调用统计工具"
        report["status"] = "passed"
    except Exception as error:
        report["status"] = "failed"
        report["error_type"] = type(error).__name__
        raise
    finally:
        artifacts = ROOT / "artifacts"
        artifacts.mkdir(exist_ok=True)
        (artifacts / "live_acceptance.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf-8")
        await service.close()
    print("Live RAG, structured plan and read-only tool calls passed. See artifacts/live_acceptance.json.")


if __name__ == "__main__":
    asyncio.run(main())
