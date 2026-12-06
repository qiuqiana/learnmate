"""本机验收：真实 BGE、Chroma、MySQL，生成部分明确保持离线演示。"""
import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from learnmate.api import create_app
from learnmate.config import ROOT, Settings
from learnmate.service import Service


def main():
    settings = Settings.from_env()
    if settings.mode != "demo":
        raise SystemExit("验收脚本只接受 demo 模式，防止产生意外 API 费用")
    service = Service(settings)
    imported, failed = [], []
    for path in sorted((ROOT / "examples" / "documents").rglob("*")):
        if path.is_file() and path.suffix.lower() in (".txt", ".md", ".pdf"):
            source = path.relative_to(ROOT / "examples" / "documents").as_posix().replace("/", "__")
            try:
                document = service.ingest(source, path.read_bytes())
                imported.append({"source": source, "chunks": document["chunk_count"]})
            except ValueError as error:
                failed.append({"source": source, "error": str(error)})
    with TestClient(create_app(settings, service)) as client:
        headers = {"Authorization": "Bearer " + settings.api_token} if settings.api_token else {}
        client.headers.update(headers)
        health = client.get("/health").json()
        answer_response = client.post("/chat", json={"question": "函数没有显式返回值时返回什么？"})
        assert answer_response.status_code == 200, answer_response.text
        answer = answer_response.json()
        assert any("None" in c["text"] for c in answer["citations"])
        plan_response = client.post("/plans", json={"goal": "Python 参数与返回值练习", "daily_minutes": 90})
        assert plan_response.status_code == 200, plan_response.text
        action = plan_response.json()
        confirm = client.post(f"/actions/{action['id']}/confirm", json={"confirm": True})
        assert confirm.status_code == 200, confirm.text
        again = client.post(f"/actions/{action['id']}/confirm", json={"confirm": True})
        assert confirm.json() == again.json()
        record = client.post("/records", headers={"Idempotency-Key": "acceptance-example-v1", **headers},
                             json={"topic": "演示：Python函数", "minutes": 30})
        assert record.status_code == 201, record.text
        agent = client.post("/agent", json={"question": "统计我的学习时长"})
        assert agent.status_code == 200, agent.text
        result = {"health": health, "imported": imported, "rejected": failed,
                  "question": "函数没有显式返回值时返回什么？", "answer": answer,
                  "plan_confirmation_idempotent": True, "statistics": client.get("/statistics").json(),
                  "agent": agent.json(), "paid_model_calls": 0}
    output = ROOT / "artifacts"
    output.mkdir(exist_ok=True)
    (output / "acceptance.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), "utf-8")
    subprocess.run([sys.executable, "-m", "learnmate.cli", "evaluate"], cwd=ROOT, check=True)
    print("Acceptance passed: real embeddings/index/database; no paid model calls.")


if __name__ == "__main__":
    main()
