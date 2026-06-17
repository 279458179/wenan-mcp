from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path


APP_NAME = "MediaCopyAssistant"


@dataclass
class AppConfig:
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_timeout: int = 60
    douyin_hot_url: str = "https://v2.xxapi.cn/api/douyinhot"
    xhs_hot_url: str = "https://api-hot.imsyy.top/xiaohongshu"
    tikhub_api_key: str = ""


def config_dir() -> Path:
    root = os.environ.get("APPDATA") or str(Path.home())
    path = Path(root) / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_path() -> Path:
    return config_dir() / "config.json"


def load_config() -> AppConfig:
    path = config_path()
    if not path.exists():
        return AppConfig()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AppConfig()
    defaults = asdict(AppConfig())
    defaults.update({k: v for k, v in raw.items() if k in defaults})
    return AppConfig(**defaults)


def save_config(config: AppConfig) -> None:
    config_path().write_text(
        json.dumps(asdict(config), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
