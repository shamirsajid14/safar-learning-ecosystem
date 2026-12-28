"""Run inside the staging image. Never print configuration or object contents."""

import sys
from uuid import uuid4

from app.db import SessionLocal, engine
from app.jobs.transition_media import require_transition_complete
from app.jobs import daily
from app.storage import (
    delete_object_quietly,
    head_object_size,
    put_object_bytes,
    read_object_bytes,
)
from sqlalchemy import text


def smoke() -> None:
    with engine.connect() as db:
        if not db.scalar(
            text("SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()")
        ):
            raise RuntimeError("Database connection is not encrypted")
        if db.scalar(
            text("SELECT has_schema_privilege(current_user, 'public', 'CREATE')")
        ):
            raise RuntimeError("API role must not own the schema or have CREATE")
        revision = db.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one()
        db.execute(text("SELECT 1 FROM children LIMIT 0"))
        print("Database ready at revision", revision)

    with SessionLocal() as session:
        require_transition_complete(session)

    key = "staging-probe/" + uuid4().hex
    payload = b"synthetic storage check"
    try:
        put_object_bytes(key, payload, "application/octet-stream")
        if read_object_bytes(key) != payload:
            raise RuntimeError("Storage round trip failed")
    finally:
        delete_object_quietly(key)
    if head_object_size(key) is not None:
        raise RuntimeError("Probe object still exists")
    print("Storage write, read and removal verified")


def run_daily() -> None:
    # Hold a transaction-level lock on a separate connection across the job's commits.
    with engine.begin() as db:
        if not db.scalar(text("SELECT pg_try_advisory_xact_lock(729605170018)")):
            raise SystemExit("Another daily job holds the lock")
        daily.main()


if __name__ == "__main__":
    if sys.argv[1:] == ["smoke"]:
        smoke()
    elif sys.argv[1:] == ["daily"]:
        run_daily()
    else:
        raise SystemExit("Choose smoke or daily")
