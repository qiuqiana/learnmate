"""环境配置集中管理；默认离线演示，不自动产生模型 API 费用。"""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
MODEL = "BAAI/bge-small-zh-v1.5"
REVISION = "7999e1d3359715c523056ef9478215996d62a620"
QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："


@dataclass(frozen=True)
class Settings:
    # demo 使用 JSON 和确定性示例回复；live 使用 MySQL、BGE、DeepSeek。
    mode: str = "demo"
    data_dir: Path = ROOT / "data" / "learnmate-demo"
    database_url: str = ""
    api_key: str = ""
    api_url: str = "https://api.deepseek.com/chat/completions"
    model: str = "deepseek-flash"
    embedding: str = "hash"
    storage: str = "json"
    api_token: str = ""
    max_upload_bytes: int = 10 * 1024 * 1024
    max_context_chars: int = 6000
    max_agent_steps: int = 4
    max_concurrent: int = 2

    @classmethod
    def from_env(cls):
        # 只读取本项目的 .env；不覆盖终端中已经设置的变量。
        load_dotenv(ROOT / ".env", override=False)
        mode = os.getenv("LEARNMATE_MODE", "demo")
        if mode not in ("demo", "live"):
            raise ValueError("LEARNMATE_MODE 只能是 demo 或 live")
        settings = cls(
            mode=mode,
            # 数据目录不随生成模式变化，否则切换 live 后会失去已建好的向量索引。
            data_dir=Path(os.getenv("LEARNMATE_DATA_DIR", str(ROOT / "data" / "learnmate"))).resolve(),
            database_url=os.getenv("DATABASE_URL", ""),
            api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
            api_url=os.getenv("DEEPSEEK_API_URL", cls.api_url),
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-flash"),
            embedding=os.getenv("LEARNMATE_EMBEDDING", "bge" if mode == "live" else "hash"),
            api_token=os.getenv("LEARNMATE_API_TOKEN", ""),
            storage=os.getenv("LEARNMATE_STORAGE", "mysql" if os.getenv("DATABASE_URL") else "json"),
        )
        if not settings.data_dir.is_relative_to(ROOT):
            raise ValueError("本项目的数据目录必须位于 E:\\Codex\\ai-learning 内")
        if mode == "live" and not settings.database_url.startswith("mysql+pymysql://"):
            raise ValueError("live 模式需要 mysql+pymysql:// 格式的 DATABASE_URL")
        if settings.embedding not in ("hash", "bge"):
            raise ValueError("LEARNMATE_EMBEDDING 只能是 hash 或 bge")
        if mode == "live" and settings.embedding != "bge":
            raise ValueError("live 模式必须使用真实 BGE 向量")
        if settings.storage not in ("json", "mysql"):
            raise ValueError("LEARNMATE_STORAGE 必须为 json 或 mysql")
        if mode == "live" and settings.storage != "mysql":
            raise ValueError("live 模式必须使用 MySQL")
        return settings

