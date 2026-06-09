"""CRM integration endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.lead import Lead
from app.services.crm_integration import get_crm_provider

router = APIRouter()


class SyncRequest(BaseModel):
    lead_ids: list[int] | None = None


class SyncResponse(BaseModel):
    synced: int
    skipped: int
    errors: int


@router.post("/sync", response_model=SyncResponse)
def crm_sync(req: SyncRequest, db: Session = Depends(get_db)):
    """Push leads to the configured CRM."""
    provider = get_crm_provider()

    query = db.query(Lead)
    if req.lead_ids:
        query = query.filter(Lead.id.in_(req.lead_ids))
    leads = query.all()

    contacts = [
        {
            "id": str(l.id),
            "company_name": l.company_name,
            "contact_name": l.contact_name,
            "email": l.email,
            "phone": l.phone,
            "industry": l.industry,
            "score": l.score,
            "status": l.status.value if hasattr(l.status, "value") else str(l.status),
        }
        for l in leads
    ]

    result = provider.sync_contacts(contacts)
    return SyncResponse(
        synced=result.get("pushed", 0),
        skipped=result.get("skipped", 0),
        errors=result.get("errors", 0),
    )


@router.get("/status")
def crm_status():
    """Check CRM connection / provider info."""
    provider = get_crm_provider()
    return provider.check_connection()
