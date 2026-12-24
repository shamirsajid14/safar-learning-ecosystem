# Safar backend staging and rollback (S18)

The release lead runs these steps from the repository root. Use synthetic
data only. The local rehearsal does not publish an image or deploy to a cloud
account. A real staging release requires its own approval and evidence.

## Local verification

Use Python 3.12, Docker with Linux containers (tested on amd64), Compose v2+
with `--wait`, and Trivy. Start with a clean checkout.

```sh
docker build --pull -t safar-i5:review backend
docker image inspect --format '{{.Id}} {{.Config.User}}' safar-i5:review
docker image history --no-trunc safar-i5:review
docker run --rm --network none safar-i5:review python -m alembic heads
trivy image --scanners vuln,secret --severity HIGH,CRITICAL --exit-code 1 safar-i5:review
python deploy/rehearse.py safar-i5:review
```

The build pins the Python base by digest, requires patched Alpine packages
and installs only wheels whose hashes match Intern 3's runtime lock. Review
the resolved OS versions and scan each new build. Deploy the tested digest
rather than rebuilding a tag. Keep the lock synchronized with S19. The
optional speech extra is outside this API image.

The rehearsal creates a randomized private network, ephemeral PostgreSQL 16
and MinIO, synthetic passwords, a short-lived local certificate and two DB
roles. It publishes no ports. It exercises Compose migration, invalid JWT
rejection, non-root API health, database TLS, object write/read/removal,
the daily job, restart and replacement with a deliberately unhealthy image.
It restores the original image and checks the original storage marker.
The local MinIO administrator is confined to this disposable exercise.
Temporary resources are removed on exit. If interrupted, identify resources
by the exact `safar-test-<random>` project and remove only those fixtures.

## Provision isolated staging

- Use a dedicated network and separate DB, bucket, encryption keys and
  identities. Do not route production clients or copy live data. Restrict
  ingress to a TLS proxy forwarding to `api:8000` on this network. Allow only
  approved dashboard HTTPS origins. No service publishes a host port.
  Keep the DB, object storage and all management consoles private.
- Provision valid certificates for the DNS names used by both clients.
  The mounted public CA bundle must be readable by UID 10001. Require
  encrypted PostgreSQL connections server-side. Do not override verify-full
  in a connection URI. Verify storage TLS, blocked anonymous access,
  encryption at rest, backups and bucket version/lifecycle policy separately.
- Give a dedicated migration role schema DDL and ownership of migrated
  objects. The API role needs schema usage, application DML, required
  sequence privileges and read-only access to alembic_version. Deny schema
  creation, role administration and superuser rights. Set default grants for
  future tables and recheck permissions after migrations.
- Use a bucket-scoped service identity for the variables named
  `MINIO_ROOT_USER` and `MINIO_ROOT_PASSWORD`. Current startup calls
  CreateBucket even on an existing bucket. Validate the provider's response
  and scope that permission to this bucket. Allow object put, get, head and
  deletion plus scoped list for S09 and absence checks. Include the synthetic
  `staging-probe/` prefix. If bucket creation cannot be safely scoped, stop
  the release and coordinate a storage adapter change with Intern 1.
- Have the secret manager inject two temporary, owner-only env files
  outside the checkout. Never pass secrets as build arguments, print resolved
  Compose config, or include environment dumps in reports. Docker operators
  can inspect runtime environment variables. Restrict daemon access.

| Operator environment variable | Value |
| --- | --- |
| SAFAR_IMAGE | Approved registry reference including `@sha256:<digest>` |
| SAFAR_NETWORK | Existing private network dedicated to this staging environment |
| SAFAR_CA_FILE | Absolute path to a trusted CA PEM bundle |
| SAFAR_MIGRATION_ENV | Absolute path to file containing only the migration DATABASE_URL |
| SAFAR_RUNTIME_ENV | Absolute path to the separate API env file |

Supply DATABASE_URL using the `postgresql+psycopg` driver and DNS hostname.
The runtime file also requires MINIO_ENDPOINT (host and optional port),
MINIO_BUCKET, MINIO_ROOT_USER, MINIO_ROOT_PASSWORD, a unique random JWT_SECRET
of at least 32 characters, CORS_ORIGINS and TOKEN_TTL_HOURS=1. Use Intern 2's
approved limits on the combined build. Proxy headers are disabled by default.
Verify the deployment's trusted proxy configuration with Intern 2 before
testing client-specific limits. Tutor and destructive privacy jobs remain off.

## Promote and verify

Record the candidate and previous image digests, matching deployment files,
current and target Alembic revisions, backup ID and rollback compatibility.
Require exactly one reviewed head on the combined branch. Coordinate any
parallel migration heads before deployment. Verify the backup is restorable.

```sh
docker compose -f deploy/compose.staging.yml config --quiet
docker compose -f deploy/compose.staging.yml run --rm migrate python -m alembic heads
docker compose -f deploy/compose.staging.yml run --rm migrate python -m alembic current
docker compose -f deploy/compose.staging.yml run --rm migrate
docker compose -f deploy/compose.staging.yml up -d --wait --wait-timeout 90 api
docker compose -f deploy/compose.staging.yml exec -T api python -m staging_ops smoke
```

Serialize releases. Run the migration once per release, never during API
startup. The image health check uses `GET /health`. Check the same endpoint
through HTTPS ingress and require HTTP 200 and `{"status":"ok"}`. Compare the
smoke command's revision to the approved head. It independently checks a
TLS DB connection, access to the children table and private object storage.
Repeat after an API restart. Hold traffic if any step fails.

Schedule the following command once daily at 02:00 UTC using one external
scheduler with overlap disabled. The wrapper holds a PostgreSQL advisory
lock across the job's commits. Alert on nonzero exit or missing completion.
Investigate failures before rerunning the idempotent job.

```sh
docker compose -f deploy/compose.staging.yml run --rm daily
```

## Roll back

1. Stop new traffic and scheduled work. Keep redacted diagnostics and record
   the failing digest and schema. Never retry a partial migration blindly.
2. If the schema is backward compatible, restore the previous deployment
   files and SAFAR_IMAGE digest. Run the API start and smoke commands above
   again, without rerunning migration. Confirm HTTPS health, existing
   synthetic data, storage access and the expected schema before resuming.
3. If schema or data changes are incompatible, keep traffic stopped. Use an
   approved forward repair or restore the verified snapshot into isolation.
   Reconcile subsequent writes, deletion records and storage versions before
   cutover. Obtain independent verification that removed data stays
   inaccessible. Never automate a destructive downgrade on startup failure.
