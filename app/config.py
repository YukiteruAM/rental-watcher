import os
import yaml
from dotenv import load_dotenv


def load_config(path: str | None = None) -> dict:
    load_dotenv()
    path = path or os.getenv("CONFIG_PATH", "config.yaml")
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    cfg.setdefault("currency", "RUB")
    cfg.setdefault("schedule", {})
    cfg.setdefault("http", {})
    cfg.setdefault("notify", {})
    cfg.setdefault("filters", {})
    cfg.setdefault("sources", [])
    cfg["env"] = {
        "token": os.getenv("TELEGRAM_BOT_TOKEN", ""),
        "chat_id": os.getenv("TELEGRAM_CHAT_ID", ""),
        "db_path": os.getenv("DB_PATH", "data/listings.db"),
        "health_port": int(os.getenv("HEALTH_PORT", "8080")),
        "log_level": os.getenv("LOG_LEVEL", "INFO"),
        "user_agent": os.getenv("USER_AGENT", "rental-watcher/0.1"),
    }
    return cfg
