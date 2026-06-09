"""A/B Testing router - create, run, and analyze A/B tests for outreach messages."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import Integer as SAInteger, func

from app.database import get_db
from app.models.ab_test import ABTest, ABTestVariant, ABTestStatus
from app.schemas.ab_test import (
    ABTestCreate,
    ABTestResponse,
    ABTestResultsResponse,
    ABTestVariantResponse,
    ABTestVariantResult,
    RecordMetricRequest,
)

router = APIRouter()


@router.post("/", response_model=ABTestResponse)
def create_ab_test(data: ABTestCreate, db: Session = Depends(get_db)):
    """Create a new A/B test with variants."""
    test = ABTest(
        name=data.name,
        campaign_id=data.campaign_id,
        status=ABTestStatus.draft,
    )
    db.add(test)
    db.flush()

    for v in data.variants:
        variant = ABTestVariant(
            test_id=test.id,
            name=v.name,
            subject=v.subject,
            body_template=v.body_template,
        )
        db.add(variant)

    db.commit()
    db.refresh(test)
    return test


@router.post("/{test_id}/start", response_model=ABTestResponse)
def start_ab_test(test_id: int, db: Session = Depends(get_db)):
    """Start running an A/B test."""
    test = db.query(ABTest).filter(ABTest.id == test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="A/B test not found")
    if test.status != ABTestStatus.draft:
        raise HTTPException(status_code=400, detail="Test must be in draft status to start")

    test.status = ABTestStatus.running
    db.commit()
    db.refresh(test)
    return test


@router.post("/{test_id}/record-metric", response_model=ABTestVariantResponse)
def record_metric(test_id: int, data: RecordMetricRequest, db: Session = Depends(get_db)):
    """Record a metric (open/reply/meeting) for a variant."""
    test = db.query(ABTest).filter(ABTest.id == test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="A/B test not found")
    if test.status != ABTestStatus.running:
        raise HTTPException(status_code=400, detail="Test must be running to record metrics")

    variant = db.query(ABTestVariant).filter(
        ABTestVariant.id == data.variant_id,
        ABTestVariant.test_id == test_id,
    ).first()
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found in this test")

    metric_map = {
        "open": "open_count",
        "reply": "reply_count",
        "meeting": "meeting_count",
    }
    field = metric_map.get(data.metric_type)
    if not field:
        raise HTTPException(status_code=400, detail=f"Invalid metric type: {data.metric_type}")

    current = getattr(variant, field)
    setattr(variant, field, current + 1)
    db.commit()
    db.refresh(variant)
    return variant


@router.get("/{test_id}/results", response_model=ABTestResultsResponse)
def get_ab_test_results(test_id: int, db: Session = Depends(get_db)):
    """Get statistical results with conversion rates for all variants."""
    test = db.query(ABTest).filter(ABTest.id == test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="A/B test not found")

    variants = db.query(ABTestVariant).filter(ABTestVariant.test_id == test_id).all()

    variant_results = []
    for v in variants:
        sends = max(v.send_count, 1)  # avoid division by zero
        variant_results.append(
            ABTestVariantResult(
                variant_id=v.id,
                variant_name=v.name,
                send_count=v.send_count,
                open_count=v.open_count,
                reply_count=v.reply_count,
                meeting_count=v.meeting_count,
                open_rate=round(v.open_count / sends, 4),
                reply_rate=round(v.reply_count / sends, 4),
                meeting_rate=round(v.meeting_count / sends, 4),
            )
        )

    return ABTestResultsResponse(
        test_id=test.id,
        test_name=test.name,
        status=test.status,
        variants=variant_results,
        winner_variant_id=test.winner_variant_id,
    )


@router.post("/{test_id}/select-winner", response_model=ABTestResponse)
def select_winner(test_id: int, variant_id: int = None, db: Session = Depends(get_db)):
    """Select the winning variant. If no variant_id given, auto-pick by reply rate."""
    test = db.query(ABTest).filter(ABTest.id == test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="A/B test not found")

    variants = db.query(ABTestVariant).filter(ABTestVariant.test_id == test_id).all()
    if not variants:
        raise HTTPException(status_code=400, detail="No variants found for this test")

    if variant_id is None:
        # Auto-select: highest reply_rate (reply_count / send_count)
        best = max(
            variants,
            key=lambda v: (
                v.reply_count / max(v.send_count, 1)
            ),
        )
        variant_id = best.id

    # Verify variant belongs to this test
    found = any(v.id == variant_id for v in variants)
    if not found:
        raise HTTPException(status_code=400, detail="Variant does not belong to this test")

    test.winner_variant_id = variant_id
    test.status = ABTestStatus.completed
    db.commit()
    db.refresh(test)
    return test
