"""Most API tests check behaviour, not authorization, so by default every request runs as
the internal system principal (full access, no token). Tests marked `@pytest.mark.auth`
run with real tokens and the real access rules (tests/test_auth_*.py)."""

from collections.abc import Iterator

import pytest

from app.auth.access import SYSTEM
from app.auth.deps import current_principal
from app.main import app


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "auth: run with real authentication and access rules")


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
