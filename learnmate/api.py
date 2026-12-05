"""第三十课：FastAPI 接口。启动命令见 README，不在导入时连接数据库。"""
import asyncio
import hmac
import logging
import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from learnmate.agent import run_agent
from learnmate.config import Settings
from learnmate.llm import ModelError
from learnmate.schemas import AgentRequest, ChatRequest, ConfirmRequest, PlanRequest, RecordInput
from learnmate.service import Service
from learnmate.logging_setup import setup_logging

logger = logging.getLogger(__name__)


def create_app(settings=None, service=None):
    @asynccontextmanager
    async def lifespan(app):
        configured = settings or Settings.from_env()
        app.state.settings = configured
        setup_logging(configured.data_dir)
        app.state.service = service or Service(configured)
        await asyncio.to_thread(app.state.service.recover)
        yield
        await app.state.service.close()

    app = FastAPI(title="LearnMate 学习助手", version="0.1.0", lifespan=lifespan)

    def authorized(request: Request, authorization: str = Header(default="")):
        token = request.app.state.settings.api_token
        if token and not hmac.compare_digest(authorization, "Bearer " + token):
            raise HTTPException(401, "访问令牌无效")
        return request.app.state.service

    @app.middleware("http")
    async def timing(request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = str(uuid4())
        response.headers["X-Elapsed-Seconds"] = f"{time.perf_counter() - started:.4f}"
        return response

    @app.exception_handler(KeyError)
    async def missing(request, error):
        return JSONResponse({"detail": "目标不存在"}, status_code=404)

    @app.exception_handler(ValueError)
    async def invalid(request, error):
        return JSONResponse({"detail": str(error)}, status_code=422)

    @app.exception_handler(ModelError)
    async def model_failed(request, error):
        return JSONResponse({"detail": str(error)}, status_code=502)

    @app.exception_handler(SQLAlchemyError)
    async def database_failed(request, error):
        logger.error("database_failure type=%s", type(error).__name__)
        return JSONResponse({"detail": "数据库操作失败，请检查连接或稍后重试"}, status_code=503)

    @app.get("/health")
    def health(request: Request):
        return {"status": "ok", "mode": request.app.state.settings.mode,
                "embedding": request.app.state.settings.embedding,
                "storage": "mysql" if request.app.state.settings.mode == "live" or request.app.state.settings.storage == "mysql" else "demo-json",
                "single_workspace": True}

    @app.get("/documents")
    def documents(s=Depends(authorized)):
        return s.store.list("documents")

    @app.post("/documents", status_code=201)
    async def upload(file: UploadFile = File(...), s=Depends(authorized)):
        content = await file.read(s.settings.max_upload_bytes + 1)
        await file.close()
        return await asyncio.to_thread(s.ingest, file.filename or "", content)

    @app.post("/documents/{identifier}/retry")
    def retry(identifier: str, s=Depends(authorized)):
        return s.retry_document(identifier)

    @app.delete("/documents/{identifier}")
    def delete_document(identifier: str, confirm: bool = Query(default=False), s=Depends(authorized)):
        if not confirm:
            raise HTTPException(409, "删除资料需要 confirm=true")
        return s.delete_document(identifier)

    @app.post("/search")
    def search(body: ChatRequest, s=Depends(authorized)):
        return {"hits": s.search(body.question, body.top_k, body.strategy, body.source),
                "strategy": body.strategy, "embedding": s.settings.embedding}

    @app.post("/chat")
    async def chat(body: ChatRequest, s=Depends(authorized)):
        return await s.chat(body)

    @app.get("/sessions")
    def sessions(s=Depends(authorized)):
        return sorted(s.store.list("sessions"), key=lambda x: x["created_at"], reverse=True)

    @app.get("/sessions/{identifier}/messages")
    def history(identifier: str, s=Depends(authorized)):
        if not s.store.get("sessions", identifier):
            raise KeyError(identifier)
        return sorted(s.store.list("messages", session_id=identifier), key=lambda x: x["created_at"])

    @app.post("/plans")
    async def plan(body: PlanRequest, s=Depends(authorized)):
        return await s.plan(body)

    @app.get("/plans")
    def plans(s=Depends(authorized)):
        return s.store.list("plans")

    @app.get("/records")
    def records(s=Depends(authorized)):
        return s.store.list("records")

    @app.post("/records", status_code=201)
    def record(body: RecordInput, request_id: str = Header(alias="Idempotency-Key", min_length=1, max_length=64),
               s=Depends(authorized)):
        return s.add_record(body, request_id)

    @app.delete("/records/{identifier}")
    def delete_record(identifier: str, s=Depends(authorized)):
        if not s.store.get("records", identifier):
            raise KeyError(identifier)
        return s.pending("delete_record", {"record_id": identifier})

    @app.get("/statistics")
    def stats(s=Depends(authorized)):
        return s.stats()

    @app.get("/actions")
    def actions(s=Depends(authorized)):
        return s.store.list("actions", status="pending")

    @app.post("/actions/{identifier}/confirm")
    def confirm(identifier: str, body: ConfirmRequest, s=Depends(authorized)):
        return s.confirm(identifier)

    @app.post("/actions/{identifier}/cancel")
    def cancel(identifier: str, s=Depends(authorized)):
        return s.cancel(identifier)

    @app.post("/agent")
    async def agent(body: AgentRequest, s=Depends(authorized)):
        return await run_agent(s, body.question)

    return app


app = create_app()
