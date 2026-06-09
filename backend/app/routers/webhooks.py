import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.webhook import Webhook
from app.schemas.webhook import WebhookCreate, WebhookUpdate, WebhookResponse, WebhookTestResponse
from app.services.webhook_service import trigger_webhook, verify_signature, _compute_signature

router = APIRouter()


@router.post("/", response_model=WebhookResponse)
def create_webhook(data: WebhookCreate, db: Session = Depends(get_db)):
    secret = data.secret or ""
    wh = Webhook(
        url=data.url,
        events=data.events,
        team_id=data.team_id,
        is_active=data.is_active,
        secret=secret,
        delivery_logs=[],
    )
    db.add(wh)
    db.commit()
    db.refresh(wh)
    return wh


@router.get("/", response_model=list[WebhookResponse])
def list_webhooks(team_id: int = None, db: Session = Depends(get_db)):
    query = db.query(Webhook)
    if team_id is not None:
        query = query.filter(Webhook.team_id == team_id)
    return query.order_by(Webhook.id.desc()).all()


@router.get("/{webhook_id}", response_model=WebhookResponse)
def get_webhook(webhook_id: int, db: Session = Depends(get_db)):
    wh = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Webhook not found")
    return wh


@router.put("/{webhook_id}", response_model=WebhookResponse)
def update_webhook(webhook_id: int, data: WebhookUpdate, db: Session = Depends(get_db)):
    wh = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Webhook not found")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(wh, key, value)
    db.commit()
    db.refresh(wh)
    return wh


@router.delete("/{webhook_id}")
def delete_webhook(webhook_id: int, db: Session = Depends(get_db)):
    wh = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Webhook not found")
    db.delete(wh)
    db.commit()
    return {"ok": True}


@router.post("/{webhook_id}/test", response_model=WebhookTestResponse)
def test_webhook(webhook_id: int, db: Session = Depends(get_db)):
    wh = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Webhook not found")

    # Trigger a test event
    test_payload = {"test": True, "webhook_id": webhook_id}
    results = trigger_webhook(db, "test", test_payload)

    if results:
        return WebhookTestResponse(status="ok", message="Test webhook sent")
    return WebhookTestResponse(status="ok", message="No matching webhooks triggered")


@router.get("/{webhook_id}/logs")
def get_webhook_logs(webhook_id: int, db: Session = Depends(get_db)):
    wh = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Webhook not found")
    return {"logs": wh.delivery_logs or []}
