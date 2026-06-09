"""Tests for WeCom channel integration (mock mode)."""

import pytest

from app.services.channels.wecom import WeComChannel


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def wecom():
    return WeComChannel(corp_id="corp123", corp_secret="secret456", agent_id="789", mock=True)


# ---------------------------------------------------------------------------
# Token
# ---------------------------------------------------------------------------

class TestWeComToken:
    def test_get_access_token_returns_string(self, wecom):
        token = wecom.get_access_token()
        assert isinstance(token, str)
        assert token == "mock_wecom_token"

    def test_get_access_token_stores_token(self, wecom):
        wecom.get_access_token()
        assert wecom._token == "mock_wecom_token"

    def test_default_mock_mode(self):
        ch = WeComChannel()
        assert ch.mock is True


# ---------------------------------------------------------------------------
# Send messages
# ---------------------------------------------------------------------------

class TestWeComSend:
    def test_send_message_returns_success(self, wecom):
        result = wecom.send_message("user1", "text", {"text": {"content": "hi"}})
        assert result["errcode"] == 0
        assert "mock" in result["errmsg"]

    def test_send_message_includes_touser(self, wecom):
        result = wecom.send_message("user_xyz", "text", {"text": {"content": "hi"}})
        assert result["data"]["touser"] == "user_xyz"

    def test_send_text_message(self, wecom):
        result = wecom.send_text_message("user1", "Hello!")
        assert result["errcode"] == 0

    def test_send_markdown_message(self, wecom):
        result = wecom.send_markdown_message("user1", "# Heading\nBody")
        assert result["errcode"] == 0
        assert result["data"]["msgtype"] == "markdown"

    def test_send_card_message(self, wecom):
        result = wecom.send_card_message("user1", "Title", "Desc", "https://example.com")
        assert result["errcode"] == 0
        assert result["data"]["msgtype"] == "textcard"


# ---------------------------------------------------------------------------
# Contacts
# ---------------------------------------------------------------------------

class TestWeComContacts:
    def test_get_external_contacts_returns_list(self, wecom):
        contacts = wecom.get_external_contacts()
        assert isinstance(contacts, list)
        assert len(contacts) >= 1

    def test_get_external_contacts_has_userid(self, wecom):
        contacts = wecom.get_external_contacts()
        assert "external_userid" in contacts[0]


# ---------------------------------------------------------------------------
# Init / credentials
# ---------------------------------------------------------------------------

class TestWeComInit:
    def test_custom_credentials(self):
        ch = WeComChannel(corp_id="c1", corp_secret="s1", agent_id="a1", mock=True)
        assert ch.corp_id == "c1"
        assert ch.corp_secret == "s1"
        assert ch.agent_id == "a1"

    def test_explicit_real_mode(self):
        ch = WeComChannel(mock=False)
        assert ch.mock is False
