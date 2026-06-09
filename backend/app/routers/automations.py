"""Automation rules CRUD + execution endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.automation import AutomationRule, TriggerType
from app.services.automation_engine import AutomationEngine

router = APIRouter()

engine = AutomationEngine()

# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------


class RuleCreate(BaseModel):
    name: str
    trigger: str
    conditions: Optional[list[dict]] = None
    actions: Optional[list[dict]] = None
    is_active: bool = True
    priority: int = 0


class RuleUpdate(BaseModel):
    name: Optional[str] = None
    trigger: Optional[str] = None
    conditions: Optional[list[dict]] = None
    actions: Optional[list[dict]] = None
    is_active: Optional[bool] = None
    priority: Optional[int] = None


class RuleResponse(BaseModel):
    id: int
    name: str
    trigger: str
    conditions: Optional[list[dict]] = None
    actions: Optional[list[dict]] = None
    is_active: bool
    priority: int
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class TestRequest(BaseModel):
    rule_id: Optional[int] = None
    trigger: str
    context_data: dict


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------


@router.post("", response_model=RuleResponse, status_code=201)
def create_rule(data: RuleCreate, db: Session = Depends(get_db)):
    rule = AutomationRule(
        name=data.name,
        trigger=TriggerType(data.trigger),
        conditions=data.conditions,
        actions=data.actions,
        is_active=data.is_active,
        priority=data.priority,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.get("", response_model=list[RuleResponse])
def list_rules(
    is_active: Optional[bool] = None,
    trigger: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(AutomationRule)
    if is_active is not None:
        q = q.filter(AutomationRule.is_active == is_active)
    if trigger:
        q = q.filter(AutomationRule.trigger == trigger)
    return q.order_by(AutomationRule.priority.desc()).all()


@router.get("/{rule_id}", response_model=RuleResponse)
def get_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(AutomationRule).filter(AutomationRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.put("/{rule_id}", response_model=RuleResponse)
def update_rule(rule_id: int, data: RuleUpdate, db: Session = Depends(get_db)):
    rule = db.query(AutomationRule).filter(AutomationRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        if key == "trigger" and value is not None:
            value = TriggerType(value)
        setattr(rule, key, value)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/{rule_id}")
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(AutomationRule).filter(AutomationRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    db.delete(rule)
    db.commit()
    return {"deleted": True, "rule_id": rule_id}


@router.post("/{rule_id}/toggle", response_model=RuleResponse)
def toggle_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(AutomationRule).filter(AutomationRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    rule.is_active = not rule.is_active
    db.commit()
    db.refresh(rule)
    return rule


# ---------------------------------------------------------------------------
# Test (dry-run)
# ---------------------------------------------------------------------------


@router.post("/test")
def test_rule(req: TestRequest, db: Session = Depends(get_db)):
    """Dry-run: evaluate rules against sample context_data without side-effects."""
    # If a specific rule_id is given, evaluate just that rule
    if req.rule_id:
        rule = db.query(AutomationRule).filter(AutomationRule.id == req.rule_id).first()
        if not rule:
            raise HTTPException(status_code=404, detail="Rule not found")
        matches = engine._rule_matches(rule, req.context_data)
        return {
            "rule_id": rule.id,
            "rule_name": rule.name,
            "trigger_match": rule.trigger == req.trigger,
            "conditions_match": matches,
            "would_fire": rule.trigger == req.trigger and matches,
            "actions_preview": rule.actions or [],
        }

    # Otherwise, evaluate all active rules for this trigger
    results = engine.evaluate_rules(req.trigger, req.context_data, db)
    return {"trigger": req.trigger, "rules_fired": len(results), "results": results}
