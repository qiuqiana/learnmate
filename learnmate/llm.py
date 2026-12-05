"""复用异步客户端，有限重试；不把日志或异常中的密钥暴露给界面。"""
import asyncio
import json
import logging
import time

import httpx

logger = logging.getLogger(__name__)


class ModelError(Exception):
    pass


class DeepSeek:
    def __init__(self, settings, transport=None):
        self.settings = settings
        self.semaphore = asyncio.Semaphore(settings.max_concurrent)
        self.client = httpx.AsyncClient(timeout=httpx.Timeout(90, connect=10), transport=transport)

    async def close(self):
        await self.client.aclose()

    async def complete(self, messages, tools=None, json_mode=False):
        if not self.settings.api_key:
            raise ModelError("尚未配置 DEEPSEEK_API_KEY")
        payload = {"model": self.settings.model, "messages": messages,
                   "thinking": {"type": "disabled"}, "stream": False, "max_tokens": 1200}
        if tools:
            payload["tools"] = tools
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        start = time.perf_counter()
        async with self.semaphore:
            for attempt in range(3):
                try:
                    response = await self.client.post(self.settings.api_url, json=payload,
                        headers={"Authorization": f"Bearer {self.settings.api_key}"})
                    response.raise_for_status()
                    break
                except (httpx.ConnectError, httpx.ConnectTimeout) as error:
                    if attempt == 2:
                        raise ModelError("连接模型服务失败，请稍后重试") from error
                except httpx.HTTPStatusError as error:
                    if error.response.status_code not in (429, 500, 502, 503, 504) or attempt == 2:
                        raise ModelError(f"模型服务返回 HTTP {error.response.status_code}") from error
                except httpx.RequestError as error:
                    # ReadTimeout 可能发生在服务已处理请求后，不自动重复提交。
                    raise ModelError("模型请求超时或传输失败，本次未重试") from error
                await asyncio.sleep(2 ** attempt)
        try:
            data = response.json()
            choice = data["choices"][0]
            message = choice["message"]
            if choice.get("finish_reason") not in ("stop", "tool_calls"):
                raise ModelError("模型输出被截断或未正常结束，请缩短请求")
            if not isinstance(message, dict) or not (message.get("tool_calls") or isinstance(message.get("content"), str)):
                raise ModelError("模型响应结构无效")
            usage = data.get("usage", {})
            # 只记录耗时与用量；不记录用户正文、请求头和密钥。
            logger.info("model_request model=%s elapsed=%.3f tokens=%s", self.settings.model,
                        time.perf_counter() - start, usage.get("total_tokens"))
            return {"message": message, "usage": usage,
                    "elapsed_seconds": round(time.perf_counter() - start, 3)}
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise ModelError("模型响应解析失败") from error
