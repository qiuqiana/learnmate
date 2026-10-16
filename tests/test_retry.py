import httpx
import pytest

import ai_app.lesson17_chat as chat  #用 chat 这个简称访问模块。

def make_http_error(status_code):
    request = httpx.Request("POST",chat.URL)
    response = httpx.Response(status_code,request=request)

    return httpx.HTTPStatusError(
        "模拟 HTTP 错误",
        request=request,
        response=response
    )

def test_retry_then_success(monkeypatch):
    #monkeypatch为pytest 提供的测试工具，临时替换函数，测试结束后自动恢复。
    calls = []
    delays = []

    def fake_ask_model(api_key,messages):
        calls.append("请求")

        if len(calls) == 1:
            raise  make_http_error(503)

        return "模拟回答"

    def fake_sleep(seconds):
        delays.append(seconds)

    #把真实模型调用临时替换成我们控制的模拟函数。测试结束后自动恢复
    #即把 chat 模块里的 ask_model 临时替换成 fake_ask_model
    monkeypatch.setattr(chat,"ask_model",fake_ask_model)
    monkeypatch.setattr(chat.time,"sleep",fake_sleep)
    #这里的 "test-key" 是模拟值，不会发往接口。
    answer = chat.ask_model_with_retry("test-key",[])

    #检查条件成立，否则测试失败。
    assert answer == "模拟回答"
    assert  len(calls) == 2
    assert delays == [1]

def test_stop_after_three_attempts(monkeypatch):
    calls = []
    delays = []

    def fake_ask_model(api_key, messages):
        calls.append("请求")
        raise make_http_error(503)

    def fake_sleep(seconds):
        delays.append(seconds)

    monkeypatch.setattr(chat, "ask_model", fake_ask_model)
    monkeypatch.setattr(chat.time, "sleep", fake_sleep)

    with pytest.raises(httpx.HTTPStatusError):
        chat.ask_model_with_retry("test-key",[])

    assert len(calls) == 3
    assert delays == [1,2]

def test_do_not_retry_unauthorized(monkeypatch):
    calls = []
    delays = []

    def fake_ask_model(api_key,messages):
        calls.append("请求")
        raise make_http_error(401)

    def fake_sleep(seconds):
        delays.append(seconds)

    monkeypatch.setattr(chat,"ask_model",fake_ask_model)
    monkeypatch.setattr(chat.time,"sleep",fake_sleep)

    with pytest.raises(httpx.HTTPStatusError):
        chat.ask_model_with_retry("api_key",[])

    assert len(calls) == 1
    assert delays == []

#调用里面特定的函数（ask_model_with_retry）。
#把这个函数内部调用的 ask_model 和 time.sleep 临时替换掉。