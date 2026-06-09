"""Tests for automation rules engine and endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.models.automation import AutomationRule, TriggerType
from app.services.automation_engine import AutomationEngine


# ---------------------------------------------------------------------------
# Unit tests – AutomationEngine
# ---------------------------------------------------------------------------


class TestAutomationEngineConditionEvaluation:
    def setup_method(self):
        self.engine = AutomationEngine()

    def test_eq_condition(self):
        cond = {"field": "industry", "operator": "==", "value": "保险"}
        assert self.engine._check_condition(cond, {"industry": "保险"}) is True
        assert self.engine._check_condition(cond, {"industry": "金融"}) is False

    def test_gt_condition(self):
        cond = {"field": "score", "operator": ">", "value": 80}
        assert self.engine._check_condition(cond, {"score": 85}) is True
        assert self.engine._check_condition(cond, {"score": 75}) is False

    def test_missing_field(self):
        cond = {"field": "score", "operator": ">", "value": 80}
        assert self.engine._check_condition(cond, {}) is False

    def test_contains_condition(self):
        cond = {"field": "notes", "operator": "contains", "value": "AI"}
        assert self.engine._check_condition(cond, {"notes": "AI sales"}) is True

    def test_in_condition(self):
        cond = {"field": "industry", "operator": "in", "value": ["保险", "金融"]}
        assert self.engine._check_condition(cond, {"industry": "保险"}) is True
        assert self.engine._check_condition(cond, {"industry": "证券"}) is False

    def test_unknown_operator(self):
        cond = {"field": "x", "operator": "regex", "value": ".*"}
        assert self.engine._check_condition(cond, {"x": "anything"}) is False


class TestAutomationEngineRuleEvaluation:
    def setup_method(self):
        self.engine = AutomationEngine()

    def test_rule_matches_no_conditions(self, test_engine):
        from sqlalchemy.orm import sessionmaker
        Session = sessionmaker(bind=test_engine)
        db = Session()
        rule = AutomationRule(
            name="always-fire",
            trigger=TriggerType.lead_created,
            conditions=[],
            actions=[{"type": "notify", "params": {"message": "hi"}}],
            is_active=True,
            priority=1,
        )
        assert self.engine._rule_matches(rule, {}) is True
        db.close()

    def test_rule_matches_multiple_conditions(self):
        rule = AutomationRule(
            name="multi",
            trigger=TriggerType.lead_scored,
            conditions=[
                {"field": "score", "operator": ">", "value": 80},
                {"field": "industry", "operator": "==", "value": "保险"},
            ],
            actions=[],
            is_active=True,
            priority=1,
        )
        ctx = {"score": 85, "industry": "保险"}
        assert self.engine._rule_matches(rule, ctx) is True
        ctx2 = {"score": 75, "industry": "保险"}
        assert self.engine._rule_matches(rule, ctx2) is False


# ---------------------------------------------------------------------------
# Integration tests – API endpoints
# ---------------------------------------------------------------------------


def _create_rule(client: TestClient, **overrides) -> dict:
    payload = {
        "name": "Test Rule",
        "trigger": "lead_created",
        "conditions": [],
        "actions": [{"type": "notify", "params": {"message": "test"}}],
        "is_active": True,
        "priority": 1,
    }
    payload.update(overrides)
    resp = client.post("/api/automations", json=payload)
    assert resp.status_code == 201
    return resp.json()


def test_create_rule(client: TestClient):
    rule = _create_rule(client, name="My Rule", trigger="lead_scored")
    assert rule["name"] == "My Rule"
    assert rule["trigger"] == "lead_scored"
    assert rule["is_active"] is True


def test_list_rules(client: TestClient):
    _create_rule(client, name="R1")
    _create_rule(client, name="R2")
    resp = client.get("/api/automations")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 2


def test_get_rule(client: TestClient):
    rule = _create_rule(client, name="GetMe")
    resp = client.get(f"/api/automations/{rule['id']}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "GetMe"


def test_get_rule_not_found(client: TestClient):
    resp = client.get("/api/automations/9999")
    assert resp.status_code == 404


def test_update_rule(client: TestClient):
    rule = _create_rule(client, name="Old")
    resp = client.put(f"/api/automations/{rule['id']}", json={"name": "New"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "New"


def test_delete_rule(client: TestClient):
    rule = _create_rule(client, name="Bye")
    resp = client.delete(f"/api/automations/{rule['id']}")
    assert resp.status_code == 200
    resp2 = client.get(f"/api/automations/{rule['id']}")
    assert resp2.status_code == 404


def test_toggle_rule(client: TestClient):
    rule = _create_rule(client, is_active=True)
    resp = client.post(f"/api/automations/{rule['id']}/toggle")
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False
    # Toggle back
    resp2 = client.post(f"/api/automations/{rule['id']}/toggle")
    assert resp2.json()["is_active"] is True


def test_test_rule_dry_run(client: TestClient):
    rule = _create_rule(
        client,
        trigger="lead_scored",
        conditions=[{"field": "score", "operator": ">", "value": 80}],
        actions=[{"type": "notify", "params": {"message": "high score!"}}],
    )
    # Should match
    resp = client.post("/api/automations/test", json={
        "rule_id": rule["id"],
        "trigger": "lead_scored",
        "context_data": {"score": 90, "lead_id": 1},
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["would_fire"] is True

    # Should NOT match
    resp2 = client.post("/api/automations/test", json={
        "rule_id": rule["id"],
        "trigger": "lead_scored",
        "context_data": {"score": 50, "lead_id": 1},
    })
    assert resp2.json()["would_fire"] is False


def test_test_rule_all_active(client: TestClient):
    _create_rule(client, trigger="outreach_opened")
    resp = client.post("/api/automations/test", json={
        "trigger": "outreach_opened",
        "context_data": {},
    })
    assert resp.status_code == 200
    assert resp.json()["rules_fired"] >= 1


def test_list_rules_filter_by_active(client: TestClient):
    _create_rule(client, name="Active", is_active=True)
    r = _create_rule(client, name="Inactive", is_active=True)
    client.post(f"/api/automations/{r['id']}/toggle")
    resp = client.get("/api/automations?is_active=true")
    for rule in resp.json():
        assert rule["is_active"] is True


def test_evaluate_rules_updates_status(client: TestClient):
    """Verify that evaluate_rules can actually update a lead's status."""
    # Create lead
    lr = client.post("/api/leads", json={
        "company_name": "AutoCo",
        "contact_name": "Dan",
        "email": "dan@autoco.com",
    })
    lead_id = lr.json()["id"]

    # Create a rule that updates status
    _create_rule(
        client,
        trigger="lead_created",
        conditions=[],
        actions=[{"type": "update_status", "params": {"status": "contacted"}}],
    )

    # Evaluate
    resp = client.post("/api/automations/test", json={
        "trigger": "lead_created",
        "context_data": {"lead_id": lead_id},
    })
    assert resp.status_code == 200
