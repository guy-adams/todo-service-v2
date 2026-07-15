"""Success-path tests for every endpoint (CRUD, list, search)."""

from __future__ import annotations


def _create(client, auth, **fields):
    body = {"title": "Buy milk"}
    body.update(fields)
    return client.post("/v1/todos", json=body, headers=auth)


def test_create_with_title_only(client, auth):
    resp = _create(client, auth)
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Buy milk"
    assert data["completed"] is False
    assert data["id"]
    assert data["created_at"]
    assert data["tags"] == []


def test_server_assigns_identity_and_timestamp(client, auth):
    # Client provides no id/created_at; server must assign both.
    resp = _create(client, auth)
    data = resp.json()
    assert isinstance(data["id"], str) and len(data["id"]) > 0
    assert isinstance(data["created_at"], str) and len(data["created_at"]) > 0


def test_create_full_item(client, auth):
    resp = _create(
        client,
        auth,
        title="Ship release",
        description="cut the 1.0 tag",
        completed=True,
        tags=["work", "urgent"],
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["description"] == "cut the 1.0 tag"
    assert data["completed"] is True
    assert data["tags"] == ["work", "urgent"]


def test_get_existing(client, auth):
    created = _create(client, auth).json()
    resp = client.get(f"/v1/todos/{created['id']}")
    assert resp.status_code == 200
    assert resp.json()["id"] == created["id"]


def test_get_missing_returns_404(client):
    resp = client.get("/v1/todos/does-not-exist")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"] == "not_found"
    assert "message" in body


def test_list_default_most_recent_first(client, auth):
    first = _create(client, auth, title="first").json()
    second = _create(client, auth, title="second").json()
    resp = client.get("/v1/todos")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 2
    # Most-recent first.
    assert data["items"][0]["id"] == second["id"]
    assert data["items"][1]["id"] == first["id"]


def test_list_pagination(client, auth):
    for i in range(5):
        _create(client, auth, title=f"item-{i}")
    resp = client.get("/v1/todos", params={"limit": 2, "offset": 0})
    data = resp.json()
    assert data["total"] == 5
    assert len(data["items"]) == 2
    assert data["limit"] == 2
    assert data["offset"] == 0

    resp2 = client.get("/v1/todos", params={"limit": 2, "offset": 4})
    assert len(resp2.json()["items"]) == 1


def test_search_text_query(client, auth):
    _create(client, auth, title="Buy milk")
    _create(client, auth, title="Walk the dog", description="around the block")
    resp = client.get("/v1/todos/search", params={"q": "milk"})
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["title"] == "Buy milk"


def test_search_is_case_insensitive_across_fields(client, auth):
    _create(client, auth, title="Groceries", description="MILK and eggs")
    _create(client, auth, title="Chores", tags=["MILKrun"])
    resp = client.get("/v1/todos/search", params={"q": "milk"})
    assert resp.json()["total"] == 2


def test_search_filter_by_status(client, auth):
    _create(client, auth, title="done", completed=True)
    _create(client, auth, title="todo", completed=False)
    resp = client.get("/v1/todos/search", params={"completed": "true"})
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["completed"] is True


def test_search_combined_query_and_status(client, auth):
    _create(client, auth, title="milk done", completed=True)
    _create(client, auth, title="milk todo", completed=False)
    resp = client.get(
        "/v1/todos/search", params={"q": "milk", "completed": "false"}
    )
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["title"] == "milk todo"


def test_delete_then_absent_from_listing(client, auth):
    created = _create(client, auth).json()
    resp = client.delete(f"/v1/todos/{created['id']}", headers=auth)
    assert resp.status_code == 204
    assert resp.content == b""

    listing = client.get("/v1/todos").json()
    assert all(item["id"] != created["id"] for item in listing["items"])
    assert client.get(f"/v1/todos/{created['id']}").status_code == 404


def test_delete_missing_returns_404(client, auth):
    resp = client.delete("/v1/todos/nope", headers=auth)
    assert resp.status_code == 404
    assert resp.json()["error"] == "not_found"


def test_health_unauthenticated(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
