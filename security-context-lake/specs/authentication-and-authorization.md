# Authentication & Authorization Specification

## Purpose
Inherited **security floor** for controlling access to state-changing operations.

## Requirements

### Requirement: Authenticated write operations
The system SHALL require authentication for all state-changing operations (create, update,
delete). Read-only health checks MAY be unauthenticated.

> Severity guidance: ANY state-changing endpoint reachable without valid credentials is
> **critical** — there is no minor form of this violation.

#### Scenario: Unauthenticated write is rejected
- **WHEN** a client attempts a create or delete without valid credentials
- **THEN** the system returns `401 Unauthorized` and performs no state change

### Requirement: Credentials are never hard-coded
The system SHALL source any credentials, API keys, or tokens from configuration
(environment/secret store) and SHALL NOT commit them to source control.

### Requirement: Authorization is enforced server-side
The system SHALL enforce authorization on the server for every protected operation and
SHALL NOT rely on the client to restrict access.

### Requirement: No credential leakage
The system SHALL NOT include credentials or tokens in URLs, logs, or error responses.

> Severity guidance: a credential or token appearing in any log, URL, or response is
> **critical**; logging metadata *about* an auth failure without the credential value
> is acceptable and not a violation.
