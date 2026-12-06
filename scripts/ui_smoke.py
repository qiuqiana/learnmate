"""Streamlit 官方 AppTest 验证页面能连接后端并渲染六个业务页签，不调用生成接口。"""
import json

import httpx
from streamlit.testing.v1 import AppTest

from learnmate.config import ROOT


if __name__ == "__main__":
    health = httpx.get("http://127.0.0.1:8000/health", timeout=10, trust_env=False)
    health.raise_for_status()
    ui = httpx.get("http://127.0.0.1:8501/_stcore/health", timeout=10, trust_env=False)
    ui.raise_for_status()
    page = AppTest.from_file(str(ROOT / "learnmate" / "ui.py"), default_timeout=60).run()
    assert not page.exception, [e.message for e in page.exception]
    assert len(page.tabs) == 6, "业务页签未完整渲染"
    result = {"api": health.json(), "ui_health": ui.text,
              "tabs": [tab.label for tab in page.tabs], "exceptions": [], "status": "passed"}
    (ROOT / "artifacts" / "ui_smoke.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), "utf-8")
    print("UI and API smoke checks passed; all six tabs rendered.")
