from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.meeting import Meeting, MeetingStatus
from app.models.lead import Lead
from app.schemas.meeting import MeetingCreate, MeetingUpdate, MeetingResponse

router = APIRouter()


@router.post("/", response_model=MeetingResponse)
def create_meeting(data: MeetingCreate, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == data.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    meeting = Meeting(
        lead_id=data.lead_id,
        campaign_id=data.campaign_id,
        title=data.title,
        scheduled_at=data.scheduled_at,
        duration_minutes=data.duration_minutes,
        status=MeetingStatus(data.status) if isinstance(data.status, str) else data.status,
        notes=data.notes,
        location=data.location,
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return meeting


@router.get("/", response_model=list[MeetingResponse])
def list_meetings(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(Meeting).offset(skip).limit(limit).all()


@router.get("/{meeting_id}", response_model=MeetingResponse)
def get_meeting(meeting_id: int, db: Session = Depends(get_db)):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting


@router.put("/{meeting_id}", response_model=MeetingResponse)
def update_meeting(meeting_id: int, update: MeetingUpdate, db: Session = Depends(get_db)):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    update_data = update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if key == "status" and isinstance(value, str):
            value = MeetingStatus(value)
        setattr(meeting, key, value)
    db.commit()
    db.refresh(meeting)
    return meeting


@router.delete("/{meeting_id}")
def delete_meeting(meeting_id: int, db: Session = Depends(get_db)):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    db.delete(meeting)
    db.commit()
    return {"ok": True}
