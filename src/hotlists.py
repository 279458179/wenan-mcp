from __future__ import annotations

from dataclasses import asdict, dataclass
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

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class HotListError(RuntimeError):
    pass


def fetch_hotlist(platform: str, config: AppConfig, limit: int = 30) -> list[HotItem]:
    platform = platform.lower()
    if platform == "douyin":
        return _fetch_or_fallback("抖音", config.douyin_hot_url, {}, limit, _fallback_douyin())
    if platform in {"xhs", "xiaohongshu"}:
        if config.tikhub_api_key:
            return _fetch_or_fallback(
                "小红书",
                "https://api.tikhub.io/api/v1/xiaohongshu/web_v2/fetch_hot_list",
                {"Authorization": f"Bearer {config.tikhub_api_key}"},
                limit,
                _fallback_xhs(),
            )
        if not config.xhs_hot_url.strip() or "api-hot.imsyy.top" in config.xhs_hot_url:
            return _fallback_items("小红书", _fallback_xhs(), limit)
        return _fetch_or_fallback("小红书", config.xhs_hot_url, {}, limit, _fallback_xhs())
    raise HotListError(f"不支持的平台：{platform}")


def _fetch_or_fallback(
    source: str,
    url: str,
    headers: dict[str, str],
    limit: int,
    fallback: list[str],
) -> list[HotItem]:
    try:
        return _fetch_json_hotlist(source, url, headers, limit)
    except HotListError:
        return _fallback_items(source, fallback, limit)


def _fallback_items(source: str, fallback: list[str], limit: int) -> list[HotItem]:
    return [
        HotItem(rank=index, title=title, heat="无需接口", source=f"{source}内置选题")
        for index, title in enumerate(fallback[:limit], start=1)
    ]


def _fetch_json_hotlist(source: str, url: str, headers: dict[str, str], limit: int) -> list[HotItem]:
    if not url.strip():
        raise HotListError(f"{source}热点接口未配置")
    try:
        response = requests.get(url.strip(), headers=headers, timeout=15)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:  # noqa: BLE001 - show the concrete network/parser reason to callers.
        raise HotListError(f"{source}热点获取失败：{exc}") from exc

    records = _find_records(payload)
    items: list[HotItem] = []
    for record in records:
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


def _fallback_xhs() -> list[str]:
    return [
        "普通人的真实使用体验",
        "低成本提升生活质感",
        "通勤/居家/旅行场景好物",
        "新手也能照着做的教程",
        "踩坑后才知道的细节",
        "适合拍成封面的氛围感画面",
        "本周值得记录的小变化",
        "给同类人群的实用建议",
        "不夸张但有用的分享",
        "从一张图延伸出的故事感",
    ]


def _fallback_douyin() -> list[str]:
    return [
        "今天适合拍一个反差开头",
        "三秒内讲清楚画面重点",
        "把普通场景拍出记忆点",
        "跟热点做轻关联，不硬蹭",
        "真实测评比夸张口播更可信",
        "用前后对比做短视频结构",
        "一个镜头讲清一个细节",
        "评论区可互动的问题",
        "适合做合集的主题",
        "把图片内容改成15秒脚本",
    ]
