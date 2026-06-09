from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.landing_page import LandingPage
from app.models.lead import Lead, LeadStatus
from app.schemas.landing_page import (
    LandingPageCreate, LandingPageUpdate, LandingPageResponse,
    LandingPagePublishResponse, LandingPageStatsResponse, LeadSubmission,
)
from app.services.landing_page_generator import generate_html

router = APIRouter()


@router.post("/", response_model=LandingPageResponse)
def create_landing_page(data: LandingPageCreate, db: Session = Depends(get_db)):
    # Check slug uniqueness
    existing = db.query(LandingPage).filter(LandingPage.slug == data.slug).first()
    if existing:
        raise HTTPException(status_code=400, detail="Slug already exists")
    page = LandingPage(**data.model_dump())
    db.add(page)
    db.commit()
    db.refresh(page)
    return page


@router.get("/", response_model=list[LandingPageResponse])
def list_landing_pages(db: Session = Depends(get_db)):
    return db.query(LandingPage).order_by(LandingPage.id.desc()).all()


@router.get("/{page_id}", response_model=LandingPageResponse)
def get_landing_page(page_id: int, db: Session = Depends(get_db)):
    page = db.query(LandingPage).filter(LandingPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Landing page not found")
    return page


@router.put("/{page_id}", response_model=LandingPageResponse)
def update_landing_page(page_id: int, data: LandingPageUpdate, db: Session = Depends(get_db)):
    page = db.query(LandingPage).filter(LandingPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Landing page not found")
    update_data = data.model_dump(exclude_unset=True)
    # Check slug uniqueness if slug is being updated
    if "slug" in update_data and update_data["slug"] != page.slug:
        existing = db.query(LandingPage).filter(LandingPage.slug == update_data["slug"]).first()
        if existing:
            raise HTTPException(status_code=400, detail="Slug already exists")
    for key, value in update_data.items():
        setattr(page, key, value)
    db.commit()
    db.refresh(page)
    return page


@router.delete("/{page_id}")
def delete_landing_page(page_id: int, db: Session = Depends(get_db)):
    page = db.query(LandingPage).filter(LandingPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Landing page not found")
    db.delete(page)
    db.commit()
    return {"ok": True}


@router.post("/{page_id}/publish", response_model=LandingPagePublishResponse)
def toggle_publish(page_id: int, db: Session = Depends(get_db)):
    page = db.query(LandingPage).filter(LandingPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Landing page not found")
    page.is_published = not page.is_published
    db.commit()
    db.refresh(page)
    return LandingPagePublishResponse(id=page.id, is_published=page.is_published)


@router.get("/{page_id}/stats", response_model=LandingPageStatsResponse)
def get_landing_page_stats(page_id: int, db: Session = Depends(get_db)):
    page = db.query(LandingPage).filter(LandingPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Landing page not found")
    return LandingPageStatsResponse(view_count=page.view_count, lead_count=page.lead_count)


@router.get("/public/{slug}", response_class=HTMLResponse)
def serve_landing_page(slug: str, db: Session = Depends(get_db)):
    page = db.query(LandingPage).filter(LandingPage.slug == slug).first()
    if not page:
        raise HTTPException(status_code=404, detail="Landing page not found")
    if not page.is_published:
        raise HTTPException(status_code=404, detail="Landing page not published")
    # Increment view count
    page.view_count = (page.view_count or 0) + 1
    db.commit()
    html = generate_html(page)
    return HTMLResponse(content=html)


@router.post("/public/{slug}/submit")
def submit_landing_page_lead(slug: str, data: LeadSubmission, db: Session = Depends(get_db)):
    page = db.query(LandingPage).filter(LandingPage.slug == slug).first()
    if not page:
        raise HTTPException(status_code=404, detail="Landing page not found")
    if not page.is_published:
        raise HTTPException(status_code=404, detail="Landing page not published")

    # Create a new Lead from form submission
    lead = Lead(
        company_name=data.company or "来自落地页",
        contact_name=data.name,
        email=data.email,
        phone=data.phone,
        source=f"landing_page:{slug}",
        status=LeadStatus.new,
    )
    db.add(lead)

    # Increment lead count
    page.lead_count = (page.lead_count or 0) + 1
    db.commit()

    return {"status": "ok", "message": "感谢您的提交！我们会尽快联系您。"}
