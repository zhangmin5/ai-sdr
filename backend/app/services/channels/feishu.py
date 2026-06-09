"""Feishu (Lark) channel integration service.

Supports mock mode (default) for development and real API calls for production.
"""

import json
import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class FeishuChannel:
    """Feishu/Lark messaging channel.

    When *mock* is True (default via settings.FEISHU_MOCK), all methods return
    canned responses without touching the network.  When mock is False, real
    HTTP requests are made to the Feishu Open API.
    """

    def __init__(
        self,
        app_id: str | None = None,
        app_secret: str | None = None,
        mock: bool | None = None,
    ):
        self.app_id = app_id or settings.FEISHU_APP_ID
        self.app_secret = app_secret or settings.FEISHU_APP_SECRET
        self.mock = mock if mock is not None else settings.FEISHU_MOCK
        self.base_url = settings.FEISHU_BASE_URL
        self._token: str = ""

    # ------------------------------------------------------------------
    # Token management
    # ------------------------------------------------------------------

    def get_tenant_access_token(self) -> str:
        """Obtain a tenant_access_token from the Feishu auth API.

        In mock mode returns a fixed placeholder token.
        """
        if self.mock:
            logger.debug("Feishu mock mode – returning fake token")
            self._token = "mock_feishu_token"
            return self._token

        url = f"{self.base_url}/auth/v3/tenant_access_token/internal/"
        payload = {"app_id": self.app_id, "app_secret": self.app_secret}
        resp = httpx.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        self._token = data.get("tenant_access_token", "")
        return self._token

    # ------------------------------------------------------------------
    # Message sending
    # ------------------------------------------------------------------

    def send_message(self, receive_id: str, msg_type: str, content: dict | str) -> dict:
        """Send a message via Feishu IM API.

        Parameters
        ----------
        receive_id : str
            The user/chat ID to deliver the message to.
        msg_type : str
            One of ``text``, ``rich_text``, etc.
        content : dict | str
            Message body (will be JSON-encoded if a dict).
        """
        if self.mock:
            content_str = json.dumps(content) if isinstance(content, dict) else content
            logger.debug("Feishu mock send_message to %s", receive_id)
            return {
                "code": 0,
                "msg": "success (mock)",
                "data": {
                    "message_id": "mock_msg_001",
                    "receive_id": receive_id,
                    "msg_type": msg_type,
                    "content": content_str,
                },
            }

        if not self._token:
            self.get_tenant_access_token()

        url = f"{self.base_url}/im/v1/messages"
        headers = {"Authorization": f"Bearer {self._token}"}
        content_str = json.dumps(content) if isinstance(content, dict) else content
        params = {"receive_id_type": "open_id"}
        payload = {
            "receive_id": receive_id,
            "msg_type": msg_type,
            "content": content_str,
        }
        resp = httpx.post(url, json=payload, headers=headers, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def send_text_message(self, receive_id: str, text: str) -> dict:
        """Convenience wrapper to send a plain-text message."""
        return self.send_message(receive_id, "text", {"text": text})

    def send_rich_text_message(self, receive_id: str, title: str, content: str) -> dict:
        """Send a rich-text (post) message with a title and content body."""
        rich_content = {
            "zh_cn": {
                "title": title,
                "content": [[{"tag": "text", "text": content}]],
            }
        }
        return self.send_message(receive_id, "post", rich_content)

    # ------------------------------------------------------------------
    # Chat / contact queries
    # ------------------------------------------------------------------

    def get_chat_list(self) -> list[dict[str, Any]]:
        """Return list of group chats the bot belongs to."""
        if self.mock:
            return [
                {"chat_id": "mock_chat_001", "name": "测试群组1", "owner_id": "mock_owner"},
                {"chat_id": "mock_chat_002", "name": "Sales Team", "owner_id": "mock_owner"},
            ]

        if not self._token:
            self.get_tenant_access_token()

        url = f"{self.base_url}/im/v1/chats"
        headers = {"Authorization": f"Bearer {self._token}"}
        resp = httpx.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return data.get("data", {}).get("items", [])

    def search_contacts(self, query: str) -> list[dict[str, Any]]:
        """Search Feishu contacts by query string."""
        if self.mock:
            return [
                {"open_id": "mock_user_001", "name": "张三", "department": "销售部"},
                {"open_id": "mock_user_002", "name": "李四", "department": "市场部"},
            ]

        if not self._token:
            self.get_tenant_access_token()

        url = f"{self.base_url}/search/v1/user"
        headers = {"Authorization": f"Bearer {self._token}"}
        params = {"query": query}
        resp = httpx.get(url, headers=headers, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return data.get("data", {}).get("items", [])
