from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.models.followup import FollowUpSequence, FollowUpCondition
from app.models.campaign import Campaign

router = APIRouter()


class FollowUpCreate(BaseModel):
    campaign_id: int
    step_number: int
    delay_days: int
    message_template: str
    condition: str = "no_response"


class FollowUpUpdate(BaseModel):
    step_number: Optional[int] = None
    delay_days: Optional[int] = None
    message_template: Optional[str] = None
    condition: Optional[str] = None


class FollowUpResponse(BaseModel):
    id: int
    campaign_id: int
    step_number: int
    delay_days: int
    message_template: str
    condition: str

    model_config = {"from_attributes": True}


# ---- Sequence creation schemas ----

class SequenceStep(BaseModel):
    step_number: int
    delay_days: int
    message_template: str
    condition: str = "no_response"


class CreateSequenceRequest(BaseModel):
    campaign_id: int
    steps: list[SequenceStep]


class CreateSequenceResponse(BaseModel):
    count: int
    sequences: list[FollowUpResponse]


@router.post("/", response_model=FollowUpResponse)
def create_followup(data: FollowUpCreate, db: Session = Depends(get_db)):
    campaign = db.query(Campaign).filter(Campaign.id == data.campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    seq = FollowUpSequence(
        campaign_id=data.campaign_id,
        step_number=data.step_number,
        delay_days=data.delay_days,
        message_template=data.message_template,
        condition=FollowUpCondition(data.condition),
    )
    db.add(seq)
    db.commit()
    db.refresh(seq)
    return seq


@router.get("/", response_model=list[FollowUpResponse])
def list_followups(
    campaign_id: int = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(FollowUpSequence)
    if campaign_id:
        query = query.filter(FollowUpSequence.campaign_id == campaign_id)
    return query.offset(skip).limit(limit).all()


@router.get("/pending")
def get_pending_followups(db: Session = Depends(get_db)):
    from app.services.followup_scheduler import FollowUpScheduler
    scheduler = FollowUpScheduler()
    logs = db.query(FollowUpSequence).all()
    return []


@router.post("/create-sequence", response_model=CreateSequenceResponse)
def create_sequence(data: CreateSequenceRequest, db: Session = Depends(get_db)):
    """Create a full multi-step follow-up sequence for a campaign."""
    campaign = db.query(Campaign).filter(Campaign.id == data.campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    sequences = []
    for step in data.steps:
        seq = FollowUpSequence(
            campaign_id=data.campaign_id,
            step_number=step.step_number,
            delay_days=step.delay_days,
            message_template=step.message_template,
            condition=FollowUpCondition(step.condition),
        )
        db.add(seq)
        sequences.append(seq)

    db.commit()
    for seq in sequences:
        db.refresh(seq)

    return CreateSequenceResponse(
        count=len(sequences),
        sequences=sequences,
    )


@router.get("/{followup_id}", response_model=FollowUpResponse)
def get_followup(followup_id: int, db: Session = Depends(get_db)):
    seq = db.query(FollowUpSequence).filter(FollowUpSequence.id == followup_id).first()
    if not seq:
        raise HTTPException(status_code=404, detail="Follow-up sequence not found")
    return seq


@router.put("/{followup_id}", response_model=FollowUpResponse)
def update_followup(followup_id: int, update: FollowUpUpdate, db: Session = Depends(get_db)):
    seq = db.query(FollowUpSequence).filter(FollowUpSequence.id == followup_id).first()
    if not seq:
        raise HTTPException(status_code=404, detail="Follow-up sequence not found")
    update_data = update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if key == "condition" and isinstance(value, str):
            value = FollowUpCondition(value)
        setattr(seq, key, value)
    db.commit()
    db.refresh(seq)
    return seq


@router.delete("/{followup_id}")
def delete_followup(followup_id: int, db: Session = Depends(get_db)):
    seq = db.query(FollowUpSequence).filter(FollowUpSequence.id == followup_id).first()
    if not seq:
        raise HTTPException(status_code=404, detail="Follow-up sequence not found")
    db.delete(seq)
    db.commit()
    return {"ok": True}
