"""从用户授权的 Codex 目录导入已有密钥，不打印密钥，不访问其他目录。"""
import re
from pathlib import Path

from dotenv import dotenv_values, set_key

ROOT = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    path = ROOT / ".env"
    existing = dotenv_values(path)
    if not existing.get("DEEPSEEK_API_KEY"):
        source = ROOT.parent / "env_api_key.txt"
        text = source.read_text("utf-8-sig") if source.exists() else ""
        match = re.search(r"sk-[A-Za-z0-9_-]{16,}", text)
        if not match:
            raise SystemExit("未找到可用密钥，未修改配置")
        set_key(str(path), "DEEPSEEK_API_KEY", match.group(0))
    set_key(str(path), "LEARNMATE_MODE", "live")
    set_key(str(path), "LEARNMATE_STORAGE", "mysql")
    set_key(str(path), "LEARNMATE_EMBEDDING", "bge")
    if not existing.get("LEARNMATE_DATA_DIR"):
        set_key(str(path), "LEARNMATE_DATA_DIR", str(ROOT / "data" / "learnmate-demo"))
    print("Local model configuration updated. Secret values were not printed.")
