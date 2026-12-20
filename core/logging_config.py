import logging
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parents[1] / "logs"


def configure_logging() -> None:
    LOG_DIR.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    console_handler = logging.StreamHandler()
    file_handler = RotatingFileHandler(
        filename=LOG_DIR / f"bot_{timestamp}.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )

    log_files = sorted(LOG_DIR.glob("bot_*.log"), reverse=True)
    old_logs = log_files[10:]

    for log_file in old_logs:
        for backup in LOG_DIR.glob(f"{log_file.name}.[0-9]*"):
            backup.unlink()

        log_file.unlink()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[console_handler, file_handler],
    )
