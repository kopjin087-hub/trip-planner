"""Web 抓取服务 — 获取网页详细内容

用于抓取景区详情页、攻略文章、实时信息等。
主路径: httpx 直接抓取（快）→ MCP Fetch（备用）
"""

import re
import httpx
from loguru import logger
from ..config import get_settings

# ---- Fetch MCP ----

_fetch_mcp_tool = None


def get_fetch_mcp_tool():
    """获取 Fetch MCP 工具实例（单例模式）"""
    global _fetch_mcp_tool

    if _fetch_mcp_tool is not None:
        return _fetch_mcp_tool

    try:
        from hello_agents.tools import MCPTool
        _fetch_mcp_tool = MCPTool(
            name="fetch",
            description="网页内容抓取工具",
            server_command=["uvx", "mcp-server-fetch"],
            auto_expand=True,
        )
        logger.info(f"Fetch MCP 初始化成功 (工具数: {len(_fetch_mcp_tool._available_tools)})")
        return _fetch_mcp_tool
    except Exception as e:
        logger.warning(f"Fetch MCP 初始化失败: {e}，将使用 httpx 直接抓取")
        return None


# ---- httpx 直接抓取 ----

def _fetch_httpx(url: str, max_length: int = 5000) -> str:
    """使用 httpx 直接抓取网页内容"""
    try:
        with httpx.Client(timeout=15, follow_redirects=True) as client:
            resp = client.get(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                },
            )
            resp.raise_for_status()

            # 提取文本内容（简单去标签）
            content = resp.text
            # 移除 script 和 style 标签
            content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)
            content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL | re.IGNORECASE)
            # 移除 HTML 标签
            content = re.sub(r'<[^>]+>', ' ', content)
            # 合并空白
            content = re.sub(r'\s+', ' ', content).strip()
            # 截断
            if len(content) > max_length:
                content = content[:max_length] + "..."

            logger.debug(f"   httpx 抓取成功: {len(content)} 字符")
            return content

    except Exception as e:
        logger.warning(f"httpx 抓取失败 ({url}): {e}")
        return ""


def fetch_url(url: str, max_length: int = 5000) -> str:
    """抓取网页内容（自动选择 MCP Fetch → httpx 降级）

    Args:
        url: 网页 URL
        max_length: 最大返回字符数

    Returns:
        提取的文本内容
    """
    logger.info(f"🌐 抓取: {url[:80]}...")

    # 策略1: MCP Fetch
    fetch_mcp = get_fetch_mcp_tool()
    if fetch_mcp is not None:
        try:
            result = fetch_mcp.run({
                "action": "call_tool",
                "tool_name": "fetch",
                "arguments": {"url": url, "max_length": max_length},
            })
            logger.debug("   (使用 MCP Fetch)")
            return str(result)
        except Exception as e:
            logger.warning(f"MCP Fetch 失败: {e}，降级到 httpx")

    # 策略2: httpx 直接抓取
    content = _fetch_httpx(url, max_length)
    if content:
        logger.debug("   (使用 httpx 直接抓取)")
        return content

    return f"无法抓取 {url}"