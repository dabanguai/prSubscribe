import httpx
from typing import Optional


class FeishuClient:
    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self.base_url = "https://open.feishu.cn/open-apis"
        self._token: Optional[str] = None
        self._token_expires_at: float = 0

    async def get_access_token(self) -> str:
        """获取访问令牌"""
        import time
        
        if self._token and time.time() < self._token_expires_at:
            return self._token

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.base_url}/auth/v3/tenant_access_token/internal",
                json={
                    "app_id": self.app_id,
                    "app_secret": self.app_secret
                },
                timeout=30.0
            )
            data = resp.json()

            if data.get("code") != 0:
                raise Exception(f"Failed to get access token: {data.get('msg')}")

            self._token = data.get("tenant_access_token")
            expire = data.get("expire", 7200)
            self._token_expires_at = time.time() + expire - 300

            return self._token

    async def send_message(self, chat_id: str, content: str):
        """发送消息"""
        token = await self.get_access_token()

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.base_url}/im/v1/messages",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json"
                },
                json={
                    "receive_id": chat_id,
                    "receive_id_type": "chat_id",
                    "content": content,
                    "msg_type": "text"
                },
                timeout=30.0
            )
            data = resp.json()

            if data.get("code") != 0:
                raise Exception(f"Failed to send message: {data.get('msg')}")

            return data
