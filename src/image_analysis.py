from __future__ import annotations

import base64
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageStat


@dataclass
class ImageInsight:
    path: str
    size: str
    aspect: str
    brightness: str
    dominant_tone: str
    description: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def inspect_image(path: str) -> ImageInsight:
    image_path = Path(path)
    with Image.open(image_path) as image:
        rgb = image.convert("RGB")
        width, height = rgb.size
        stat = ImageStat.Stat(rgb.resize((1, 1)))
        r, g, b = [int(v) for v in stat.mean]
        brightness_value = int((r + g + b) / 3)
        brightness = "明亮" if brightness_value >= 170 else "偏暗" if brightness_value <= 85 else "自然"
        tone = _tone_name(r, g, b)
    aspect = "竖图" if height > width else "横图" if width > height else "方图"
    description = f"{aspect}，尺寸 {width}x{height}，整体{brightness}，主色调偏{tone}"
    return ImageInsight(
        path=str(image_path),
        size=f"{width}x{height}",
        aspect=aspect,
        brightness=brightness,
        dominant_tone=tone,
        description=description,
    )


def image_to_data_url(path: str) -> str:
    image_path = Path(path)
    suffix = image_path.suffix.lower().lstrip(".") or "jpeg"
    mime = "jpeg" if suffix in {"jpg", "jpeg"} else suffix
    encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return f"data:image/{mime};base64,{encoded}"


def _tone_name(r: int, g: int, b: int) -> str:
    if max(r, g, b) - min(r, g, b) < 20:
        return "中性灰白"
    if r >= g and r >= b:
        return "暖红/橙"
    if g >= r and g >= b:
        return "清新绿"
    return "冷蓝"
