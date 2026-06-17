from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests

from .config import AppConfig


@dataclass
class HotItem:
    rank: int
    title: str
    heat: str = ""
    url: str = ""
    source: str = ""


class HotListError(RuntimeError):
    pass


def fetch_hotlist(platform: str, config: AppConfig, limit: int = 30) -> list[HotItem]:
    platform = platform.lower()
    if platform == "douyin":
        return _fetch_json_hotlist("抖音", config.douyin_hot_url, {}, limit)
    if platform in {"xhs", "xiaohongshu"}:
        if config.tikhub_api_key:
            return _fetch_json_hotlist(
                "小红书",
                "https://api.tikhub.io/api/v1/xiaohongshu/web_v2/fetch_hot_list",
                {"Authorization": f"Bearer {config.tikhub_api_key}"},
                limit,
            )
        return _fetch_json_hotlist("小红书", config.xhs_hot_url, {}, limit)
    raise HotListError(f"不支持的平台：{platform}")


def _fetch_json_hotlist(source: str, url: str, headers: dict[str, str], limit: int) -> list[HotItem]:
    if not url.strip():
        raise HotListError(f"{source}热点接口未配置")
    try:
        response = requests.get(url.strip(), headers=headers, timeout=15)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:  # noqa: BLE001 - show the concrete network/parser reason in UI.
        raise HotListError(f"{source}热点获取失败：{exc}") from exc

    records = _find_records(payload)
    items: list[HotItem] = []
    for index, record in enumerate(records, start=1):
        title = _pick_text(record, ("title", "word", "sentence", "name", "keyword", "desc", "hot_word"))
        if not title:
            continue
        heat = _pick_text(record, ("hot", "heat", "hot_value", "score", "views", "view_count"))
        link = _pick_text(record, ("url", "link", "share_url", "uri"))
        rank = _pick_int(record, ("rank", "position", "index")) or len(items) + 1
        items.append(HotItem(rank=rank, title=title, heat=heat, url=link, source=source))
        if len(items) >= limit:
            break
    if not items:
        raise HotListError(f"{source}热点接口返回了数据，但没有识别到榜单字段")
    return items


def _find_records(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if not isinstance(payload, dict):
        return []
    candidates: list[Any] = [
        payload.get("data"),
        payload.get("result"),
        payload.get("items"),
        payload.get("list"),
    ]
    for candidate in candidates:
        records = _find_records(candidate)
        if records:
            return records
    for value in payload.values():
        records = _find_records(value)
        if records:
            return records
    return []


def _pick_text(record: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = record.get(key)
        if isinstance(value, (str, int, float)) and str(value).strip():
            return str(value).strip()
    return ""


def _pick_int(record: dict[str, Any], keys: tuple[str, ...]) -> int | None:
    for key in keys:
        value = record.get(key)
        try:
            return int(value)
        except (TypeError, ValueError):
            continue
    return None
