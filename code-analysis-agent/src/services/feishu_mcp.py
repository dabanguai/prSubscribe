import httpx
from loguru import logger
from typing import Optional, Dict, Any, List


class FeishuMCPClient:
    def __init__(
        self,
        base_url: str = "https://mcp.feishu.cn/mcp",
        tat: Optional[str] = None
    ):
        self.base_url = base_url
        self.tat = tat
        self.allowed_tools: List[str] = []
        self.client = httpx.AsyncClient(timeout=30.0)

    async def initialize(self, tat: str, allowed_tools: List[str]) -> Dict[str, Any]:
        """初始化 MCP 连接"""
        self.tat = tat
        self.allowed_tools = allowed_tools

        headers = {
            "X-Lark-MCP-TAT": tat,
            "Content-Type": "application/json",
            "X-Lark-MCP-Allowed-Tools": ",".join(allowed_tools)
        }

        body = {
            "method": "initialize"
        }

        try:
            response = await self.client.post(
                self.base_url,
                headers=headers,
                json=body
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"MCP initialize failed: {e}")
            raise

    async def list_tools(self) -> Dict[str, Any]:
        """列出可用工具"""
        if not self.tat:
            raise ValueError("TAT not set, please call initialize first")

        headers = {
            "X-Lark-MCP-TAT": self.tat,
            "Content-Type": "application/json",
            "X-Lark-MCP-Allowed-Tools": ",".join(self.allowed_tools)
        }

        body = {
            "method": "tools/list"
        }

        try:
            response = await self.client.post(
                self.base_url,
                headers=headers,
                json=body
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"MCP list tools failed: {e}")
            raise

    async def call_tool(self, tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具"""
        if not self.tat:
            raise ValueError("TAT not set, please call initialize first")

        if tool_name not in self.allowed_tools:
            raise ValueError(f"Tool {tool_name} not in allowed tools list")

        headers = {
            "X-Lark-MCP-TAT": self.tat,
            "Content-Type": "application/json",
            "X-Lark-MCP-Allowed-Tools": ",".join(self.allowed_tools)
        }

        body = {
            "method": "tools/call",
            "params": {
                "name": tool_name,
                **params
            }
        }

        try:
            response = await self.client.post(
                self.base_url,
                headers=headers,
                json=body
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"MCP call tool {tool_name} failed: {e}")
            raise

    async def close(self):
        """关闭客户端"""
        await self.client.aclose()
