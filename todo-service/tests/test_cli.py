"""Tests for the companion click CLI.

The CLI is exercised end-to-end against an in-process ASGI instance of the API
(via httpx's ASGI transport), so no network socket is required. This proves the
CLI talks to the API over HTTP and drives the same operations.
"""

from __future__ import annotations

import json

import pytest
from click.testing import CliRunner
from fastapi.testclient import TestClient

from cli import todo_cli
from src.app import create_app
from src.config import Settings

TOKEN = "cli-test-token"


@pytest.fixture()
def wired(monkeypatch):
    # One shared in-process app instance drives the CLI over ASGI. Starlette's
    # TestClient is a sync httpx.Client subclass, so the CLI's synchronous
    # `with _client() as client: client.post(...)` calls work unchanged.
    app = create_app(settings=Settings(api_token=TOKEN))

    def _client():
        return TestClient(app)

    monkeypatch.setattr(todo_cli, "_client", _client)
    monkeypatch.setenv("TODO_API_TOKEN", TOKEN)
    return CliRunner()


def test_cli_add_then_list(wired):
    runner = wired
    add = runner.invoke(todo_cli.cli, ["add", "--title", "Buy milk", "--tag", "shop"])
    assert add.exit_code == 0, add.output
    created = json.loads(add.output)
    assert created["title"] == "Buy milk"

    listed = runner.invoke(todo_cli.cli, ["list"])
    assert listed.exit_code == 0, listed.output
    payload = json.loads(listed.output)
    ids = [item["id"] for item in payload["items"]]
    assert created["id"] in ids


def test_cli_search(wired):
    runner = wired
    runner.invoke(todo_cli.cli, ["add", "--title", "Buy milk"])
    runner.invoke(todo_cli.cli, ["add", "--title", "Walk dog"])
    res = runner.invoke(todo_cli.cli, ["search", "-q", "milk"])
    assert res.exit_code == 0, res.output
    payload = json.loads(res.output)
    assert payload["total"] == 1
    assert payload["items"][0]["title"] == "Buy milk"


def test_cli_get(wired):
    runner = wired
    add = runner.invoke(todo_cli.cli, ["add", "--title", "Fetch me"])
    todo_id = json.loads(add.output)["id"]
    res = runner.invoke(todo_cli.cli, ["get", todo_id])
    assert res.exit_code == 0
    assert json.loads(res.output)["id"] == todo_id


def test_cli_delete(wired):
    runner = wired
    add = runner.invoke(todo_cli.cli, ["add", "--title", "Delete me"])
    todo_id = json.loads(add.output)["id"]
    res = runner.invoke(todo_cli.cli, ["delete", todo_id])
    assert res.exit_code == 0
    assert json.loads(res.output)["deleted"] == todo_id
    # Gone.
    after = runner.invoke(todo_cli.cli, ["get", todo_id])
    assert after.exit_code == 1


def test_cli_add_without_token_is_rejected(wired, monkeypatch):
    runner = wired
    monkeypatch.delenv("TODO_API_TOKEN", raising=False)
    res = runner.invoke(todo_cli.cli, ["add", "--title", "no auth"])
    # Server rejects with 401; CLI exits non-zero and surfaces the error envelope.
    assert res.exit_code == 1
