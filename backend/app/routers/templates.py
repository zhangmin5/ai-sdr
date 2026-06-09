"""Template router - CRUD + render for outreach message templates."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.template import Template, TemplateCategory
from app.services.template_renderer import render_template

router = APIRouter()


# ---- Schemas ----

class TemplateCreate(BaseModel):
    name: str
    category: str = "outreach"
    subject: Optional[str] = None
    body: str
    variables: Optional[list] = None
    is_default: bool = False


class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    variables: Optional[list] = None
    is_default: Optional[bool] = None


class TemplateResponse(BaseModel):
    id: int
    name: str
    category: str
    subject: Optional[str] = None
    body: str
    variables: Optional[list] = None
    is_default: bool
    usage_count: int

    model_config = {"from_attributes": True}


class RenderRequest(BaseModel):
    variables: dict


class RenderResponse(BaseModel):
    subject: Optional[str] = None
    body: str


# ---- CRUD Endpoints ----

@router.post("/", response_model=TemplateResponse)
def create_template(data: TemplateCreate, db: Session = Depends(get_db)):
    """Create a new template."""
    try:
        category = TemplateCategory(data.category)
    except ValueError:
        raise HTTPException(status_code=422, detail=f"Invalid category: {data.category}")
    tpl = Template(
        name=data.name,
        category=category,
        subject=data.subject,
        body=data.body,
        variables=data.variables,
        is_default=data.is_default,
    )
    db.add(tpl)
    db.commit()
    db.refresh(tpl)
    return tpl


@router.get("/", response_model=list[TemplateResponse])
def list_templates(
    category: str = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all templates, optionally filtered by category."""
    query = db.query(Template)
    if category:
        query = query.filter(Template.category == category)
    return query.offset(skip).limit(limit).all()


@router.get("/{template_id}", response_model=TemplateResponse)
def get_template(template_id: int, db: Session = Depends(get_db)):
    """Get a template by ID."""
    tpl = db.query(Template).filter(Template.id == template_id).first()
    if not tpl:
        raise HTTPException(status_code=404, detail="Template not found")
    return tpl


@router.put("/{template_id}", response_model=TemplateResponse)
def update_template(
    template_id: int, data: TemplateUpdate, db: Session = Depends(get_db)
):
    """Update a template."""
    tpl = db.query(Template).filter(Template.id == template_id).first()
    if not tpl:
        raise HTTPException(status_code=404, detail="Template not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if key == "category" and isinstance(value, str):
            value = TemplateCategory(value)
        setattr(tpl, key, value)
    db.commit()
    db.refresh(tpl)
    return tpl


@router.delete("/{template_id}")
def delete_template(template_id: int, db: Session = Depends(get_db)):
    """Delete a template."""
    tpl = db.query(Template).filter(Template.id == template_id).first()
    if not tpl:
        raise HTTPException(status_code=404, detail="Template not found")
    db.delete(tpl)
    db.commit()
    return {"ok": True}


@router.post("/{template_id}/render", response_model=RenderResponse)
def render_template_endpoint(
    template_id: int, data: RenderRequest, db: Session = Depends(get_db)
):
    """Render a template with the given variables."""
    tpl = db.query(Template).filter(Template.id == template_id).first()
    if not tpl:
        raise HTTPException(status_code=404, detail="Template not found")

    rendered_body = render_template(tpl.body, data.variables)
    rendered_subject = (
        render_template(tpl.subject, data.variables) if tpl.subject else None
    )

    # Increment usage count
    tpl.usage_count += 1
    db.commit()

    return RenderResponse(subject=rendered_subject, body=rendered_body)
