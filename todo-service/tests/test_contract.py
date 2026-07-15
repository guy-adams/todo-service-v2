"""Backwards-compatibility / contract tests.

These assert the *public shape* and *status codes* of every endpoint so that
future changes cannot silently break clients (including the companion CLI).
"""

from __future__ import annotations

TODO_FIELDS = {"id", "title", "description", "completed", "tags", "created_at"}
LIST_FIELDS = {"items", "total", "limit", "offset"}
ERROR_FIELDS = {"error", "message"}


def _make(client, auth, **fields):
    body = {"title": "contract"}
    body.update(fields)
    return client.post("/v1/todos", json=body, headers=auth)


# --- Response shapes -------------------------------------------------------


def test_todo_shape(client, auth):
    data = _make(client, auth, description="d", tags=["a"]).json()
    assert set(data.keys()) == TODO_FIELDS
    assert isinstance(data["id"], str)
    assert isinstance(data["title"], str)
    assert isinstance(data["completed"], bool)
    assert isinstance(data["tags"], list)
    assert isinstance(data["created_at"], str)
    # description is nullable string.
    assert data["description"] is None or isinstance(data["description"], str)


def test_list_shape(client, auth):
    _make(client, auth)
    data = client.get("/v1/todos").json()
    assert set(data.keys()) == LIST_FIELDS
    assert isinstance(data["items"], list)
    assert isinstance(data["total"], int)
    assert isinstance(data["limit"], int)
    assert isinstance(data["offset"], int)
    assert set(data["items"][0].keys()) == TODO_FIELDS


def test_search_shape(client, auth):
    _make(client, auth)
    data = client.get("/v1/todos/search", params={"q": "contract"}).json()
    assert set(data.keys()) == LIST_FIELDS


def test_error_envelope_shape(client):
    data = client.get("/v1/todos/missing").json()
    assert set(data.keys()) == ERROR_FIELDS
    assert isinstance(data["error"], str)
    assert isinstance(data["message"], str)


# --- Status codes & headers ------------------------------------------------


def test_create_status_and_content_type(client, auth):
    resp = _make(client, auth)
    assert resp.status_code == 201
    assert resp.headers["content-type"].startswith("application/json")


def test_get_collection_status_and_content_type(client):
    resp = client.get("/v1/todos")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")


def test_delete_status_and_no_body(client, auth):
    created = _make(client, auth).json()
    resp = client.delete(f"/v1/todos/{created['id']}", headers=auth)
    assert resp.status_code == 204
    assert resp.content == b""


def test_not_found_is_404_not_5xx(client):
    resp = client.get("/v1/todos/absent")
    assert resp.status_code == 404
    assert resp.headers["content-type"].startswith("application/json")


def test_unauthorized_is_401(client):
    assert client.post("/v1/todos", json={"title": "x"}).status_code == 401


def test_bad_request_is_400(client, auth):
    assert client.post("/v1/todos", json={}, headers=auth).status_code == 400


# --- OpenAPI ---------------------------------------------------------------


def test_openapi_document_valid_and_complete(client):
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    doc = resp.json()
    assert doc["openapi"].startswith("3.")
    paths = doc["paths"]
    assert "/v1/todos" in paths
    assert "/v1/todos/{todo_id}" in paths
    assert "/v1/todos/search" in paths
    # Verbs present per resource.
    assert "post" in paths["/v1/todos"]
    assert "get" in paths["/v1/todos"]
    assert "get" in paths["/v1/todos/{todo_id}"]
    assert "delete" in paths["/v1/todos/{todo_id}"]


def test_interactive_docs_available(client):
    resp = client.get("/docs")
    assert resp.status_code == 200
