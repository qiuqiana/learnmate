"""真实 Chroma + 隔离 JSON 业务库；模型调用通过 MockTransport 替代，不产生 API 费用。"""
import asyncio
from dataclasses import replace
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from learnmate.agent import execute, run_agent
from learnmate.api import create_app
from learnmate.config import Settings
from learnmate.knowledge import make_context
from learnmate.llm import DeepSeek, ModelError
from learnmate.schemas import ChatRequest, PlanRequest, RecordInput
from learnmate.service import Service


@pytest.fixture
def service(tmp_path):
    return Service(Settings(data_dir=tmp_path))


@pytest.fixture
def client(service):
    with TestClient(create_app(service.settings, service)) as client:
        yield client


def seed(service):
    return service.ingest("functions.txt", "Python 函数使用 def 定义。没有显式返回值时返回 None。return 结束函数。".encode())


def test_upload_restart_and_source_filter(service):
    document = seed(service)
    again = seed(service)
    assert document["id"] == again["id"]
    assert service.knowledge.collection.count() == 1
    restarted = Service(service.settings)
    assert restarted.search("函数返回 None", source="functions.txt")[0]["source"] == "functions.txt"
    assert restarted.search("函数返回 None", source="missing.txt") == []


def test_replace_removes_stale_chunks(service):
    first = seed(service)
    old_ids = set(service.knowledge.collection.get()["ids"])
    service.ingest("functions.txt", "新版资料：字典保存键值对，列表有序且可变。".encode())
    new_ids = set(service.knowledge.collection.get()["ids"])
    assert old_ids.isdisjoint(new_ids)
    assert service.store.get("documents", first["id"])["status"] == "ready"


def test_delete_excludes_document(service):
    document = seed(service)
    service.delete_document(document["id"])
    assert service.search("函数返回 None") == []
    assert service.knowledge.collection.count() == 0


@pytest.mark.parametrize("filename", ["../secrets.txt", "C:\\x.txt", "/x.md", "script.exe", "x\x00.txt"])
def test_reject_upload_path(service, filename):
    with pytest.raises(ValueError):
        service.ingest(filename, b"hello")


def test_failed_document_not_searchable(service, monkeypatch):
    document = seed(service)
    monkeypatch.setattr(service.knowledge, "replace_document", lambda *a: (_ for _ in ()).throw(RuntimeError()))
    with pytest.raises(ValueError):
        service.ingest("functions.txt", b"new version")
    assert service.store.get("documents", document["id"])["status"] == "failed"
    assert service.search("函数返回 None") == []


def test_recover_interrupted_and_retry(service):
    document = seed(service)
    document["status"] = "indexing"
    service.store.put("documents", document)
    service.recover()
    assert service.store.get("documents", document["id"])["status"] == "failed"
    assert service.retry_document(document["id"])["status"] == "ready"


def test_recover_missing_index_and_rebuild_unchanged_file(service):
    document = seed(service)
    service.knowledge.delete(document["id"])
    service.recover()
    assert service.store.get("documents", document["id"])["status"] == "failed"
    assert service.retry_document(document["id"])["status"] == "ready"
    assert service.knowledge.document_count(document["id"]) == 1


def test_context_budget_preserves_citation_mapping():
    hits = [{"source": "x.txt", "text": "a" * 1000, "chunk_id": "x"}]
    context, citations = make_context(hits, 60)
    assert len(context) <= 60
    assert citations[0]["label"] == "S1"
    assert citations[0]["text"] in context


def test_json_transaction_rolls_back(service):
    with pytest.raises(RuntimeError), service.store.transaction() as tx:
        tx.put("records", {"id": "x"})
        raise RuntimeError()
    assert service.store.get("records", "x") is None


def test_write_requires_confirmation_and_is_idempotent(service):
    result = asyncio.run(execute(service, "propose_record", {"topic": "Python", "minutes": 30}))
    assert service.stats()["record_count"] == 0
    first = service.confirm(result["id"])
    second = service.confirm(result["id"])
    assert first == second
    assert service.stats()["total_minutes"] == 30


def test_cancel_prevents_write(service):
    action = service.pending("add_record", {"topic": "Python", "minutes": 30})
    service.cancel(action["id"])
    with pytest.raises(ValueError):
        service.confirm(action["id"])
    assert service.stats()["record_count"] == 0


def test_delete_record_confirmation(service):
    record = service.add_record(RecordInput(topic="Python", minutes=20))
    action = service.pending("delete_record", {"record_id": record["id"]})
    assert service.stats()["record_count"] == 1
    service.confirm(action["id"])
    assert service.stats()["record_count"] == 0


@pytest.mark.parametrize("minutes", [1, 90, 600])
def test_plan_budget_and_save(service, minutes):
    action = asyncio.run(service.plan(PlanRequest(goal="练习 Python 函数", daily_minutes=minutes)))
    assert sum(s["minutes"] for s in action["payload"]["plan"]["steps"]) <= minutes
    assert service.store.list("plans") == []
    service.confirm(action["id"])
    assert len(service.store.list("plans")) == 1


def test_agent_rejects_unknown_tool(service):
    with pytest.raises(ValueError):
        asyncio.run(execute(service, "run_shell", {"command": "anything"}))


