"""Web 搜索服务 — Brave Search MCP（主）+ DuckDuckGo（免费降级）

用于搜索景点实时信息、攻略、开放时间、用户评价等。
"""

import json
from loguru import logger
from ..config import get_settings

# ---- Brave Search MCP ----

_brave_mcp_tool = None


def get_brave_mcp_tool():
    """获取 Brave Search MCP 工具实例（单例模式）"""
    global _brave_mcp_tool

    if _brave_mcp_tool is not None:
        return _brave_mcp_tool

    settings = get_settings()
    if not settings.brave_api_key:
        logger.info("Brave API Key 未配置，搜索功能将使用免费降级方案")
        return None

    try:
        from hello_agents.tools import MCPTool
        _brave_mcp_tool = MCPTool(
            name="brave-search",
            description="Brave 搜索引擎，支持网页搜索和本地商家搜索",
            server_command=["npx", "-y", "@anthropic-ai/mcp-server-brave-search"],
            env={"BRAVE_API_KEY": settings.brave_api_key},
            auto_expand=True,
        )
        logger.info(f"Brave Search MCP 初始化成功 (工具数: {len(_brave_mcp_tool._available_tools)})")
        return _brave_mcp_tool
    except Exception as e:
        logger.warning(f"Brave Search MCP 初始化失败: {e}，将使用免费降级")
        return None


# ---- 免费降级方案：DuckDuckGo ----

def _search_duckduckgo(query: str, max_results: int = 5) -> list[dict]:
    """DuckDuckGo 搜索（免费，无需 API Key）"""
    try:
        from ddgs import DDGS
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
            return [
                {"title": r["title"], "url": r["href"], "description": r["body"]}
                for r in results
            ]
    except ImportError:
        try:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
                return [
                    {"title": r["title"], "url": r["href"], "description": r["body"]}
                    for r in results
                ]
        except ImportError:
            logger.warning("ddgs/duckduckgo_search 未安装，使用 httpx 直接搜索")
            return _search_fallback_httpx(query, max_results)
    except Exception as e:
        logger.warning(f"DuckDuckGo 搜索失败: {e}")
        return []


def _search_fallback_httpx(query: str, max_results: int = 5) -> list[dict]:
    """HTTP 降级搜索（最基础的搜索引擎查询）"""
    try:
        import httpx
        import urllib.parse
        url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
        with httpx.Client(timeout=10) as client:
            resp = client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            # 简单提取链接和描述
            results = []
            import re
            links = re.findall(r'<a[^>]*class="result__a"[^>]*href="([^"]*)"[^>]*>([^<]*)</a>', resp.text)
            snippets = re.findall(r'<a[^>]*class="result__snippet"[^>]*>([^<]*)</a>', resp.text)
            for i, (url, title) in enumerate(links[:max_results]):
                results.append({
                    "title": title.strip(),
                    "url": url,
                    "description": snippets[i].strip() if i < len(snippets) else "",
                })
            return results
    except Exception as e:
        logger.error(f"HTTP 搜索降级也失败: {e}")
        return []


def web_search(query: str, max_results: int = 5) -> str:
    """搜索网页（自动选择 Brave MCP → DuckDuckGo → HTTP 降级）

    Args:
        query: 搜索关键词（中文/英文均可）
        max_results: 最大返回结果数

    Returns:
        JSON 格式的搜索结果字符串
    """
    logger.info(f"🔍 搜索: {query}")

    # 策略1: Brave Search MCP
    brave = get_brave_mcp_tool()
    if brave is not None:
        try:
            result = brave.run({
                "action": "call_tool",
                "tool_name": "brave_web_search",
                "arguments": {"query": query, "count": max_results},
            })
            logger.debug("   (使用 Brave Search MCP)")
            return str(result)
        except Exception as e:
            logger.warning(f"Brave Search 调用失败: {e}，降级到 DuckDuckGo")

    # 策略2: DuckDuckGo 免费搜索
    results = _search_duckduckgo(query, max_results)
    if results:
        output = json.dumps({"query": query, "results": results}, ensure_ascii=False)
        logger.debug(f"   (使用 DuckDuckGo 免费搜索，{len(results)} 条结果)")
        return output

    return json.dumps({"query": query, "results": [], "error": "所有搜索方式均失败"}, ensure_ascii=False)
