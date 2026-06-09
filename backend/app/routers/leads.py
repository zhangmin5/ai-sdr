from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.models.lead import Lead, LeadStatus
from app.schemas.lead import LeadCreate, LeadUpdate, LeadResponse, LeadImport, LeadListResponse
from app.services.ai_engine import AIEngine
from app.services.lead_scorer import LeadScorer
from app.services.enrichment import LeadEnricher

router = APIRouter()

VALID_SORT_FIELDS = {"created_at", "score", "company_name"}


@router.post("/", response_model=LeadResponse)
def create_lead(lead: LeadCreate, db: Session = Depends(get_db)):
    db_lead = Lead(**lead.model_dump())
    db.add(db_lead)
    db.commit()
    db.refresh(db_lead)
    return db_lead


@router.get("/", response_model=LeadListResponse)
def list_leads(
    status: str = None,
    industry: str = None,
    search: str = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    page: int = 1,
    per_page: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(Lead)
    if status:
        query = query.filter(Lead.status == status)
    if industry:
        query = query.filter(Lead.industry == industry)
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Lead.company_name.ilike(search_term),
                Lead.contact_name.ilike(search_term),
                Lead.email.ilike(search_term),
            )
        )

    total = query.count()

    # Sorting
    sort_field = sort_by if sort_by in VALID_SORT_FIELDS else "created_at"
    sort_col = getattr(Lead, sort_field, Lead.created_at)
    if sort_order.lower() == "asc":
        query = query.order_by(sort_col.asc())
    else:
        query = query.order_by(sort_col.desc())

    # Pagination
    offset = (page - 1) * per_page
    items = query.offset(offset).limit(per_page).all()
    has_next = (offset + per_page) < total

    return LeadListResponse(
        items=items,
        total=total,
        page=page,
        per_page=per_page,
        has_next=has_next,
    )


@router.get("/{lead_id}", response_model=LeadResponse)
def get_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead


@router.put("/{lead_id}", response_model=LeadResponse)
def update_lead(lead_id: int, lead_update: LeadUpdate, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    update_data = lead_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if key == "status" and isinstance(value, str):
            value = LeadStatus(value)
        setattr(lead, key, value)
    db.commit()
    db.refresh(lead)
    return lead


@router.delete("/{lead_id}")
def delete_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    db.delete(lead)
    db.commit()
    return {"ok": True}


@router.post("/import")
def import_leads(data: LeadImport, db: Session = Depends(get_db)):
    count = 0
    for lead_data in data.leads:
        db_lead = Lead(**lead_data.model_dump())
        db.add(db_lead)
        count += 1
    db.commit()
    return {"count": count}


@router.post("/{lead_id}/score", response_model=LeadResponse)
def score_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    scorer = LeadScorer()
    lead.score = scorer.score({
        "company_name": lead.company_name,
        "contact_name": lead.contact_name,
        "email": lead.email,
        "phone": lead.phone,
        "industry": lead.industry,
    })
    db.commit()
    db.refresh(lead)
    return lead


# ---- Enrichment Endpoints ----

class BatchEnrichRequest(BaseModel):
    lead_ids: list[int]


class EnrichResponse(BaseModel):
    lead_id: int
    enriched_data: dict
    status: str = "enriched"


@router.post("/{lead_id}/enrich", response_model=EnrichResponse)
def enrich_lead(lead_id: int, db: Session = Depends(get_db)):
    """Enrich a single lead with company/contact data."""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    enricher = LeadEnricher(mock=True)
    enriched = enricher.enrich_lead({
        "company_name": lead.company_name,
        "email": lead.email,
        "industry": lead.industry,
    })

    # Update lead with enrichment data
    if enriched.get("company_size"):
        lead.company_size = enriched["company_size"]
    if enriched.get("revenue_range"):
        lead.revenue_range = enriched["revenue_range"]
    if enriched.get("tech_stack"):
        lead.tech_stack = enriched["tech_stack"]
    if enriched.get("funding_stage"):
        lead.funding_stage = enriched["funding_stage"]
    if enriched.get("website"):
        lead.website = enriched["website"]
    if enriched.get("description"):
        lead.description = enriched["description"]

    db.commit()
    db.refresh(lead)

    return EnrichResponse(
        lead_id=lead.id,
        enriched_data=enriched,
    )


@router.post("/batch-enrich", response_model=list[EnrichResponse])
def batch_enrich_leads(data: BatchEnrichRequest, db: Session = Depends(get_db)):
    """Enrich multiple leads at once."""
    enricher = LeadEnricher(mock=True)
    results = []

    for lid in data.lead_ids:
        lead = db.query(Lead).filter(Lead.id == lid).first()
        if not lead:
            continue

        enriched = enricher.enrich_lead({
            "company_name": lead.company_name,
            "email": lead.email,
            "industry": lead.industry,
        })

        if enriched.get("company_size"):
            lead.company_size = enriched["company_size"]
        if enriched.get("revenue_range"):
            lead.revenue_range = enriched["revenue_range"]
        if enriched.get("tech_stack"):
            lead.tech_stack = enriched["tech_stack"]
        if enriched.get("funding_stage"):
            lead.funding_stage = enriched["funding_stage"]
        if enriched.get("website"):
            lead.website = enriched["website"]
        if enriched.get("description"):
            lead.description = enriched["description"]

        results.append(EnrichResponse(
            lead_id=lead.id,
            enriched_data=enriched,
        ))

    db.commit()
    return results
