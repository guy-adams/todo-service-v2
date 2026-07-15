# ToDo Service Specification

## Purpose
A small microservice that manages ToDo items. It provides a versioned REST API and a
companion command-line client for testing. This is the **product-specific** spec; it is
composed with the Product and Security Context Lakes to form the unified spec that is
actually implemented.

## Recommended stack
> This tier may specialise baseline choices. Implement with **Python 3.11+**, **FastAPI**
> + **uvicorn** for the API, a **click**-based CLI (`todo-service/cli`) that talks to the
> API over HTTP, and **pytest** for tests. Persistence may be an in-process store or SQLite;
> it MUST survive for the lifetime of the running service and be isolated per test.

## Requirements

### Requirement: ToDo data model
The system SHALL represent a ToDo item with at least: `id` (server-generated, stable),
`title` (required, non-empty string), `description` (optional string), `completed`
(boolean, default `false`), `tags` (optional list of strings), and `created_at`
(server-generated timestamp).

#### Scenario: Server assigns identity and timestamp
- **WHEN** a client creates an item without an `id` or `created_at`
- **THEN** the system assigns both and returns them in the response

### Requirement: Add a ToDo
The system SHALL provide `POST /v1/todos` to create a ToDo item, returning `201 Created`
with the created item including its `id`.

#### Scenario: Create with title only
- **WHEN** a client posts `{"title": "Buy milk"}`
- **THEN** the system returns `201` with `completed=false` and a generated `id`

#### Scenario: Reject empty title
- **WHEN** a client posts an item with a missing or empty `title`
- **THEN** the system returns `400` and creates nothing

### Requirement: List ToDos
The system SHALL provide `GET /v1/todos` to list items, paginated with `limit` and
`offset`, returning items and enough information to page through the full set.

#### Scenario: Default listing
- **WHEN** a client lists with no parameters
- **THEN** the system returns up to the default page size, most-recent first

### Requirement: Search ToDos
The system SHALL provide search over ToDos by a free-text query matching `title`,
`description`, or `tags`, and SHALL support filtering by `completed` status.

#### Scenario: Text query
- **WHEN** a client searches for `q=milk`
- **THEN** only items whose title/description/tags contain "milk" (case-insensitive) are returned

#### Scenario: Filter by status
- **WHEN** a client searches with `completed=true`
- **THEN** only completed items are returned

### Requirement: Get a single ToDo
The system SHALL provide `GET /v1/todos/{id}`, returning the item or `404` if it does not exist.

### Requirement: Delete a ToDo
The system SHALL provide `DELETE /v1/todos/{id}`, returning `204 No Content` on success and
`404` if the item does not exist.

#### Scenario: Delete is reflected in listing
- **WHEN** a client deletes an existing item and then lists
- **THEN** the deleted item no longer appears

### Requirement: Companion CLI
The system SHALL provide a CLI (`todo-service/cli`) that connects to the API over HTTP and
supports the same operations: `add`, `list`, `search`, `get`, and `delete`. The CLI SHALL
read the API base URL (and any credential) from configuration/environment with a local
default.

#### Scenario: CLI add then list
- **WHEN** a user runs the CLI `add` command followed by `list`
- **THEN** the newly added item appears in the CLI's list output

### Requirement: OpenAPI documentation
The system SHALL serve an OpenAPI description and interactive docs describing every `/v1`
endpoint (satisfies the inherited Web API Standards requirement concretely for this service).