def test_demo_agent_pending_only(service):
    result = asyncio.run(run_agent(service, "记录学习 Python函数 30 分钟"))
    assert result["pending_actions"]
    assert service.stats()["record_count"] == 0


def test_api_upload_search_chat_and_validation(client):
    assert client.get("/health").status_code == 200
    assert client.post("/documents", files={"file": ("notes.txt", "函数没有显式返回值时返回 None。".encode())}).status_code == 201
    assert client.post("/chat", json={"question": "  "}).status_code == 422
    result = client.post("/chat", json={"question": "函数返回值是什么"})
    assert result.status_code == 200
    assert result.json()["citations"]
    assert result.json()["facts_verified"] is False
    history = client.get(f"/sessions/{result.json()['session_id']}/messages").json()
    assert [h["role"] for h in history] == ["user", "assistant"]


def test_api_no_evidence_and_missing_session(client):
    result = client.post("/chat", json={"question": "函数返回什么"}).json()
    assert result["citations"] == []
    assert "证据" in result["answer"]
    assert client.post("/chat", json={"question": "x", "session_id": "missing"}).status_code == 404


def test_api_idempotency_and_bad_types(client):
    payload = {"topic": "Python", "minutes": 30}
    for _ in range(2):
        assert client.post("/records", json=payload, headers={"Idempotency-Key": "same"}).status_code == 201
    assert len(client.get("/records").json()) == 1
    assert client.post("/records", json={**payload, "minutes": "30"}, headers={"Idempotency-Key": "other"}).status_code == 422
    assert client.post("/records", json=payload).status_code == 422


def test_api_authentication(service):
    settings = replace(service.settings, api_token="test-only")
    with TestClient(create_app(settings, service)) as client:
        assert client.get("/records").status_code == 401
        assert client.get("/records", headers={"Authorization": "Bearer test-only"}).status_code == 200


def test_llm_retry_503_and_no_retry_401(monkeypatch):
    async def no_sleep(seconds):
        pass
    monkeypatch.setattr("learnmate.llm.asyncio.sleep", no_sleep)
    calls = []
    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(503)
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": "OK"}}]})
    async def run():
        model = DeepSeek(Settings(api_key="mock-only"), httpx.MockTransport(handler))
        assert (await model.complete([]))["message"]["content"] == "OK"
        await model.close()
    asyncio.run(run())
    assert len(calls) == 2
    calls.clear()
    def unauthorized(request):
        calls.append(request)
        return httpx.Response(401)
    async def rejected():
        model = DeepSeek(Settings(api_key="mock-only"), httpx.MockTransport(unauthorized))
        with pytest.raises(ModelError, match="401"):
            await model.complete([])
        await model.close()
    asyncio.run(rejected())
    assert len(calls) == 1


def test_llm_read_timeout_not_retried():
    calls = []
    def handler(request):
        calls.append(1)
        raise httpx.ReadTimeout("simulated", request=request)
    async def run():
        model = DeepSeek(Settings(api_key="mock-only"), httpx.MockTransport(handler))
        with pytest.raises(ModelError):
            await model.complete([])
        await model.close()
    asyncio.run(run())
    assert calls == [1]


def test_live_chat_failed_request_does_not_save_history(service):
    seed(service)
    service.settings = replace(service.settings, mode="live")
    async def fail(*args, **kwargs):
        raise ModelError("simulated")
    service.llm.complete = fail
    with pytest.raises(ModelError):
        asyncio.run(service.chat(ChatRequest(question="函数返回什么")))
    assert service.store.list("messages") == []


def test_live_invalid_citation_is_not_adopted(service):
    seed(service)
    service.settings = replace(service.settings, mode="live")
    async def fake(*args, **kwargs):
        return {"message": {"content": "错误的引用 [S99]"}, "usage": {}}
    service.llm.complete = fake
    result = asyncio.run(service.chat(ChatRequest(question="函数返回什么")))
    assert result["citation_ids_valid"] is False
    assert "未采用" in result["answer"]


def test_live_agent_loop_is_bounded(service):
    service.settings = replace(service.settings, mode="live")
    calls = []
    async def fake(*args, **kwargs):
        calls.append(1)
        return {"message": {"content": None, "tool_calls": [
            {"id": str(len(calls)), "type": "function", "function": {
                "name": "propose_record", "arguments": '{"topic":"Python","minutes":30}'}}]}, "usage": {}}
    service.llm.complete = fake
    result = asyncio.run(run_agent(service, "记录 Python 30 分钟"))
    assert len(calls) == service.settings.max_agent_steps
    assert len(result["pending_actions"]) == 1
    assert service.stats()["record_count"] == 0


def test_live_plan_rejects_over_budget(service):
    service.settings = replace(service.settings, mode="live")
    async def fake(*args, **kwargs):
        return {"message": {"content": '{"topic":"Python","steps":[{"title":"练习","minutes":60}]}'}}
    service.llm.complete = fake
    with pytest.raises(ValueError, match="超出"):
        asyncio.run(service.plan(PlanRequest(goal="Python", daily_minutes=30)))
    assert service.store.list("actions") == []
