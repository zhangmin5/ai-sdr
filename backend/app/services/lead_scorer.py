"""Lead scoring service backed by the AI engine."""
from app.services.ai_engine import AIEngine


class LeadScorer:
    """Score individual leads or batches of leads."""

    def __init__(self, ai_engine: AIEngine = None):
        self.ai_engine = ai_engine or AIEngine()

    def score(self, lead_data: dict) -> float:
        """Return a 0-100 score for a single lead."""
        return self.ai_engine.score_lead(lead_data)

    def batch_score(self, leads: list[dict]) -> list[dict]:
        """Score a list of leads, adding a ``score`` key to each dict."""
        for lead in leads:
            lead["score"] = self.score(lead)
        return leads
