# -*- coding: utf-8 -*-
"""将 LLM 回复整理为纯文本：去掉 Markdown 等装饰符号，保留清晰换行。"""

from __future__ import annotations

import re


def format_plain_reply(text: str) -> str:
    if not text or not isinstance(text, str):
        return text or ""

    s = text.strip()
    # 粗体 / 斜体
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"\*([^*\n]+)\*", r"\1", s)
    s = re.sub(r"__([^_]+)__", r"\1", s)
    s = re.sub(r"_([^_\n]+)_", r"\1", s)
    # 标题
    s = re.sub(r"^#{1,6}\s*", "", s, flags=re.MULTILINE)
    # 行内代码与代码块
    s = re.sub(r"```[\s\S]*?```", "", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    # 链接 [文字](url)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    # 列表符号统一
    s = re.sub(r"^[\-\*]\s+", "· ", s, flags=re.MULTILINE)
    # 多余空白行
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()
