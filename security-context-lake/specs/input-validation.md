# Input Validation Specification

## Purpose
Inherited **security floor**. These requirements are a minimum; a product spec may make
them stricter but SHALL NOT relax them.

## Requirements

### Requirement: Validate and reject untrusted input
The system SHALL validate every request payload and parameter against a strict schema
(types, required fields, allowed values) and SHALL reject invalid input with `400 Bad
Request` before any processing.

#### Scenario: Malformed body rejected
- **WHEN** a client sends a body that violates the schema (missing field, wrong type)
- **THEN** the system returns `400` with a safe error message and performs no state change

### Requirement: Enforce size and length limits
The system SHALL enforce maximum lengths on string fields and a maximum request body size,
and SHALL reject anything exceeding those limits.

> Severity guidance: a field or endpoint with NO enforced bound at all is **major**
> (the request body cap missing entirely is **critical**); a bound that is enforced but
> slightly off the documented value (e.g. a 60-char limit accepting up to 65) is
> **minor**; accepting more than roughly double the documented limit is **major**.

#### Scenario: Oversized field rejected
- **WHEN** a client submits a field longer than the documented maximum
- **THEN** the system rejects the request with `400` and does not persist the value

### Requirement: Prevent injection
The system SHALL treat all input as untrusted and SHALL use parameterised queries / safe
APIs so that input cannot alter query structure, shell commands, or output markup.

### Requirement: Reject unknown fields safely
The system SHALL ignore or reject unexpected fields rather than blindly persisting them,
to prevent mass-assignment style vulnerabilities.
