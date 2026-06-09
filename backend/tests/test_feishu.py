"""Tests for Feishu channel integration (mock mode)."""

import json
import pytest

from app.services.channels.feishu import FeishuChannel


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def feishu():
    return FeishuChannel(app_id="test_id", app_secret="test_secret", mock=True)


# ---------------------------------------------------------------------------
# Token
# ---------------------------------------------------------------------------

class TestFeishuToken:
    def test_get_tenant_access_token_returns_string(self, feishu):
        token = feishu.get_tenant_access_token()
        assert isinstance(token, str)
        assert token == "mock_feishu_token"

    def test_get_tenant_access_token_stores_token(self, feishu):
        feishu.get_tenant_access_token()
        assert feishu._token == "mock_feishu_token"

    def test_default_mock_mode(self):
        ch = FeishuChannel()
        # Default from settings is mock=True
        assert ch.mock is True


# ---------------------------------------------------------------------------
# Send message
# ---------------------------------------------------------------------------

class TestFeishuSend:
    def test_send_message_returns_success(self, feishu):
        result = feishu.send_message("user_001", "text", {"text": "hello"})
        assert result["code"] == 0
        assert "mock" in result["msg"]

    def test_send_message_includes_receive_id(self, feishu):
        result = feishu.send_message("user_abc", "text", "hi")
        assert result["data"]["receive_id"] == "user_abc"

    def test_send_text_message(self, feishu):
        result = feishu.send_text_message("user_001", "Hello World")
        assert result["code"] == 0
        assert result["data"]["msg_type"] == "text"

    def test_send_rich_text_message(self, feishu):
        result = feishu.send_rich_text_message("user_001", "Title", "Body content")
        assert result["code"] == 0
        assert result["data"]["msg_type"] == "post"


# ---------------------------------------------------------------------------
# Chat & contacts
# ---------------------------------------------------------------------------

class TestFeishuChats:
    def test_get_chat_list_returns_list(self, feishu):
        chats = feishu.get_chat_list()
        assert isinstance(chats, list)
        assert len(chats) >= 1

    def test_get_chat_list_has_chat_id(self, feishu):
        chats = feishu.get_chat_list()
        assert "chat_id" in chats[0]

    def test_search_contacts_returns_list(self, feishu):
        contacts = feishu.search_contacts("张三")
        assert isinstance(contacts, list)
        assert len(contacts) >= 1

    def test_search_contacts_has_open_id(self, feishu):
        contacts = feishu.search_contacts("张")
        assert "open_id" in contacts[0]


# ---------------------------------------------------------------------------
# Init / credentials
# ---------------------------------------------------------------------------

class TestFeishuInit:
    def test_custom_credentials(self):
        ch = FeishuChannel(app_id="my_id", app_secret="my_secret", mock=True)
        assert ch.app_id == "my_id"
        assert ch.app_secret == "my_secret"

    def test_explicit_real_mode(self):
        ch = FeishuChannel(mock=False)
        assert ch.mock is False
