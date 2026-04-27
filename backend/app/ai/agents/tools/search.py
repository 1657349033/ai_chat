import os
import re
from random import randint

import httpx
from langchain_core.tools import tool

BAIDU_API_KEY = os.getenv("BAIDU_API_KEY", "bce-v3/ALTAK-AMDrEr7sMz7CyZIQSPeai/093ef0dda8533e351c0d88e123e598ffc248fbde")
# 百度AI搜索 V2，OpenAI 兼容格式，无需 app_id
BAIDU_SEARCH_URL = "https://qianfan.baidubce.com/v2/ai_search/chat/completions"
@tool
async def search(
    query: str,
    top_k: int = 0,
    enable_deep_search: bool = False,
)->str:
    """调用百度AI搜索，返回原始网页搜索结果列表（不含AI总结，供上层LLM使用）。"""
    if top_k <= 0:
        top_k = randint(3, 8)
    if not BAIDU_API_KEY:
        raise ValueError("缺少 BAIDU_API_KEY 环境变量")

    headers = {
        "Authorization": f"Bearer {BAIDU_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "messages": [{"role": "user", "content": query}],
        "stream": False,
        "enable_deep_search": enable_deep_search,
        "resource_type_filter": [{"type": "web", "top_k": top_k}],
    }

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(BAIDU_SEARCH_URL, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    # 实际返回字段是 references，内容用 snippet 更完整
    references = []
    for r in data.get("references", []):
        references.append({
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "content": r.get("snippet") or r.get("content", ""),
        })
    return references

async def fetch_url_content(url: str, max_chars: int = 2000) -> str:
    """抓取网页内容并简单清理 HTML 标签"""
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            text = re.sub(r'<[^>]+>', ' ', resp.text)
            text = re.sub(r'\s+', ' ', text).strip()
            return text[:max_chars]
    except Exception:
        return ""