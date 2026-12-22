import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import AdminAction, User
from tests.fixtures.auth import unique_phone, world

pytestmark = pytest.mark.auth
client = TestClient(app)
unlock = "/admin/otp/unlock"


def request_code(phone):
    response = client.post("/auth/otp/request", json={"phone": phone})
    assert response.status_code == 200
    return response.json()["dev_code"]


def verify(phone, code):
    return client.post("/auth/otp/verify", json={"phone": phone, "code": code})


@pytest.fixture
def locked(monkeypatch):
    monkeypatch.setattr(settings, "otp_daily_max_failures", 2)
    monkeypatch.setattr(settings, "otp_max_requests", 2)
    with world(client) as w:
        phone = w.phones["parent_a"]
        code = request_code(phone)
        wrong = "111111" if code != "111111" else "222222"
        for _ in range(2):
            assert verify(phone, wrong).status_code == 401
        assert "temporarily locked" in verify(phone, code).json()["detail"]
        yield w, phone, code


def test_only_admin_can_unlock(locked):
    w, phone, code = locked
    assert client.post(unlock, json={"phone": phone}).status_code == 401
    for role in ("parent_a", "teacher", "therapist"):
        assert client.post(unlock, headers=w.h(role), json={"phone": phone}).status_code == 403
    assert "temporarily locked" in verify(phone, code).json()["detail"]


def test_unlock_is_audited_once_and_requires_new_code(locked):
    w, phone, code = locked
    body = {"phone": "0" + phone[3:]}
    response = client.post(unlock, headers=w.h("admin"), json=body)
    assert response.status_code == 204 and not response.content
    assert client.post(unlock, headers=w.h("admin"), json=body).status_code == 409
    with SessionLocal() as db:
        action = db.scalars(
            select(AdminAction).where(AdminAction.admin_id == w.users["admin"])
        ).one()
        assert action.action == "otp_unlocked"
        assert action.target_id == w.users["parent_a"]
        assert (action.previous_status, action.new_status) == ("locked", "unlocked")
    assert verify(phone, code).status_code == 401
    fresh = request_code(phone)
    assert client.post("/auth/otp/request", json={"phone": phone}).status_code == 429
    assert verify(phone, fresh).json()["user_id"] == str(w.users["parent_a"])


def test_unrelated_accounts_and_inactive_guardians_cannot_be_unlocked(locked):
    w, phone, code = locked
    for other in (unique_phone(), w.phones["parent_b"], w.phones["teacher"], w.phones["admin"]):
        assert client.post(unlock, headers=w.h("admin"), json={"phone": other}).status_code == 409
    assert "temporarily locked" in verify(phone, code).json()["detail"]
    with SessionLocal.begin() as db:
        db.get(User, w.users["parent_a"]).is_active = False
    assert client.post(unlock, headers=w.h("admin"), json={"phone": phone}).status_code == 409
    with SessionLocal() as db:
        assert (
            db.scalar(select(AdminAction).where(AdminAction.admin_id == w.users["admin"])) is None
        )


def test_failures_after_unlock_can_lock_again(locked):
    w, phone, _ = locked
    assert client.post(unlock, headers=w.h("admin"), json={"phone": phone}).status_code == 204
    fresh = request_code(phone)
    wrong = "111111" if fresh != "111111" else "222222"
    for _ in range(2):
        assert verify(phone, wrong).json()["detail"] == "wrong code"
    assert "temporarily locked" in verify(phone, fresh).json()["detail"]
