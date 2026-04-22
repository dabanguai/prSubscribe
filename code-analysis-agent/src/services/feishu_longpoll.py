import asyncio
import json
import time
import hmac
import hashlib
import base64
from typing import Optional, Callable, Awaitable

import httpx
from loguru import logger
import websockets


class FeishuLongPoll:
    FEISHU_WS_URL = "wss://ws.feishu.cn/ws/v2/appId/{app_id}/connect"

    def __init__(
        self,
        app_id: str,
        app_secret: str,
        on_message: Optional[Callable[[dict], Awaitable[None]]] = None
    ):
        self.app_id = app_id
        self.app_secret = app_secret
        self.on_message = on_message
        self._running = False
        self._ws = None
        self._token: Optional[str] = None
        self._token_expires_at: float = 0
        self._task: Optional[asyncio.Task] = None

    async def _get_access_token(self) -> str:
        if self._token and time.time() < self._token_expires_at:
            return self._token

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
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

    def _generate_signature(self, timestamp: str) -> str:
        string_to_sign = f"{timestamp}{self.app_secret}"
        hmac_code = hmac.new(
            self.app_secret.encode("utf-8"),
            string_to_sign.encode("utf-8"),
            digestmod=hashlib.sha256
        ).digest()
        return base64.b64encode(hmac_code).decode()

    async def _connect(self):
        token = await self._get_access_token()
        timestamp = str(int(time.time()))
        signature = self._generate_signature(timestamp)

        ws_url = self.FEISHU_WS_URL.format(app_id=self.app_id)

        headers = {
            "Authorization": f"Bearer {token}",
            "X-Timestamp": timestamp,
            "X-Signature": signature
        }

        logger.info(f"Connecting to Feishu WebSocket: {ws_url}")

        try:
            async with websockets.connect(
                ws_url,
                additional_headers=headers,
                ping_interval=30,
                ping_timeout=10
            ) as ws:
                self._ws = ws
                logger.info("Feishu WebSocket connected successfully")

                async for message in ws:
                    if not self._running:
                        break

                    try:
                        data = json.loads(message)
                        await self._handle_message(data)
                    except json.JSONDecodeError as e:
                        logger.warning(f"Failed to parse message: {e}")
                    except Exception as e:
                        logger.error(f"Error handling message: {e}")

        except Exception as e:
            logger.error(f"WebSocket connection error: {e}")
            if self._running:
                logger.info("Attempting to reconnect in 5 seconds...")
                await asyncio.sleep(5)
                if self._running:
                    await self._connect()

    async def _handle_message(self, data: dict):
        msg_type = data.get("type")

        if msg_type == "pong":
            return

        if msg_type == "event":
            event = data.get("payload", {})
            event_type = event.get("type")

            logger.info(f"Received event: {event_type}")

            if event_type == "im.message.receive_v1":
                message = event.get("message", {})
                content = message.get("content", "{}")

                try:
                    content_data = json.loads(content)
                except json.JSONDecodeError:
                    content_data = {}

                event_data = {
                    "event_type": event_type,
                    "message_id": message.get("message_id"),
                    "chat_id": event.get("chat_id"),
                    "sender": event.get("sender", {}),
                    "content": content_data,
                    "raw_event": event
                }

                if self.on_message:
                    await self.on_message(event_data)

        elif msg_type == "challenge":
            await self._ws.send(json.dumps({
                "type": "challenge_response",
                "challenge": data.get("challenge")
            }))

    async def start(self):
        if self._running:
            return

        logger.info("Starting Feishu long poll connection...")
        self._running = True
        self._task = asyncio.create_task(self._connect())

    async def stop(self):
        logger.info("Stopping Feishu long poll connection...")
        self._running = False

        if self._ws:
            try:
                await self._ws.close()
            except Exception as e:
                logger.warning(f"Error closing WebSocket: {e}")

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

        logger.info("Feishu long poll stopped")

    @property
    def is_running(self) -> bool:
        return self._running
