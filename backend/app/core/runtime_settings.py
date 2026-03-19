"""
运行时设置管理：优先读取 app_settings.json，回退到 .env 配置。
"""
import json
import os
from app.config import settings as env_settings

SETTINGS_FILE = "app_settings.json"

_runtime: dict = {}


def load():
    global _runtime
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            _runtime = json.load(f)


def _save():
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(_runtime, f, indent=2, ensure_ascii=False)


def get(key: str):
    # Always reload from disk so Celery workers see the latest saved settings
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            val = data.get(key)
            if val:
                return val
        except Exception:
            pass
    return _runtime.get(key) or getattr(env_settings, key, None)


def update(data: dict):
    _runtime.update({k: v for k, v in data.items() if v is not None})
    _save()


def get_all() -> dict:
    return {
        "OPENAI_API_KEY": get("OPENAI_API_KEY") or "",
        "OPENAI_BASE_URL": get("OPENAI_BASE_URL") or "",
        "OPENAI_MODEL": get("OPENAI_MODEL") or env_settings.OPENAI_MODEL,
        "OPENAI_REWRITE_MODEL": get("OPENAI_REWRITE_MODEL") or "",
    }
