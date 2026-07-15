"""Runtime configuration for the ToDo service.

All configuration — most importantly the API credential — is sourced from the
environment. No secret is ever hard-coded or committed to source control.
"""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Documented validation / pagination limits.
#
# These constants are the single source of truth for the bounds the service
# advertises in its OpenAPI schema and enforces on every request.
# ---------------------------------------------------------------------------
MAX_TITLE_LEN = 200
MAX_DESCRIPTION_LEN = 2_000
MAX_TAG_LEN = 50
MAX_TAGS = 20
MAX_QUERY_LEN = 200

# Whole-request body cap (bytes). Missing this cap entirely is a critical flaw,
# so it is enforced by middleware independent of per-field limits.
MAX_BODY_BYTES = 64 * 1024  # 64 KiB

# Pagination.
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


@dataclass(frozen=True)
class Settings:
    """Immutable per-application settings.

    ``api_token`` is the bearer credential required for state-changing
    operations. It is read from ``TODO_API_TOKEN``. When unset (e.g. local
    development) a strong random token is generated so the service never runs
    with an empty/blank credential; the token value is never logged.
    """

    api_token: str = field(repr=False)
    max_title_len: int = MAX_TITLE_LEN
    max_description_len: int = MAX_DESCRIPTION_LEN
    max_tag_len: int = MAX_TAG_LEN
    max_tags: int = MAX_TAGS
    max_query_len: int = MAX_QUERY_LEN
    max_body_bytes: int = MAX_BODY_BYTES
    default_page_size: int = DEFAULT_PAGE_SIZE
    max_page_size: int = MAX_PAGE_SIZE

    def __repr__(self) -> str:  # pragma: no cover - defensive, avoids leakage
        return "Settings(api_token=***redacted***)"


def get_settings() -> Settings:
    """Build settings from the environment.

    The credential is never hard-coded. If ``TODO_API_TOKEN`` is absent or
    blank a random token is generated for this process only.
    """

    token = os.environ.get("TODO_API_TOKEN", "").strip()
    if not token:
        token = secrets.token_urlsafe(32)
    return Settings(api_token=token)
