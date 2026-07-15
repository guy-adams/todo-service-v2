"""click-based CLI that talks to the ToDo API over HTTP.

Configuration is read from the environment (never hard-coded):

* ``TODO_API_URL``   – base URL of the service (default ``http://127.0.0.1:8000``)
* ``TODO_API_TOKEN`` – bearer credential used for create/delete

The token is only ever sent in the ``Authorization`` header — never placed in a
URL — and is never printed by the CLI.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Optional

import click
import httpx

DEFAULT_BASE_URL = "http://127.0.0.1:8000"


def _base_url() -> str:
    return os.environ.get("TODO_API_URL", DEFAULT_BASE_URL).rstrip("/")


def _auth_headers() -> dict:
    token = os.environ.get("TODO_API_TOKEN", "").strip()
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}


def _client() -> httpx.Client:
    return httpx.Client(base_url=_base_url(), timeout=10.0)


def _emit(data) -> None:
    click.echo(json.dumps(data, indent=2, sort_keys=True))


def _fail(resp: httpx.Response) -> None:
    try:
        payload = resp.json()
    except Exception:  # pragma: no cover - non-JSON error body
        payload = {"error": "error", "message": resp.text or "request failed"}
    click.echo(json.dumps(payload, indent=2, sort_keys=True), err=True)
    sys.exit(1)


@click.group()
def cli() -> None:
    """Command-line client for the ToDo service."""


@cli.command()
@click.option("--title", required=True, help="Title of the ToDo (required).")
@click.option("--description", default=None, help="Optional description.")
@click.option("--completed", is_flag=True, default=False, help="Mark as completed.")
@click.option("--tag", "tags", multiple=True, help="Tag (repeatable).")
def add(title: str, description: Optional[str], completed: bool, tags) -> None:
    """Create a new ToDo item."""
    body = {"title": title, "completed": completed}
    if description is not None:
        body["description"] = description
    if tags:
        body["tags"] = list(tags)
    with _client() as client:
        resp = client.post("/v1/todos", json=body, headers=_auth_headers())
    if resp.status_code != 201:
        _fail(resp)
    _emit(resp.json())


@cli.command(name="list")
@click.option("--limit", type=int, default=None, help="Max items to return.")
@click.option("--offset", type=int, default=None, help="Items to skip.")
def list_cmd(limit: Optional[int], offset: Optional[int]) -> None:
    """List ToDo items (paginated, most-recent first)."""
    params = {}
    if limit is not None:
        params["limit"] = limit
    if offset is not None:
        params["offset"] = offset
    with _client() as client:
        resp = client.get("/v1/todos", params=params)
    if resp.status_code != 200:
        _fail(resp)
    _emit(resp.json())


@cli.command()
@click.option("--query", "-q", default=None, help="Free-text query.")
@click.option(
    "--completed",
    type=click.Choice(["true", "false"]),
    default=None,
    help="Filter by completion status.",
)
@click.option("--limit", type=int, default=None, help="Max items to return.")
@click.option("--offset", type=int, default=None, help="Items to skip.")
def search(
    query: Optional[str],
    completed: Optional[str],
    limit: Optional[int],
    offset: Optional[int],
) -> None:
    """Search ToDo items by text and/or completion status."""
    params = {}
    if query is not None:
        params["q"] = query
    if completed is not None:
        params["completed"] = completed
    if limit is not None:
        params["limit"] = limit
    if offset is not None:
        params["offset"] = offset
    with _client() as client:
        resp = client.get("/v1/todos/search", params=params)
    if resp.status_code != 200:
        _fail(resp)
    _emit(resp.json())


@cli.command()
@click.argument("todo_id")
def get(todo_id: str) -> None:
    """Fetch a single ToDo item by id."""
    with _client() as client:
        resp = client.get(f"/v1/todos/{todo_id}")
    if resp.status_code != 200:
        _fail(resp)
    _emit(resp.json())


@cli.command()
@click.argument("todo_id")
def delete(todo_id: str) -> None:
    """Delete a ToDo item by id."""
    with _client() as client:
        resp = client.delete(f"/v1/todos/{todo_id}", headers=_auth_headers())
    if resp.status_code == 204:
        click.echo(json.dumps({"deleted": todo_id}, indent=2))
        return
    _fail(resp)


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
