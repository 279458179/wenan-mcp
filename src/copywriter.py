from __future__ import annotations

import re

from .config import AppConfig
from .hotlists import HotItem
from .image_analysis import ImageInsight
from .llm_client import LLMError, chat_completion


def generate_copy(
    config: AppConfig,
    platform: str,
    image_insight: ImageInsight,
    vision_text: str,
    hot_items: list[HotItem],
    user_brief: str,
) -> str:
    hot_text = "\n".join(f"{item.rank}. {item.title} {item.heat}".strip() for item in hot_items[:8])
    platform_name = "小红书" if platform.lower() in {"xhs", "xiaohongshu"} else "抖音"
    prompt = f"""
你是一个中文自媒体成稿编辑。请直接写一条可以复制粘贴发布到{platform_name}的成品文案。

图片基础识别：{image_insight.description}
AI视觉识别：{vision_text or "无"}
用户补充：{user_brief or "无"}
可结合的热点/选题：
{hot_text or "暂无热点"}

写作任务：
从图片内容和热点/选题中选一个最匹配的角度，把热点自然融入正文，不要写成热点分析，不要解释你的选择。

输出格式必须只有三段：
标题：一句最终标题，不要给备选。
正文：一段已经写好的正文，适合直接发布，160到260字，口语化，有画面细节，有真实感受。
话题：8到12个话题标签。

严格要求：
不要 Markdown。
不要 ###、---、序号、项目符号、表格、引用符号。
不要输出“以下是”“备选标题”“发布建议”“热点分析”“可参考”等不确定内容。
不要编造图片里不存在的具体品牌、地点、人物身份。
不要夸张承诺。
""".strip()
    try:
        result = chat_completion(config, [{"role": "user", "content": prompt}], temperature=0.75)
        return _clean_plain_copy(result)
    except LLMError:
        return _fallback_copy(platform_name, image_insight, hot_items, user_brief)


def _clean_plain_copy(text: str) -> str:
    lines: list[str] = []
    for raw_line in text.replace("\r\n", "\n").split("\n"):
        line = raw_line.strip()
        if not line:
            lines.append("")
            continue
        line = re.sub(r"^#{1,6}\s*", "", line)
        line = re.sub(r"^[-*_]{3,}$", "", line)
        line = re.sub(r"^```.*$", "", line)
        line = re.sub(r"^[>*]\s*", "", line)
        line = re.sub(r"^\d+[.)、]\s*", "", line)
        line = re.sub(r"^[-+]\s+", "", line)
        if line:
            lines.append(line)
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned


def _fallback_copy(platform_name: str, insight: ImageInsight, hot_items: list[HotItem], user_brief: str) -> str:
    hot = hot_items[0].title if hot_items else "普通人的真实使用体验"
    brief = user_brief.strip() or "这张图"
    body = (
        f"今天想分享{brief}。画面本身是{insight.description}，第一眼最容易被整体氛围吸引。"
        f"我会把它和最近大家更愿意看的“{hot}”这个方向结合起来写，不硬凑热点，重点还是放在真实感受上。"
        "这种内容适合用一个很具体的小细节开头，再讲自己为什么被它打动，读起来会更像日常分享，"
        f"也更适合直接发到{platform_name}。"
    )
    return "\n\n".join(
        [
            f"标题：{brief}，这张图真的很适合发出来",
            f"正文：{body}",
            "话题：#日常分享 #真实体验 #生活灵感 #图片文案 #小红书文案 #抖音文案 #氛围感 #内容创作 #今日分享",
        ]
    )
