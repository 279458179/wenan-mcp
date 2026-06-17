from __future__ import annotations

from typing import Any

import requests

from .config import AppConfig
from .image_analysis import image_to_data_url


class LLMError(RuntimeError):
    pass


def chat_completion(config: AppConfig, messages: list[dict[str, Any]], temperature: float = 0.75) -> str:
    if not config.llm_api_key.strip():
        raise LLMError("未配置大模型 API Key")
    base = config.llm_base_url.rstrip("/")
    url = f"{base}/chat/completions"
    headers = {
        "Authorization": f"Bearer {config.llm_api_key.strip()}",
        "Content-Type": "application/json",
    }
    body = {
        "model": config.llm_model.strip(),
        "messages": messages,
        "temperature": temperature,
    }
    try:
        response = requests.post(url, json=body, headers=headers, timeout=config.llm_timeout)
        response.raise_for_status()
        payload = response.json()
        return payload["choices"][0]["message"]["content"].strip()
    except Exception as exc:  # noqa: BLE001 - visible diagnostics help users fix their provider config.
        raise LLMError(f"大模型调用失败：{exc}") from exc


def vision_description(config: AppConfig, image_path: str) -> str:
    prompt = (
        "请用中文识别图片内容，输出适合小红书/抖音文案创作的关键信息。"
        "包含：画面主体、场景、氛围、可卖点、适合的话题方向。控制在120字内。"
    )
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": image_to_data_url(image_path)}},
            ],
        }
    ]
    return chat_completion(config, messages, temperature=0.3)
