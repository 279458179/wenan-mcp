from __future__ import annotations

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
    hot_text = "\n".join(f"{item.rank}. {item.title} {item.heat}".strip() for item in hot_items[:10])
    platform_name = "小红书" if platform.lower() in {"xhs", "xiaohongshu"} else "抖音"
    prompt = f"""
你是一个中文自媒体文案编辑，目标平台：{platform_name}。

图片基础识别：{image_insight.description}
AI视觉识别：{vision_text or "无"}
用户补充：{user_brief or "无"}
可借势热点：
{hot_text or "暂无热点"}

请输出：
1. 5个标题，口语化，不夸大，不标题党。
2. 1篇成稿文案，适合{platform_name}，有真实体验感，避免AI模板腔。
3. 8-12个话题标签。
4. 发布建议：首图/封面建议、评论区引导、需要避开的表达。

要求：中文、自然、有细节；不要承诺虚假效果；不要编造图片里不存在的信息。
""".strip()
    try:
        return chat_completion(config, [{"role": "user", "content": prompt}], temperature=0.8)
    except LLMError:
        return _fallback_copy(platform_name, image_insight, hot_items, user_brief)


def _fallback_copy(platform_name: str, insight: ImageInsight, hot_items: list[HotItem], user_brief: str) -> str:
    hot = hot_items[0].title if hot_items else "今天的生活灵感"
    brief = user_brief.strip() or "这张图的真实记录"
    tags = "#日常分享 #生活灵感 #真实体验 #今天拍了什么 #内容创作"
    return f"""未配置可用大模型，已生成本地模板版草稿。

标题备选：
1. {brief}，没想到还挺适合发{platform_name}
2. 今天这张图的氛围感有点在线
3. 跟着「{hot}」找一个自己的表达角度
4. 这类{insight.aspect}内容，可以这样写
5. 不硬凑热点，也能把重点说清楚

成稿文案：
今天整理图片时看到这张，第一感觉是{insight.description}。
比起硬追热点，我更想把它当成一次真实记录：把画面里最明显的主体、当时的场景、自己的感受讲清楚。

如果要借一下今天的热点，可以从「{hot}」延伸，但重点还是放在自己的体验上。这样读起来不会像广告，也更容易让人愿意停下来看看。

话题标签：
{tags}

发布建议：
首图尽量保留主体，不要压太多字；开头用一句真实感受，不要上来就堆卖点；评论区可以问“你们会怎么给这张图起标题？”。
"""
