"""记录工具与检索状态，不记录用户原文或密钥。"""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import os

def get_logger():
    logger = logging.getLogger("oral_health")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    logger.propagate = False
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    directory = Path(os.environ.get("LOG_DIR", str(Path(__file__).resolve().parent / "logs")))
    directory.mkdir(parents=True, exist_ok=True)
    for handler in (logging.StreamHandler(), RotatingFileHandler(
        directory / "app.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")):
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger

def log_result(logger, result):
    logger.info("intent=%s tools=%s evidence=%s", result["intent"], result["trace"],
                [(e["id"],e["similarity"]) for e in result["evidence"]])
