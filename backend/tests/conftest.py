"""Most API tests check behaviour, not authorization, so by default every request runs as
the internal system principal (full access, no token). Tests marked `@pytest.mark.auth`
run with real tokens and the real access rules (tests/test_auth_*.py)."""

import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy.exc import SQLAlchemyError

from app.auth.access import SYSTEM
from app.auth.deps import current_principal
from app.main import app
from app.security.rate_limit import clear_rate_limit_buckets
from tests.fixtures.children import real_child


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "auth: run with real authentication and access rules")


@pytest.fixture(autouse=True)
def _reset_rate_limit_buckets() -> Iterator[None]:
    try:
        clear_rate_limit_buckets()
    except SQLAlchemyError:
        pass
    yield


@pytest.fixture(autouse=True)
def _system_principal(request: pytest.FixtureRequest) -> Iterator[None]:
    if request.node.get_closest_marker("auth"):
        yield
        return
    app.dependency_overrides[current_principal] = lambda: SYSTEM
    try:
        yield
    finally:
        app.dependency_overrides.pop(current_principal, None)


@pytest.fixture
def child_id() -> Iterator[uuid.UUID]:
    """A real children row; the FKs on child-owned tables need one."""
    with real_child() as real_child_id:
        yield real_child_id
