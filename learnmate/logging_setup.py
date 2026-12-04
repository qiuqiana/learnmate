"""日志轮换；只记录状态、耗时与 Token，不记录密钥或完整用户正文。"""
import logging
from logging.handlers import RotatingFileHandler


def setup_logging(data_dir):
    directory = data_dir / "logs"
    directory.mkdir(parents=True, exist_ok=True)
    path = str((directory / "learnmate.log").resolve())
    logger = logging.getLogger("learnmate")
    logger.setLevel(logging.INFO)
    if not any(getattr(handler, "baseFilename", None) == path for handler in logger.handlers):
        handler = RotatingFileHandler(path, maxBytes=512_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
        logger.addHandler(handler)
