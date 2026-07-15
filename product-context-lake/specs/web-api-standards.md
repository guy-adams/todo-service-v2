# Web API Standards Specification

## Purpose
Baseline requirements for any product that exposes a web service. These requirements
are **inherited** by every product built in this organisation. A product spec may make
them more specific, but should not contradict them.

## Requirements

### Requirement: RESTful HTTP interface
The system SHALL expose its functionality as a RESTful HTTP API using resource-oriented
URLs and the correct HTTP verbs (GET for reads, POST to create, PUT/PATCH to update,
DELETE to remove).

#### Scenario: Correct verb per operation
- **WHEN** a client creates a new resource
- **THEN** the endpoint uses `POST` and returns `201 Created` with the created resource body

#### Scenario: Read is safe and idempotent
- **WHEN** a client issues a `GET` to a collection or item
- **THEN** the request has no side effects and returns `200 OK` with a JSON body

### Requirement: Meaningful status codes
The system SHALL return HTTP status codes that accurately reflect the outcome: `2xx` for
success, `400` for malformed requests, `404` for missing resources, `409` for conflicts,
and `5xx` only for genuine server faults.

#### Scenario: Missing resource
- **WHEN** a client requests an item that does not exist
- **THEN** the system returns `404 Not Found` with a JSON error body, not a `5xx`

### Requirement: JSON request and response bodies
The system SHALL accept and return `application/json` and SHALL set the `Content-Type`
header accordingly.

### Requirement: Machine-readable API description
The system SHALL publish an OpenAPI (Swagger) description of its endpoints, served from a
stable path (e.g. `/openapi.json` and interactive docs at `/docs`).

#### Scenario: OpenAPI available
- **WHEN** a client requests the OpenAPI document
- **THEN** the system returns a valid OpenAPI 3.x document describing every public endpoint

### Requirement: Consistent error envelope
The system SHALL return errors in a consistent JSON shape containing at least a stable
`error` code and a human-readable `message`, and SHALL NOT leak stack traces or internal
details to clients.

### Requirement: Pagination for collections
The system SHALL paginate list/collection endpoints and SHALL document the pagination
parameters (e.g. `limit` and `offset`) with sane defaults and an enforced maximum page size.
