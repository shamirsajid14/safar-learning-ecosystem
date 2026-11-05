"""GET /me/children: who sees which children in the app's child picker."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.fixtures.auth import make_user, purge, world

pytestmark = pytest.mark.auth
client = TestClient(app)


def ids(response) -> set[str]:
    assert response.status_code == 200, response.text
    return {c["id"] for c in response.json()}


def test_guardian_sees_only_their_own_children() -> None:
    with world(client) as w:
        mine = client.get("/me/children", headers=w.h("parent_a"))
        assert ids(mine) == {str(w.children["child_a"])}
        child = mine.json()[0]
        assert child["age_band"] in ("5_7", "8_10", "11_12")
        assert "guardian_id" not in child


def test_signed_in_guardian_before_onboarding_sees_none() -> None:
    user_id, token, phone = make_user("guardian")
    try:
        response = client.get("/me/children", headers={"Authorization": f"Bearer {token}"})
        assert response.json() == []
    finally:
        purge([], [user_id], [phone])


def test_teacher_sees_granted_children_while_sharing_is_on() -> None:
    with world(client) as w:
        a = w.children["child_a"]
        assert ids(client.get("/me/children", headers=w.h("teacher"))) == set()
        client.post(
            f"/children/{a}/care-team",
            json={"phone": w.phones["teacher"], "role": "teacher"},
            headers=w.h("parent_a"),
        )
        assert ids(client.get("/me/children", headers=w.h("teacher"))) == {str(a)}

        consent = {"version": "1.0", "audio": False, "video": False, "teacher_share": False}
        client.post(f"/children/{a}/consent", json=consent, headers=w.h("parent_a"))
        assert ids(client.get("/me/children", headers=w.h("teacher"))) == set()


def test_admin_uses_the_review_queues_instead() -> None:
    with world(client) as w:
        assert client.get("/me/children", headers=w.h("admin")).status_code == 403
