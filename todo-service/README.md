# ToDo Service

A small microservice that manages ToDo items through a versioned REST API
(`FastAPI` + `uvicorn`) and a companion `click`-based command-line client that
talks to the API over HTTP. Built with spec-driven development against
`build/unified-spec.md`.

## Features

- **REST API** under `/v1/todos` using correct HTTP verbs and status codes.
- **Endpoints:** create, list (paginated), search (text + status filter),
  get-by-id, delete.
- **OpenAPI docs** at `/openapi.json` and interactive docs at `/docs`.
- **Authentication** (Bearer token) required for all state-changing operations
  (`POST`, `DELETE`); reads and the `/health` check are unauthenticated.
- **Strict input validation** with a consistent, safe error envelope
  (`{"error", "message"}`) — no stack traces or internal details leak to
  clients.
- **In-process persistence** that lives for the lifetime of the service and is
  isolated per test (each test builds its own app).

## Layout

```
todo-service/
├── src/            # FastAPI application
│   ├── app.py      # app factory + routes + body-size middleware
│   ├── config.py   # env-sourced settings & documented limits
│   ├── models.py   # Pydantic request/response models
│   ├── store.py    # in-process, injection-safe store
│   ├── security.py # server-side bearer-token auth
│   ├── errors.py   # safe error envelope handlers
│   └── main.py     # uvicorn entry point
├── cli/            # click CLI client (add/list/search/get/delete)
├── tests/          # pytest suite (success, validation, auth, contract, CLI)
└── requirements.txt
```

## Configuration

All configuration comes from the environment — **no credentials are ever
hard-coded**:

| Variable          | Used by      | Default                   | Purpose                              |
| ----------------- | ------------ | ------------------------- | ------------------------------------ |
| `TODO_API_TOKEN`  | service, CLI | random per-process        | Bearer token for create/delete       |
| `TODO_API_URL`    | CLI          | `http://127.0.0.1:8000`   | Base URL of the API                  |
| `TODO_HOST`       | service      | `127.0.0.1`               | Bind host                            |
| `TODO_PORT`       | service      | `8000`                    | Bind port                            |

> If `TODO_API_TOKEN` is unset the service generates a strong random token for
> that process only (writes are then impossible until you set a known token) —
> so always export the same token for the service and the CLI.

## Documented limits

| Field / parameter | Limit                    |
| ----------------- | ------------------------ |
| `title`           | 1–200 chars (required)   |
| `description`     | ≤ 2 000 chars            |
| `tags`            | ≤ 20 tags, ≤ 50 chars ea |
| search `q`        | ≤ 200 chars              |
| request body      | ≤ 64 KiB                 |
| pagination `limit`| default 20, max 100      |
| pagination `offset`| ≥ 0                     |

Unknown fields and client-supplied `id` / `created_at` are rejected (400) to
prevent mass-assignment.

## Compatibility

Pins in `requirements.txt` are the newest stable releases that ship prebuilt
wheels for **CPython 3.14** (the CI interpreter); a clean
`pip install --only-binary=:all: -r requirements.txt` requires no source builds.

See the top-level task instructions for exact run commands, also reproduced
below.

## How to run

```bash
cd todo-service
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export TODO_API_TOKEN="change-me-to-a-secret"
uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Run the tests:

```bash
cd todo-service
source .venv/bin/activate
python -m pytest
```

Example CLI usage (in another shell with the same `TODO_API_TOKEN`):

```bash
export TODO_API_TOKEN="change-me-to-a-secret"
export TODO_API_URL="http://127.0.0.1:8000"
python -m cli add --title "Buy milk" --tag shop
python -m cli list
python -m cli search -q milk
python -m cli delete <id>
```
