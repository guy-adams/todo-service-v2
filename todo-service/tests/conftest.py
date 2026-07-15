"""Shared pytest fixtures.

Each test gets a freshly-constructed app (its own in-process store) so state is
fully isolated per test. A fixed, known API token is injected via settings so
auth can be exercised deterministically without any hard-coded production
secret.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.app import create_app
from src.config import Settings

TEST_TOKEN = "test-token-abc123"


@pytest.fixture()
def settings() -> Settings:
    return Settings(api_token=TEST_TOKEN)


@pytest.fixture()
def app(settings: Settings):
    return create_app(settings=settings)


@pytest.fixture()
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def auth():
    return {"Authorization": f"Bearer {TEST_TOKEN}"}
