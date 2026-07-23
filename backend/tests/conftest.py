import os
from pathlib import Path

import pytest


def pytest_addoption(parser):
    parser.addoption("--run-integration", action="store_true", default=False)


def pytest_configure(config):
    config.addinivalue_line("markers", "integration: requires isolated PostgreSQL")
    config.addinivalue_line("markers", "api: requires running FastAPI test client with PostgreSQL")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-integration"):
        return
    skip = pytest.mark.skip(reason="requires --run-integration and isolated PostgreSQL")
    for item in items:
        if "integration" in item.keywords or "api" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def sample_files() -> tuple[Path, Path]:
    root = Path("/home/leon/Xueja_project")
    return (
        root / "客户基础信息表（国标）20260706115625.xlsx",
        root / "雪茄分档明细表（新）0630.xlsx",
    )


@pytest.fixture(scope="session")
def integration_database_url() -> str:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is required")
    if "test" not in database_url.lower():
        pytest.fail("TEST_DATABASE_URL must point to an isolated test database")
    return database_url
