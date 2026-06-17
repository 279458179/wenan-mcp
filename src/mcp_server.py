from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path
from typing import Any

from .config import load_config
from .copywriter import generate_copy
from .hotlists import HotItem, fetch_hotlist
from .image_analysis import inspect_image
from .llm_client import LLMError, vision_description


SERVER_NAME = "media-copy-assistant"
SERVER_VERSION = "0.2.0"


def fetch_hot_topics(platform: str = "xiaohongshu", limit: int = 10) -> list[dict[str, Any]]:
    config = load_config()
    return [item.to_dict() for item in fetch_hotlist(platform, config, limit=_clean_limit(limit))]


def analyze_image(image_path: str) -> dict[str, Any]:
    _ensure_image_path(image_path)
    return inspect_image(image_path).to_dict()


def generate_ready_copy(
    image_path: str,
    platform: str = "xiaohongshu",
    user_brief: str = "",
    hot_topic: str = "",
    limit: int = 8,
    use_vision_model: bool = True,
    use_llm_model: bool = True,
) -> dict[str, Any]:
    _ensure_image_path(image_path)
    config = load_config()
    insight = inspect_image(image_path)

    vision_text = insight.description
    if use_vision_model and config.llm_api_key.strip():
        try:
            vision_text = vision_description(config, image_path)
        except LLMError as exc:
            vision_text = f"视觉模型未启用：{exc}"

    if hot_topic.strip():
        hot_items = [HotItem(rank=1, title=hot_topic.strip(), heat="用户指定", source="MCP输入")]
    else:
        hot_items = fetch_hotlist(platform, config, limit=_clean_limit(limit))

    if not use_llm_model:
        config.llm_api_key = ""

    copy_text = generate_copy(config, platform, insight, vision_text, hot_items, user_brief)
    return {
        "copy_text": copy_text,
        "platform": platform,
        "image_insight": insight.to_dict(),
        "vision_text": vision_text,
        "hot_topics": [item.to_dict() for item in hot_items],
    }


TOOLS: dict[str, dict[str, Any]] = {
    "fetch_hot_topics": {
        "handler": fetch_hot_topics,
        "description": "获取指定平台热点/选题列表。platform 支持 xiaohongshu/xhs/douyin。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "platform": {"type": "string", "default": "xiaohongshu"},
                "limit": {"type": "integer", "default": 10, "minimum": 1, "maximum": 30},
            },
        },
    },
    "analyze_image": {
        "handler": analyze_image,
        "description": "分析本地图片的尺寸、画幅、明暗和主色调。image_path 建议传绝对路径。",
        "inputSchema": {
            "type": "object",
            "properties": {"image_path": {"type": "string"}},
            "required": ["image_path"],
        },
    },
    "generate_ready_copy": {
        "handler": generate_ready_copy,
        "description": "结合图片识别和热点/选题，生成一条可直接复制发布的成品文案。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "image_path": {"type": "string"},
                "platform": {"type": "string", "default": "xiaohongshu"},
                "user_brief": {"type": "string", "default": ""},
                "hot_topic": {"type": "string", "default": ""},
                "limit": {"type": "integer", "default": 8, "minimum": 1, "maximum": 30},
                "use_vision_model": {"type": "boolean", "default": True},
                "use_llm_model": {"type": "boolean", "default": True},
            },
            "required": ["image_path"],
        },
    },
}


def main() -> None:
    for raw_line in sys.stdin.buffer:
        if not raw_line.strip():
            continue
        try:
            message = json.loads(raw_line.decode("utf-8"))
            response = _handle_message(message)
        except Exception as exc:  # noqa: BLE001 - stdio servers must not crash on malformed requests.
            response = _error_response(None, -32603, f"Internal error: {exc}")
            traceback.print_exc(file=sys.stderr)
        if response is not None:
            payload = json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
            sys.stdout.buffer.write(payload)
            sys.stdout.buffer.flush()


def _handle_message(message: dict[str, Any]) -> dict[str, Any] | None:
    request_id = message.get("id")
    method = message.get("method")
    params = message.get("params") or {}

    if request_id is None:
        return None

    try:
        if method == "initialize":
            protocol_version = params.get("protocolVersion") or "2024-11-05"
            return _result_response(
                request_id,
                {
                    "protocolVersion": protocol_version,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                },
            )
        if method == "ping":
            return _result_response(request_id, {})
        if method == "tools/list":
            tools = [
                {
                    "name": name,
                    "description": spec["description"],
                    "inputSchema": spec["inputSchema"],
                }
                for name, spec in TOOLS.items()
            ]
            return _result_response(request_id, {"tools": tools})
        if method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments") or {}
            return _result_response(request_id, _call_tool(tool_name, arguments))
        return _error_response(request_id, -32601, f"Method not found: {method}")
    except Exception as exc:  # noqa: BLE001
        return _error_response(request_id, -32603, str(exc))


def _call_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if tool_name not in TOOLS:
        raise ValueError(f"Unknown tool: {tool_name}")
    result = TOOLS[tool_name]["handler"](**arguments)
    if tool_name == "generate_ready_copy" and isinstance(result, dict):
        text = result.get("copy_text", json.dumps(result, ensure_ascii=False))
    else:
        text = json.dumps(result, ensure_ascii=False, indent=2)
    return {
        "content": [{"type": "text", "text": text}],
        "structuredContent": result,
    }


def _result_response(request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def _error_response(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def _clean_limit(limit: int) -> int:
    try:
        value = int(limit)
    except (TypeError, ValueError):
        return 10
    return max(1, min(value, 30))


def _ensure_image_path(image_path: str) -> None:
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"图片不存在：{image_path}")
    if not path.is_file():
        raise ValueError(f"不是图片文件：{image_path}")
