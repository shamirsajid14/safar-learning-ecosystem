import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.main import app
from app.models import School


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    School.__table__.create(engine)
    with Session(engine) as db:
        db.add_all(School(name=f"Oak School {i:02}", area="karachi") for i in range(15))
        db.commit()
        app.dependency_overrides[get_db] = lambda: db
        try:
            yield TestClient(app)
        finally:
            app.dependency_overrides.pop(get_db)
    engine.dispose()


@pytest.mark.auth
def test_school_search_requires_login(client):
    assert client.get("/onboarding/options?q=oak").status_code == 401


@pytest.mark.parametrize("q", ["", "   ", " oa ", "%%%", "___", "o  a"])
def test_no_broad_school_search(client, q):
    response = client.get("/onboarding/options", params={"q": q} if q else {})
    assert response.status_code == 200
    assert "karachi" in response.json()["areas"]
    assert response.json()["schools"] == []


def test_school_search_is_limited_and_ordered(client):
    response = client.get("/onboarding/options", params={"q": " oAK "})
    assert response.status_code == 200
    assert [s["name"] for s in response.json()["schools"]] == [
        f"Oak School {i:02}" for i in range(10)
    ]
