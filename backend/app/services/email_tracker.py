"""Email open / click tracking helpers."""

from __future__ import annotations

import hashlib
from typing import Optional
from urllib.parse import quote_plus

# Base URL will be resolved at request-time from settings or env-var.
import os

TRACKING_BASE_URL: str = os.getenv("TRACKING_BASE_URL", "http://localhost:8000")


class EmailTracker:
    """Generate tracking pixel URLs and wrapped redirect links."""

    def __init__(self, base_url: Optional[str] = None) -> None:
        self.base_url = (base_url or TRACKING_BASE_URL).rstrip("/")

    # ------------------------------------------------------------------
    # Pixel (open tracking)
    # ------------------------------------------------------------------

    def generate_tracking_pixel(self, outreach_id: int) -> str:
        """Return a 1×1 transparent image URL for embedding in HTML email."""
        return f"{self.base_url}/api/t/pixel/{outreach_id}"

    # ------------------------------------------------------------------
    # Link wrapping (click tracking)
    # ------------------------------------------------------------------

    @staticmethod
    def _make_link_id(original_url: str) -> str:
        """Deterministic short id from the URL so we can look it up later."""
        return hashlib.md5(original_url.encode()).hexdigest()[:10]

    def generate_tracked_link(self, outreach_id: int, original_url: str) -> str:
        """Return a redirect URL that records the click before forwarding."""
        link_id = self._make_link_id(original_url)
        return f"{self.base_url}/api/t/link/{outreach_id}/{link_id}"

    # ------------------------------------------------------------------
    # In-memory link store (for resolving link_id -> original_url)
    # ------------------------------------------------------------------

    # Key: (outreach_id, link_id) -> original_url
    _link_map: dict[tuple[int, str], str] = {}

    def register_link(self, outreach_id: int, original_url: str) -> str:
        """Register and return a tracked link URL."""
        link_id = self._make_link_id(original_url)
        self._link_map[(outreach_id, link_id)] = original_url
        return self.generate_tracked_link(outreach_id, original_url)

    def resolve_link(self, outreach_id: int, link_id: str) -> Optional[str]:
        """Look up the original URL behind a tracked link."""
        return self._link_map.get((outreach_id, link_id))


# Module-level singleton
email_tracker = EmailTracker()
