# Guardian deletion (S17)

## Local synthetic rehearsal

Use an isolated Python 3.12 backend with PostgreSQL 16, a private test MinIO
bucket and fictional accounts. Never point the worker at real children.
Set `ENV=development` and `PRIVACY_DELETION_ENABLED=true` in the API and
worker environments. The worker and new requests are disabled by default
and always disabled outside development. Set the database and MinIO values
explicitly for both processes.

1. From `backend/` run `alembic upgrade head`, `alembic check` and
   `python -m pytest tests/test_deletion_requests.py -q -rs`.
2. Start the API with `python -m uvicorn app.main:app`. From `app/` run
   `flutter run --dart-define=PRIVACY_DELETION=true` in debug mode, using
   the usual API base URL. For the signed-in web flow use the same flag with
   the Chrome target. The flag has no effect in release builds.
3. As the guardian, leave child play, open Settings and choose Privacy and
   deletion. For a new or empty family use the link below onboarding.
   Select one child or the account, verify the names and dates of birth,
   confirm the scope, request a code, enter it and submit.
4. Run `python -m app.jobs.process_deletions` from `backend/` for one pass.
   Repeat after restoring storage or restarting the worker. Check status in
   the app. The submitting device can check account completion from sign-in
   once the user's session ends.
5. Run `flutter test --dart-define=PRIVACY_DELETION=true test/privacy_test.dart test/event_queue_test.dart`.
   Verify the second child still has their play data. Also test a second
   device reconnecting with buffered events.

### S09 integration

If the final temporary-object inventory or cleanup fails, the request stays
in processing even after individual object removal succeeds. Rerun the
deletion worker after storage recovers to verify the sweep and finish.

The combined branch includes the S09 exports. If they are unavailable the
worker records a retryable failure for requests with children.
**Do not submit against an account you need to use again.**
Access is blocked when the request is accepted, even if storage is offline.

With S09 integrated, run `test_s09_combined_storage_outage` in
`tests/test_deletion_requests.py` against real disposable MinIO. It must run
without skipping. It interrupts deletion of a synthetic finalized clip,
checks durable markers, retries in another transaction, checks HEAD and
verifies the sibling clip survives. The other outage test supplies the
documented report interface and is independent of storage.

## Data and recovery

| Stage | Handling |
| --- | --- |
| Accept | Require authenticated guardian, current OTP and an exact target list. Serialize with onboarding. Revoke grants and consents, block child access and reject event replay. |
| Process | Lock a request with SKIP LOCKED, serialize by owner and lock children in UUID order. S09 acquires its own media lock. The worker owns the transaction. |
| Retry | Invoke `app.media.purge_child_all_media` on each target, then `retry_media_cleanup(db, child_id=...)` on later incomplete passes. Commit markers for the whole family. Keep every child and media row until all reports confirm completion. Unexpected transaction failures roll back to the last durable state. |
| Child | Delete media only after confirmation. Remove child access rows and use database cascades for speech, consents, assignments, grants, classes' membership, activities, sessions, events, scores, plans, goals, notes, tutor turns, signals, flags, rechecks and notices. Preserve other children, accounts and shared classes. |
| Account | Additionally remove login, refresh sessions, OTP rows, access history, unshared submitted schools and guardian. Shared schools lose the submitter link. Scrub owner and child IDs from receipts. |
| Device | Clear affected pending and parked events plus saved sessions, runs and retries. Clear onboarding details for account requests. Check history before sync while signed in. An unreachable or already signed-out device cannot be remotely erased by this workflow. |
| Audit | Keep request state, scope, attempt count, timestamps and a hashed random receipt. Child requests retain the owner and child UUIDs for authenticated history and device reconciliation until account deletion. No media keys or transcripts in receipts. |

One invocation processes up to 100 requests. Schedule repeated invocations
only in the isolated rehearsal. A failed pass exits nonzero. Inspect counts,
restore the dependency, then rerun. Do not clear retry markers manually.
To pause, disable new submissions and stop the worker. The migration refuses
downgrade with receipts present. Downgrade an empty rehearsal database only.
Database rollback cannot restore deleted objects.

## Release decisions

The proposed flow is guardian verification followed by worker processing.
There is no administrator approval queue. Before release, the owner and
privacy reviewer must approve who may authorize deletion, audit and
safeguarding exceptions, receipt expiry, backup retention, multi-device
erasure and the public web request path. The current completion receipt
covers live systems only. It cannot certify backup expiry.

Keep restored backups isolated. Obtain a deletion ledger newer than the
snapshot, reapply deletions including stored versions, check that affected
logins, children, recordings and queued events remain inaccessible, then
record independent verification before allowing traffic. A durable external
ledger, versioned-storage evidence and a restore rehearsal are outstanding.
