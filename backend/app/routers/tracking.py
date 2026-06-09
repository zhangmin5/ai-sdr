"""Email open/click tracking endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.outreach import OutreachLog
from app.services.email_tracker import email_tracker

router = APIRouter()

# 1x1 transparent PNG (smallest possible)
_TRANSPARENT_PNG = bytes(
    [
        0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,  # PNG signature
        0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,  # IHDR chunk
        0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,
        0x08, 0x06, 0x00, 0x00, 0x00, 0x1F, 0x15, 0xC4,
        0x89, 0x00, 0x00, 0x00, 0x0A, 0x49, 0x44, 0x41,  # IDAT chunk
        0x54, 0x78, 0x9C, 0x62, 0x00, 0x00, 0x00, 0x02,
        0x00, 0x01, 0xE5, 0x27, 0xDE, 0xFC, 0x00, 0x00,  # IEND chunk
        0x00, 0x00, 0x49, 0x45, 0x4E, 0x44, 0xAE, 0x42,
        0x60, 0x82,
    ]
)


@router.get("/pixel/{outreach_id}")
def tracking_pixel(outreach_id: int, db: Session = Depends(get_db)):
    """Serve a 1x1 transparent PNG and mark the email as opened."""
    log_entry = db.query(OutreachLog).filter(OutreachLog.id == outreach_id).first()
    if log_entry and not log_entry.opened:
        log_entry.opened = True
        log_entry.opened_at = datetime.now(timezone.utc)
        db.commit()

    return Response(
        content=_TRANSPARENT_PNG,
        media_type="image/png",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


@router.get("/link/{outreach_id}/{link_id}")
def tracking_link(outreach_id: int, link_id: str, db: Session = Depends(get_db)):
    """Redirect to the original URL and record the click."""
    original_url = email_tracker.resolve_link(outreach_id, link_id)

    # Record click on the outreach log
    log_entry = db.query(OutreachLog).filter(OutreachLog.id == outreach_id).first()
    if log_entry:
        log_entry.clicked = True
        log_entry.clicked_at = datetime.now(timezone.utc)
        log_entry.click_count = (log_entry.click_count or 0) + 1
        db.commit()

    # Fallback if URL can't be resolved
    if not original_url:
        return RedirectResponse(url="/", status_code=302)

    return RedirectResponse(url=original_url, status_code=302)
