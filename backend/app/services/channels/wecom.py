"""WeCom (企业微信) channel integration service.

Supports mock mode (default) for development and real API calls for production.
"""

import json
import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class WeComChannel:
    """WeCom (WeChat Work) messaging channel.

    When *mock* is True (default via settings.WECOM_MOCK), all methods return
    canned responses without touching the network.
    """

    def __init__(
        self,
        corp_id: str | None = None,
        corp_secret: str | None = None,
        agent_id: str | None = None,
        mock: bool | None = None,
    ):
        self.corp_id = corp_id or settings.WECOM_CORP_ID
        self.corp_secret = corp_secret or settings.WECOM_CORP_SECRET
        self.agent_id = agent_id or settings.WECOM_AGENT_ID
        self.mock = mock if mock is not None else settings.WECOM_MOCK
        self._token: str = ""

    # ------------------------------------------------------------------
    # Token management
    # ------------------------------------------------------------------

    def get_access_token(self) -> str:
        """Obtain an access_token from WeCom API.

        In mock mode returns a fixed placeholder token.
        """
        if self.mock:
            logger.debug("WeCom mock mode – returning fake token")
            self._token = "mock_wecom_token"
            return self._token

        url = "https://qyapi.weixin.qq.com/cgi-bin/gettoken"
        params = {"corpid": self.corp_id, "corpsecret": self.corp_secret}
        resp = httpx.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        self._token = data.get("access_token", "")
        return self._token

    # ------------------------------------------------------------------
    # Message sending
    # ------------------------------------------------------------------

    def send_message(self, touser: str, msgtype: str, content: dict) -> dict:
        """Send a message via WeCom application message API.

        Parameters
        ----------
        touser : str
            User ID(s).  Use ``"@all"`` to broadcast.
        msgtype : str
            ``text``, ``markdown``, ``textcard``, etc.
        content : dict
            Message body keyed by msgtype.
        """
        if self.mock:
            logger.debug("WeCom mock send_message to %s", touser)
            return {
                "errcode": 0,
                "errmsg": "ok (mock)",
                "data": {
                    "touser": touser,
                    "msgtype": msgtype,
                    "content": content,
                },
            }

        if not self._token:
            self.get_access_token()

        url = "https://qyapi.weixin.qq.com/cgi-bin/message/send"
        params = {"access_token": self._token}
        payload = {
            "touser": touser,
            "msgtype": msgtype,
            "agentid": int(self.agent_id) if self.agent_id else 0,
            **content,
        }
        resp = httpx.post(url, params=params, json=payload, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def send_text_message(self, touser: str, text: str) -> dict:
        """Send a plain-text message."""
        return self.send_message(touser, "text", {"text": {"content": text}})

    def send_markdown_message(self, touser: str, content: str) -> dict:
        """Send a markdown-formatted message."""
        return self.send_message(touser, "markdown", {"markdown": {"content": content}})

    def send_card_message(self, touser: str, title: str, description: str, url: str) -> dict:
        """Send a text-card message (mini card with link)."""
        return self.send_message(
            touser,
            "textcard",
            {"textcard": {"title": title, "description": description, "url": url}},
        )

    # ------------------------------------------------------------------
    # Contacts
    # ------------------------------------------------------------------

    def get_external_contacts(self) -> list[dict[str, Any]]:
        """Return list of external contacts."""
        if self.mock:
            return [
                {"external_userid": "mock_ext_001", "name": "王五", "corp_name": "Example Corp"},
                {"external_userid": "mock_ext_002", "name": "赵六", "corp_name": "Acme Ltd"},
            ]

        if not self._token:
            self.get_access_token()

        url = "https://qyapi.weixin.qq.com/cgi-bin/externalcontact/list"
        params = {"access_token": self._token}
        resp = httpx.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return data.get("external_contact_list", [])
