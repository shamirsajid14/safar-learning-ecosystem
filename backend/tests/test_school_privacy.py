import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.db import SessionLocal
from app.main import app
from app.models import Child, School
from tests.fixtures.auth import auth, make_user, onboarding_payload, world

pytestmark = pytest.mark.auth
client = TestClient(app)


@pytest.fixture
def family():
    name = f"Cedar {uuid.uuid4().hex}"
    try:
        with world(client) as w:
            response = client.patch(
                f"/children/{w.children['child_a']}",
                json={"schooling": "school", "school_name": name},
                headers=w.h("parent_a"),
            )
            assert response.status_code == 200, response.text
            yield w, name, response.json()["school_id"]
    finally:
        with SessionLocal() as db:
            db.execute(delete(School).where(School.name == name))
            db.commit()


def test_only_submitting_guardian_can_find_school(family):
    w, name, school_id = family
    user, token, _ = make_user("guardian")
    w.users["new_parent"] = user
    for headers in [w.h("parent_b"), auth(token), w.h("teacher"), w.h("admin")]:
        response = client.get("/onboarding/options", params={"q": name}, headers=headers)
        assert response.status_code == 200
        assert response.json()["schools"] == []
        assert "karachi" in response.json()["areas"]
    response = client.get("/onboarding/options", params={"q": name}, headers=w.h("parent_a"))
    assert response.json()["schools"] == [{"id": school_id, "name": name, "area": "karachi"}]


def test_school_id_cannot_be_reused_by_another_guardian(family):
    w, _, school_id = family
    school = {"schooling": "school", "school_id": school_id}
    response = client.patch(
        f"/children/{w.children['child_b']}", json=school, headers=w.h("parent_b")
    )
    assert response.status_code == 422
    with SessionLocal() as db:
        assert db.get(Child, w.children["child_b"]).school_id is None


def test_onboarding_only_accepts_own_school_id(family):
    w, _, school_id = family
    for parent, expected in [("parent_b", 422), ("parent_a", 200)]:
        payload = onboarding_payload(w.phones[parent])
        payload.update(schooling="school", school_id=school_id)
        response = client.post("/onboarding", json=payload, headers=w.h(parent))
        if response.status_code == 200:
            w.children["sibling"] = uuid.UUID(response.json()["child_id"])
        assert response.status_code == expected
        if expected == 422:
            assert response.json()["detail"][0]["type"] == "school_not_found"


def test_onboarding_records_submitter_even_for_identical_names():
    name = f"Maple {uuid.uuid4().hex}"
    try:
        with world(client) as w:
            for parent in ("parent_a", "parent_b"):
                payload = onboarding_payload(w.phones[parent])
                payload.update(schooling="school", school_name=name)
                response = client.post("/onboarding", json=payload, headers=w.h(parent))
                assert response.status_code == 200
                w.children[parent] = uuid.UUID(response.json()["child_id"])
            for parent in ("parent_a", "parent_b"):
                response = client.get(
                    "/onboarding/options", params={"q": name}, headers=w.h(parent)
                )
                with SessionLocal() as db:
                    school_id = db.get(Child, w.children[parent]).school_id
                assert [s["id"] for s in response.json()["schools"]] == [str(school_id)]
    finally:
        with SessionLocal() as db:
            db.execute(delete(School).where(School.name == name))
            db.commit()


def test_legacy_school_stays_linked_but_is_not_searchable(family):
    w, name, school_id = family
    with SessionLocal() as db:
        db.get(School, uuid.UUID(school_id)).submitted_by_guardian_id = None
        db.commit()
    headers = w.h("parent_a")
    response = client.get("/onboarding/options", params={"q": name}, headers=headers)
    assert response.json()["schools"] == []
    response = client.patch(
        f"/children/{w.children['child_a']}", json={"school_id": school_id}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["school_id"] == school_id
