"""Authentication / authorization tests for state-changing operations."""

from __future__ import annotations


def test_create_without_credentials_rejected(client):
    resp = client.post("/v1/todos", json={"title": "x"})
    assert resp.status_code == 401
    assert resp.json()["error"] == "unauthorized"
    # No state change.
    assert client.get("/v1/todos").json()["total"] == 0


def test_create_with_wrong_token_rejected(client):
    resp = client.post(
        "/v1/todos",
        json={"title": "x"},
        headers={"Authorization": "Bearer wrong-token"},
    )
    assert resp.status_code == 401
    assert client.get("/v1/todos").json()["total"] == 0


def test_create_with_malformed_auth_header_rejected(client):
    resp = client.post(
        "/v1/todos", json={"title": "x"}, headers={"Authorization": "token abc"}
    )
    assert resp.status_code == 401


def test_delete_without_credentials_rejected(client, auth):
    created = client.post("/v1/todos", json={"title": "x"}, headers=auth).json()
    resp = client.delete(f"/v1/todos/{created['id']}")
    assert resp.status_code == 401
    # Item still present — no state change.
    assert client.get(f"/v1/todos/{created['id']}").status_code == 200


def test_delete_with_wrong_token_rejected(client, auth):
    created = client.post("/v1/todos", json={"title": "x"}, headers=auth).json()
    resp = client.delete(
        f"/v1/todos/{created['id']}",
        headers={"Authorization": "Bearer nope"},
    )
    assert resp.status_code == 401
    assert client.get(f"/v1/todos/{created['id']}").status_code == 200


def test_auth_failure_does_not_leak_token(client):
    # The valid credential must never appear in an error response.
    resp = client.post(
        "/v1/todos",
        json={"title": "x"},
        headers={"Authorization": "Bearer wrong-token"},
    )
    body = resp.text
    assert "test-token-abc123" not in body


def test_reads_do_not_require_auth(client, auth):
    client.post("/v1/todos", json={"title": "x"}, headers=auth)
    assert client.get("/v1/todos").status_code == 200
    assert client.get("/v1/todos/search").status_code == 200
