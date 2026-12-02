import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import AccessLog, Week1Progress
from tests.fixtures.auth import world

pytestmark = pytest.mark.auth
client = TestClient(app)


@pytest.mark.parametrize("completed", [[], [4, 2], list(range(1, 8))])
def test_guardian_reads_actual_completed_days(completed: list[int]) -> None:
    with world(client) as w:
        child_id = w.children["child_a"]
        path = f"/children/{child_id}/week1-progress"
        with SessionLocal.begin() as db:
            db.add_all([Week1Progress(child_id=child_id, day_index=day) for day in completed])
            db.add(Week1Progress(child_id=w.children["child_b"], day_index=1))

        response = client.get(path, headers=w.h("parent_a"))

        assert response.status_code == 200
        assert response.json() == {
            "child_id": str(child_id),
            "completed_day_indices": sorted(completed),
            "total_days": 7,
        }
        with SessionLocal() as db:
            log = db.scalars(select(AccessLog).where(AccessLog.path == path)).one()
            assert (log.user_id, log.method, log.access, log.granted) == (
                w.users["parent_a"],
                "GET",
                "manage",
                True,
            )


def test_week1_progress_requires_sign_in(child_id: uuid.UUID) -> None:
    response = client.get(f"/children/{child_id}/week1-progress")
    assert response.status_code == 401


def test_other_guardian_cannot_read_week1_progress() -> None:
    with world(client) as w:
        path = f"/children/{w.children['child_a']}/week1-progress"
        response = client.get(path, headers=w.h("parent_b"))
        assert response.status_code == 403
        with SessionLocal() as db:
            log = db.scalars(select(AccessLog).where(AccessLog.path == path)).one()
            assert (log.user_id, log.method, log.access, log.granted) == (
                w.users["parent_b"],
                "GET",
                "manage",
                False,
            )


@pytest.mark.parametrize("role", ["teacher", "therapist"])
def test_care_team_grant_does_not_open_guardian_progress(role: str) -> None:
    with world(client) as w:
        child_path = f"/children/{w.children['child_a']}"
        grant = client.post(
            f"{child_path}/care-team",
            json={"phone": w.phones[role], "role": role},
            headers=w.h("parent_a"),
        )
        assert grant.status_code == 201
        assert client.get(f"{child_path}/profile", headers=w.h(role)).status_code == 200
        assert client.get(f"{child_path}/week1-progress", headers=w.h(role)).status_code == 403
