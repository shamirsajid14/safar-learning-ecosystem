# API contract notes

The source of truth is the live OpenAPI schema at `/docs` (and `/openapi.json`) once the API is running. This file holds notes that don't fit in OpenAPI: auth flow, idempotency semantics, error conventions.

## Idempotency

`POST /events/batch` de-duplicates on client-generated `event_id`. Re-sending the same batch (e.g. after a retry) must be safe.

Each event must identify an existing activity run for the supplied session, child, and activity. A missing run or mismatch returns `invalid_run_context` with the event ID in `rejected_events`. Other valid events in the batch can still be accepted.

`POST /sessions` and `POST /activity-runs` accept an optional `Idempotency-Key` header of 1–255 characters. Make a fresh random key for each new start and keep the key and request body together until the response arrives. A retry with the same authorized caller, endpoint, key, and validated payload returns HTTP 201 with the original resource ID and its current representation. Reusing the key with a different validated payload returns HTTP 409. Each request without a key creates a separate resource. Authorization is checked on every request. The key is retained with the resource, so deleting the resource also removes the retry record.

## Auth (stubbed until Phase 2)

JWT with roles `guardian`, `teacher`, `therapist`, `admin`.
