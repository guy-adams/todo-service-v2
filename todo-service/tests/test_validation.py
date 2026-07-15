"""Input-validation and size-limit tests."""

from __future__ import annotations

from src.config import (
    MAX_BODY_BYTES,
    MAX_DESCRIPTION_LEN,
    MAX_PAGE_SIZE,
    MAX_TAG_LEN,
    MAX_TITLE_LEN,
)


def test_missing_title_rejected(client, auth):
    resp = client.post("/v1/todos", json={"description": "no title"}, headers=auth)
    assert resp.status_code == 400
    assert resp.json()["error"] == "bad_request"


def test_empty_title_rejected(client, auth):
    resp = client.post("/v1/todos", json={"title": ""}, headers=auth)
    assert resp.status_code == 400


def test_whitespace_only_title_rejected(client, auth):
    resp = client.post("/v1/todos", json={"title": "   "}, headers=auth)
    assert resp.status_code == 400


def test_wrong_type_title_rejected(client, auth):
    resp = client.post("/v1/todos", json={"title": 123}, headers=auth)
    assert resp.status_code == 400


def test_wrong_type_completed_rejected(client, auth):
    resp = client.post(
        "/v1/todos", json={"title": "x", "completed": "yes"}, headers=auth
    )
    assert resp.status_code == 400


def test_oversized_title_rejected_and_not_persisted(client, auth):
    resp = client.post(
        "/v1/todos", json={"title": "a" * (MAX_TITLE_LEN + 1)}, headers=auth
    )
    assert resp.status_code == 400
    # Nothing persisted.
    assert client.get("/v1/todos").json()["total"] == 0


def test_title_at_max_length_accepted(client, auth):
    resp = client.post(
        "/v1/todos", json={"title": "a" * MAX_TITLE_LEN}, headers=auth
    )
    assert resp.status_code == 201


def test_oversized_description_rejected(client, auth):
    resp = client.post(
        "/v1/todos",
        json={"title": "ok", "description": "d" * (MAX_DESCRIPTION_LEN + 1)},
        headers=auth,
    )
    assert resp.status_code == 400


def test_oversized_tag_rejected(client, auth):
    resp = client.post(
        "/v1/todos",
        json={"title": "ok", "tags": ["t" * (MAX_TAG_LEN + 1)]},
        headers=auth,
    )
    assert resp.status_code == 400


def test_too_many_tags_rejected(client, auth):
    resp = client.post(
        "/v1/todos",
        json={"title": "ok", "tags": [f"tag{i}" for i in range(50)]},
        headers=auth,
    )
    assert resp.status_code == 400


def test_unknown_field_rejected(client, auth):
    resp = client.post(
        "/v1/todos", json={"title": "ok", "surprise": "boom"}, headers=auth
    )
    assert resp.status_code == 400


def test_client_supplied_id_rejected(client, auth):
    # Mass-assignment protection: server-generated fields cannot be set.
    resp = client.post(
        "/v1/todos", json={"title": "ok", "id": "attacker"}, headers=auth
    )
    assert resp.status_code == 400


def test_client_supplied_created_at_rejected(client, auth):
    resp = client.post(
        "/v1/todos",
        json={"title": "ok", "created_at": "1999-01-01T00:00:00Z"},
        headers=auth,
    )
    assert resp.status_code == 400


def test_malformed_json_rejected(client, auth):
    resp = client.post(
        "/v1/todos",
        content="{not json",
        headers={**auth, "Content-Type": "application/json"},
    )
    assert resp.status_code == 400


def test_limit_over_max_rejected(client):
    resp = client.get("/v1/todos", params={"limit": MAX_PAGE_SIZE + 1})
    assert resp.status_code == 400


def test_limit_zero_rejected(client):
    resp = client.get("/v1/todos", params={"limit": 0})
    assert resp.status_code == 400


def test_negative_offset_rejected(client):
    resp = client.get("/v1/todos", params={"offset": -1})
    assert resp.status_code == 400


def test_non_integer_limit_rejected(client):
    resp = client.get("/v1/todos", params={"limit": "abc"})
    assert resp.status_code == 400


def test_oversized_query_rejected(client):
    resp = client.get("/v1/todos/search", params={"q": "x" * 500})
    assert resp.status_code == 400


def test_invalid_completed_filter_rejected(client):
    resp = client.get("/v1/todos/search", params={"completed": "maybe"})
    assert resp.status_code == 400


def test_oversized_body_rejected(client, auth):
    big = "z" * (MAX_BODY_BYTES + 1024)
    resp = client.post("/v1/todos", json={"title": "ok", "description": big}, headers=auth)
    # Rejected as too large; nothing persisted.
    assert resp.status_code in (400, 413)
    assert client.get("/v1/todos").json()["total"] == 0


def test_injection_like_query_is_safe(client, auth):
    # A query full of SQL/markup metacharacters must be treated as literal text,
    # never altering behaviour — it simply matches nothing here.
    client.post("/v1/todos", json={"title": "normal task"}, headers=auth)
    resp = client.get(
        "/v1/todos/search", params={"q": "'; DROP TABLE todos; --<script>"}
    )
    assert resp.status_code == 200
    assert resp.json()["total"] == 0
    # Store still intact.
    assert client.get("/v1/todos").json()["total"] == 1
