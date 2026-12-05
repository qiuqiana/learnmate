"""完整测试入口；只连接明确指定的 *_test 数据库。"""
import os
from pathlib import Path

from dotenv import load_dotenv
import pytest

ROOT = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    load_dotenv(ROOT / ".env", override=False)
    temporary = ROOT / "data" / "test-runs"
    temporary.mkdir(parents=True, exist_ok=True)
    os.environ["TEMP"] = str(temporary)
    os.environ["TMP"] = str(temporary)
    artifacts = ROOT / "artifacts"
    artifacts.mkdir(exist_ok=True)
    raise SystemExit(pytest.main([str(ROOT / "tests"), "-q", "--basetemp", str(temporary / "suite"),
                                 "--junitxml", str(artifacts / "tests.xml")]))
