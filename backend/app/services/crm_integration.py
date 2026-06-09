"""CRM Integration Layer – abstract provider + factory."""

from __future__ import annotations

import abc
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

# ---------------------------------------------------------------------------
# Config helpers
# ---------------------------------------------------------------------------

CRM_PROVIDER: str = os.getenv("CRM_PROVIDER", "mock")
CRM_API_KEY: str = os.getenv("CRM_API_KEY", "")
CRM_API_URL: str = os.getenv("CRM_API_URL", "")


# ---------------------------------------------------------------------------
# Abstract base
# ---------------------------------------------------------------------------

class BaseCRMProvider(abc.ABC):
    """Every CRM provider must implement these methods."""

    @abc.abstractmethod
    def push_lead(self, lead_data: dict) -> dict:
        """Create or update a lead in the CRM. Returns the CRM record."""

    @abc.abstractmethod
    def update_lead_status(self, lead_id: str, status: str) -> dict:
        """Update the status of an existing lead."""

    @abc.abstractmethod
    def get_lead(self, lead_id: str) -> Optional[dict]:
        """Retrieve a lead by its CRM id."""

    @abc.abstractmethod
    def sync_contacts(self, contacts: list[dict]) -> dict:
        """Batch-sync contacts into the CRM. Returns summary dict."""

    def check_connection(self) -> dict:
        """Verify connectivity / credentials."""
        return {"connected": True, "provider": self.__class__.__name__}


# ---------------------------------------------------------------------------
# Mock provider (in-memory)
# ---------------------------------------------------------------------------

class MockCRMProvider(BaseCRMProvider):
    """Stores everything in a process-local dict. Perfect for tests."""

    def __init__(self) -> None:
        self._store: dict[str, dict] = {}

    # helpers
    def _make_id(self) -> str:
        return str(uuid.uuid4())

    def push_lead(self, lead_data: dict) -> dict:
        lead_id = lead_data.get("id") or self._make_id()
        record = {
            "id": lead_id,
            "data": lead_data,
            "status": lead_data.get("status", "new"),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self._store[lead_id] = record
        return record

    def update_lead_status(self, lead_id: str, status: str) -> dict:
        rec = self._store.get(lead_id)
        if not rec:
            return {"error": "not_found", "lead_id": lead_id}
        rec["status"] = status
        rec["updated_at"] = datetime.now(timezone.utc).isoformat()
        return rec

    def get_lead(self, lead_id: str) -> Optional[dict]:
        return self._store.get(lead_id)

    def sync_contacts(self, contacts: list[dict]) -> dict:
        pushed, skipped = 0, 0
        for c in contacts:
            email = c.get("email", "")
            # skip if already present (by email match)
            existing = any(
                r["data"].get("email") == email for r in self._store.values()
            )
            if existing:
                skipped += 1
            else:
                self.push_lead(c)
                pushed += 1
        return {
            "total": len(contacts),
            "pushed": pushed,
            "skipped": skipped,
        }


# ---------------------------------------------------------------------------
# Stub providers (placeholder)
# ---------------------------------------------------------------------------

class FeishuCRMProvider(BaseCRMProvider):
    """TODO: integrate with Feishu (Lark) CRM API."""

    def push_lead(self, lead_data: dict) -> dict:
        raise NotImplementedError("FeishuCRMProvider.push_lead – TODO")

    def update_lead_status(self, lead_id: str, status: str) -> dict:
        raise NotImplementedError("FeishuCRMProvider.update_lead_status – TODO")

    def get_lead(self, lead_id: str) -> Optional[dict]:
        raise NotImplementedError("FeishuCRMProvider.get_lead – TODO")

    def sync_contacts(self, contacts: list[dict]) -> dict:
        raise NotImplementedError("FeishuCRMProvider.sync_contacts – TODO")


class SalesforceCRMProvider(BaseCRMProvider):
    """TODO: integrate with Salesforce REST API."""

    def push_lead(self, lead_data: dict) -> dict:
        raise NotImplementedError("SalesforceCRMProvider.push_lead – TODO")

    def update_lead_status(self, lead_id: str, status: str) -> dict:
        raise NotImplementedError("SalesforceCRMProvider.update_lead_status – TODO")

    def get_lead(self, lead_id: str) -> Optional[dict]:
        raise NotImplementedError("SalesforceCRMProvider.get_lead – TODO")

    def sync_contacts(self, contacts: list[dict]) -> dict:
        raise NotImplementedError("SalesforceCRMProvider.sync_contacts – TODO")


class HubspotCRMProvider(BaseCRMProvider):
    """TODO: integrate with HubSpot CRM API."""

    def push_lead(self, lead_data: dict) -> dict:
        raise NotImplementedError("HubspotCRMProvider.push_lead – TODO")

    def update_lead_status(self, lead_id: str, status: str) -> dict:
        raise NotImplementedError("HubspotCRMProvider.update_lead_status – TODO")

    def get_lead(self, lead_id: str) -> Optional[dict]:
        raise NotImplementedError("HubspotCRMProvider.get_lead – TODO")

    def sync_contacts(self, contacts: list[dict]) -> dict:
        raise NotImplementedError("HubspotCRMProvider.sync_contacts – TODO")


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

_PROVIDERS: dict[str, type[BaseCRMProvider]] = {
    "mock": MockCRMProvider,
    "feishu": FeishuCRMProvider,
    "salesforce": SalesforceCRMProvider,
    "hubspot": HubspotCRMProvider,
}


def get_crm_provider(provider_name: str | None = None) -> BaseCRMProvider:
    """Return an instantiated CRM provider by name.

    Falls back to the CRM_PROVIDER env-var, then "mock".
    """
    name = provider_name or CRM_PROVIDER or "mock"
    cls = _PROVIDERS.get(name.lower())
    if cls is None:
        raise ValueError(f"Unknown CRM provider: {name!r}")
    return cls()
