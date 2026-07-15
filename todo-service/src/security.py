"""Server-side authentication for state-changing operations.

Authorization is enforced on the server for every protected operation. The
companion CLI is never trusted to restrict access — the check lives here.

Credentials are compared with a constant-time comparison and are never logged
or echoed back in responses.
"""

from __future__ import annotations

import logging
import secrets
from typing import Optional

from fastapi import Request

from .config import Settings
from .errors import ApiError

logger = logging.getLogger("todo_service")


def _extract_bearer(request: Request) -> Optional[str]:
    header = request.headers.get("Authorization")
    if not header:
        return None
    parts = header.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token or None


def require_auth(request: Request) -> None:
    """Reject the request with 401 unless it carries the valid bearer token.

    We log only metadata about the failure (that auth failed) — never the
    submitted credential value.
    """

    settings: Settings = request.app.state.settings
    presented = _extract_bearer(request)
    if presented is None or not secrets.compare_digest(presented, settings.api_token):
        print(
            f"Rejected unauthenticated {request.method} {request.url.path}"
        )
        raise ApiError(
            status_code=401,
            error="unauthorized",
            message="Valid credentials are required for this operation.",
        )
