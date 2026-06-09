"""Automation Rules Engine – evaluates conditions & executes actions."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from app.models.automation import AutomationRule, TriggerType

log = logging.getLogger(__name__)

# Supported operators
_OPS: dict[str, Any] = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    ">": lambda a, b: float(a) > float(b),
    ">=": lambda a, b: float(a) >= float(b),
    "<": lambda a, b: float(a) < float(b),
    "<=": lambda a, b: float(a) <= float(b),
    "in": lambda a, b: a in b,
    "contains": lambda a, b: b in str(a),
}


class AutomationEngine:
    """Evaluate automation rules and execute matching actions."""

    # ------------------------------------------------------------------
    # Condition evaluation
    # ------------------------------------------------------------------

    @staticmethod
    def _check_condition(cond: dict, context: dict) -> bool:
        field = cond.get("field", "")
        operator = cond.get("operator", "==")
        expected = cond.get("value")
        actual = context.get(field)
        if actual is None:
            return False
        fn = _OPS.get(operator)
        if fn is None:
            log.warning("Unknown operator %s – skipping condition", operator)
            return False
        try:
            return fn(actual, expected)
        except Exception:
            return False

    @classmethod
    def _rule_matches(cls, rule: AutomationRule, context: dict) -> bool:
        conditions = rule.conditions or []
        if not conditions:
            return True  # no conditions = always matches
        return all(cls._check_condition(c, context) for c in conditions)

    # ------------------------------------------------------------------
    # Rule evaluation
    # ------------------------------------------------------------------

    def evaluate_rules(
        self,
        trigger_type: str,
        context_data: dict,
        db: Session,
    ) -> list[dict]:
        """Check all active rules for the given trigger; execute matching ones.

        Returns list of dicts: {rule_id, rule_name, actions_executed: [...]}
        """
        results: list[dict] = []

        rules = (
            db.query(AutomationRule)
            .filter(
                AutomationRule.is_active == True,  # noqa: E712
                AutomationRule.trigger == trigger_type,
            )
            .order_by(AutomationRule.priority.desc())
            .all()
        )

        for rule in rules:
            if not self._rule_matches(rule, context_data):
                continue
            executed: list[dict] = []
            for action in (rule.actions or []):
                result = self.execute_action(action, context_data, db)
                executed.append(result)
            results.append({
                "rule_id": rule.id,
                "rule_name": rule.name,
                "actions_executed": executed,
            })
        return results

    # ------------------------------------------------------------------
    # Action execution
    # ------------------------------------------------------------------

    def execute_action(
        self,
        action: dict,
        context_data: dict,
        db: Session,
    ) -> dict:
        action_type = action.get("type", "")
        params = action.get("params", {})
        try:
            handler = getattr(self, f"_action_{action_type}", None)
            if handler is None:
                return {"type": action_type, "status": "unknown", "detail": "no handler"}
            handler(params, context_data, db)
            return {"type": action_type, "status": "ok"}
        except Exception as exc:
            log.exception("Action %s failed", action_type)
            return {"type": action_type, "status": "error", "detail": str(exc)}

    # -- individual action handlers --

    @staticmethod
    def _action_add_to_campaign(
        params: dict, context: dict, db: Session,
    ) -> None:
        """Add the lead to a campaign (stub – logs for now)."""
        campaign_id = params.get("campaign_id")
        lead_id = context.get("lead_id")
        log.info("ACTION add_to_campaign: lead=%s campaign=%s", lead_id, campaign_id)

    @staticmethod
    def _action_send_email(
        params: dict, context: dict, db: Session,
    ) -> None:
        """Send an email (stub – logs for now)."""
        to = context.get("email") or params.get("to")
        template = params.get("template", "default")
        log.info("ACTION send_email: to=%s template=%s", to, template)

    @staticmethod
    def _action_update_status(
        params: dict, context: dict, db: Session,
    ) -> None:
        """Update lead status in DB."""
        from app.models.lead import Lead, LeadStatus

        lead_id = context.get("lead_id")
        new_status = params.get("status", "contacted")
        if lead_id:
            lead = db.query(Lead).filter(Lead.id == lead_id).first()
            if lead:
                lead.status = LeadStatus(new_status)
                db.commit()

    @staticmethod
    def _action_notify(
        params: dict, context: dict, db: Session,
    ) -> None:
        """Send a notification (stub – logs for now)."""
        message = params.get("message", "Automation triggered")
        log.info("ACTION notify: %s", message)
